package io.github.matejkadlec.realmforge.world.realm;

import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.progression.ProgressionTriggers;
import io.github.matejkadlec.realmforge.world.WorldRegistries;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.TriState;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/**
 * What the realm portal does (realm portal spec, "The frame", "The sealstone", "Access and unlocks"): the
 * sealstone's gestures, lighting and closing a frame, the check when a player steps in, and the frames a trip builds
 * ({@link RealmPortalLinker} finds where).
 *
 * <p>The sealstone's setting counts only while its opening is lit: a frame that went dark leads nowhere, so a closed or
 * rebuilt frame lights again with a signet (RLM-133).
 */
public final class RealmPortals {
    /** How long particles mark what an incomplete frame lacks: 3 seconds. */
    static final int MARK_TICKS = 60;
    private static final int MARK_INTERVAL = 10;
    /** Red dust over each missing or wrong block. */
    private static final DustParticleOptions MARK = new DustParticleOptions(0xFF3030, 1.5F);

    /** How far from the sealstone's centre a player holding a signet lights it: 5 blocks (RLM-406). */
    public static final double GLOW_RADIUS = 5.0;
    /** How often a sealstone checks that its frame shows the right look: every half second (RLM-301). */
    public static final int LOOK_INTERVAL = 10;

    /** The incomplete frames being marked; touched only on the server thread. */
    private static final List<Mark> MARKS = new ArrayList<>();

    private record Mark(ServerLevel level, List<BlockPos> positions, long until) {
    }

    private RealmPortals() {
    }

    /** What each position holds for the frame check. */
    public static PortalFrame.Lookup lookup(BlockGetter level) {
        return pos -> part(level.getBlockState(pos));
    }

    static PortalFrame.Part part(BlockState state) {
        if (state.getBlock() instanceof GatewrightBricksBlock) {
            return PortalFrame.Part.BRICKS;
        }
        if (state.getBlock() instanceof SealstoneBlock) {
            return PortalFrame.Part.SEALSTONE;
        }
        if (state.getBlock() instanceof RealmPortalBlock) {
            return PortalFrame.Part.PORTAL;
        }
        return state.canBeReplaced() && state.getFluidState().isEmpty() ? PortalFrame.Part.OPEN : PortalFrame.Part.OTHER;
    }

    /** The complete frame around the portal block at {@code portal}, or empty when it is broken. */
    public static Optional<PortalFrame.Frame> frameOf(BlockGetter level, BlockPos portal, Direction.Axis axis) {
        return PortalFrame.ofPortal(lookup(level), portal, axis);
    }

    /** Whether the opening above the sealstone at {@code sealstone} holds portal blocks. */
    public static boolean isLit(BlockGetter level, BlockPos sealstone) {
        return level.getBlockState(sealstone.above()).getBlock() instanceof RealmPortalBlock;
    }

    /**
     * Where the sealstone at {@code sealstone} leads: the id of a {@code realmforge:realm} entry, a realm's or (a return
     * portal) Overworld's. Empty while the opening is dark.
     */
    public static Optional<Identifier> destination(BlockGetter level, BlockPos sealstone) {
        if (!isLit(level, sealstone) || !(level.getBlockEntity(sealstone) instanceof SealstoneBlockEntity entity)) {
            return Optional.empty();
        }
        return entity.storedDestination();
    }

    /** The entry the portal block at {@code portal} leads to, on either side; empty for a broken frame or an unknown realm. */
    public static Optional<Realm> destinationOfPortal(Level level, BlockPos portal, Direction.Axis axis) {
        return frameOf(level, portal, axis)
                .flatMap(frame -> destination(level, frame.sealstone()))
                .flatMap(id -> level.registryAccess().lookupOrThrow(WorldRegistries.REALM).getOptional(id));
    }

    /**
     * Whether the entity in the portal block at {@code portal} may start the trip: the portal leads somewhere, and the
     * entity, when it is a player, and every player riding it may enter the destination. Each player without access is
     * told, at most once every 3 seconds, and the entity stays where it is, so the portal never starts its countdown.
     */
    static boolean mayTravel(Entity entity, ServerLevel level, BlockPos portal, Direction.Axis axis) {
        Optional<Realm> destination = destinationOfPortal(level, portal, axis);
        if (destination.isEmpty()) {
            return false;
        }
        ResourceKey<Level> dimension = destination.get().dimension();
        if (dimension == level.dimension()) {
            return true;
        }
        List<ServerPlayer> refused = entity.getSelfAndPassengers()
                .filter(ServerPlayer.class::isInstance)
                .map(ServerPlayer.class::cast)
                .filter(player -> !RealmAccess.mayEnter(player, dimension))
                .toList();
        refused.forEach(player -> RealmAccess.refuse(player, dimension));
        return refused.isEmpty();
    }

    /**
     * A signet used on the sealstone at {@code sealstone} (realm portal spec, "The sealstone"). Inside a realm, the
     * realm's own signet opens the frame back onto Overworld, as the sneak gesture does (Matěj, 2026-10-28: "the
     * portal in the Undervault would get activated by the same signet"); another realm's signet is refused, because
     * no portal links two realms (RLM-188).
     */
    static void useSignet(ServerPlayer player, ServerLevel level, BlockPos sealstone, Holder.Reference<Realm> realm) {
        RegistryAccess registries = level.registryAccess();
        if (Realms.entry(registries, level.dimension()).isEmpty()) {
            tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_CANNOT_OPEN_HERE));
            return;
        }
        Optional<Holder.Reference<Realm>> here = Realms.of(registries, level.dimension());
        if (here.isPresent()) {
            Optional<Holder.Reference<Realm>> overworld = Realms.overworld(registries);
            if (!here.get().key().equals(realm.key())) {
                tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_ONLY_BACK));
            } else if (overworld.isEmpty()) {
                tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_CANNOT_OPEN_HERE));
            } else {
                open(player, level, sealstone, overworld.get());
            }
            return;
        }
        if (!RealmAccess.mayEnter(player, realm.value().dimension())) {
            tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_NOT_ELIGIBLE,
                    Component.translatable(realm.value().description()),
                    RealmAccess.refusalHint(player, realm.value().dimension())));
            return;
        }
        open(player, level, sealstone, realm);
    }

    /**
     * The sneak gesture with an empty main hand: in Overworld it closes the portal; inside a realm it opens the portal
     * onto Overworld, or switches it back there.
     */
    static void useSneaking(ServerPlayer player, ServerLevel level, BlockPos sealstone) {
        RegistryAccess registries = level.registryAccess();
        Optional<Holder.Reference<Realm>> overworld = Realms.overworld(registries);
        if (Realms.entry(registries, level.dimension()).isEmpty() || overworld.isEmpty()) {
            tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_CANNOT_OPEN_HERE));
            return;
        }
        if (Realms.isRealm(registries, level.dimension())) {
            open(player, level, sealstone, overworld.get());
            return;
        }
        if (isLit(level, sealstone)) {
            close(level, sealstone);
        }
        tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_CLOSED));
    }

    /** An empty hand on the sealstone: where its portal leads, or that it is closed. */
    static void showDestination(ServerPlayer player, ServerLevel level, BlockPos sealstone) {
        Optional<Identifier> destination = destination(level, sealstone);
        if (destination.isEmpty()) {
            tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_CLOSED));
            return;
        }
        Optional<Realm> realm = level.registryAccess().lookupOrThrow(WorldRegistries.REALM).getOptional(destination.get());
        tell(player, realm.isPresent()
                ? Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_OPENS_ONTO,
                        Component.translatable(realm.get().inSentence()))
                : Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_UNKNOWN_REALM));
    }

    /**
     * Opens the frame around {@code sealstone} onto {@code entry}, or switches it there, once the frame is complete and
     * its opening free; otherwise particles mark what is missing or in the way.
     */
    private static void open(ServerPlayer player, ServerLevel level, BlockPos sealstone, Holder.Reference<Realm> entry) {
        // "The portal opens onto the Undervault": a realm's name in a sentence takes "the" (ADR 0045, RLM-337).
        Component name = Component.translatable(entry.value().inSentence());
        PortalFrame.Check check = PortalFrame.around(lookup(level), sealstone);
        if (!check.canLight()) {
            tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_FRAME_INCOMPLETE));
            mark(level, check.problems());
            return;
        }
        if (destination(level, sealstone).filter(entry.key().identifier()::equals).isPresent()) {
            tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_ALREADY_OPENS_ONTO, name));
            return;
        }
        light(level, check.frame(), entry.key().identifier());
        ProgressionTriggers.PORTAL_FRAME_BUILT.get().trigger(player);
        tell(player, Component.translatable(GeneratedTexts.MESSAGE_REALM_PORTAL_OPENS_ONTO, name));
    }

    /** A player placed the frame block at {@code pos}: whoever completes a frame with it raised that frame (RLM-713). */
    static void placed(ServerPlayer player, ServerLevel level, BlockPos pos) {
        if (PortalFrame.with(lookup(level), pos).isPresent()) {
            ProgressionTriggers.PORTAL_FRAME_BUILT.get().trigger(player);
        }
    }

    /**
     * Lights a complete frame onto {@code destination}: the sealstone's setting, then the opening's portal blocks along
     * the frame's axis. Placed without neighbour updates, as vanilla places nether portal blocks, so the half-filled
     * opening does not take itself apart.
     */
    public static void light(ServerLevel level, PortalFrame.Frame frame, Identifier destination) {
        if (level.getBlockEntity(frame.sealstone()) instanceof SealstoneBlockEntity entity) {
            entity.setDestination(destination);
        }
        Realm.Portal look = look(level, destination);
        BlockState portal = RealmPortalBlocks.portal().defaultBlockState()
                .setValue(RealmPortalBlock.AXIS, frame.axis())
                .setValue(RealmPortalBlock.ANIMATION, look.animation());
        for (BlockPos pos : frame.opening()) {
            level.setBlock(pos, portal, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        }
        dress(level, frame, look.frame());
    }

    /** How a portal that opens onto {@code destination} looks; the default look for an entry the registry lacks. */
    private static Realm.Portal look(Level level, Identifier destination) {
        return level.registryAccess().lookupOrThrow(WorldRegistries.REALM).getOptional(destination)
                .map(Realm::portal)
                .orElse(Realm.Portal.DEFAULT);
    }

    /**
     * Gives the frame's blocks {@code look} (RLM-301): its sealstone, its 13 bricks and the bricks in its corners,
     * each only where it is that frame block and shows another look. Without neighbour updates, so nothing next to
     * the frame reacts and the portal blocks do not check their frame.
     *
     * <p>Another sealstone standing where a brick would be (a corner takes any block, and frames may share bricks) is
     * the heart of a frame of its own and no part of this one: dressed from here, it would wash this frame's blocks
     * out at its own next check, and the two would trade looks for ever.
     */
    static void dress(ServerLevel level, PortalFrame.Frame frame, FrameLook look) {
        dress(level, frame.sealstone(), look, SealstoneBlock.class);
        for (BlockPos pos : frame.bricks()) {
            dress(level, pos, look, GatewrightBricksBlock.class);
        }
        for (BlockPos pos : frame.corners()) {
            dress(level, pos, look, GatewrightBricksBlock.class);
        }
    }

    private static void dress(ServerLevel level, BlockPos pos, FrameLook look, Class<? extends Block> part) {
        BlockState state = level.getBlockState(pos);
        if (part.isInstance(state.getBlock()) && state.getValue(FrameLook.PROPERTY) != look) {
            level.setBlock(pos, state.setValue(FrameLook.PROPERTY, look),
                    Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        }
    }

    /**
     * Washes out the frame round {@code sealstone}, which is dark or gone: along either axis, as a dark frame has
     * none. A brick that a lit frame next to it shares takes that frame's look again at its sealstone's next check
     * ({@link #tickLook}).
     */
    static void wash(ServerLevel level, BlockPos sealstone) {
        for (Direction.Axis axis : List.of(Direction.Axis.X, Direction.Axis.Z)) {
            dress(level, new PortalFrame.Frame(sealstone, axis), FrameLook.WASHED);
        }
    }

    /** Closes the portal over {@code sealstone}: the opening goes dark, its frame washes out and the setting becomes none. */
    public static void close(ServerLevel level, BlockPos sealstone) {
        BlockState above = level.getBlockState(sealstone.above());
        if (above.getBlock() instanceof RealmPortalBlock) {
            PortalFrame.Frame frame = new PortalFrame.Frame(sealstone, above.getValue(RealmPortalBlock.AXIS));
            for (BlockPos pos : frame.opening()) {
                if (level.getBlockState(pos).getBlock() instanceof RealmPortalBlock) {
                    level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
                }
            }
        }
        if (level.getBlockEntity(sealstone) instanceof SealstoneBlockEntity entity) {
            entity.setDestination(null);
        }
        wash(level, sealstone);
    }

    /**
     * Builds a frame a trip needs, lit onto {@code destination}: 13 Gatewright Bricks and a sealstone, and Gatewright
     * Bricks in the four corners too, which no frame needs but every built one has (Matěj, 2026-10-20: "without it it
     * looks bad"); all {@link GatewrightBricksBlock#GENERATED}, so they drop nothing, then the opening (realm portal
     * spec, "Building a portal").
     */
    public static void build(ServerLevel level, PortalFrame.Frame frame, Identifier destination) {
        BlockState stone = RealmPortalBlocks.bricks().defaultBlockState().setValue(GatewrightBricksBlock.GENERATED, true);
        for (BlockPos pos : frame.bricks()) {
            level.setBlock(pos, stone, Block.UPDATE_ALL);
        }
        for (BlockPos pos : frame.corners()) {
            level.setBlock(pos, stone, Block.UPDATE_ALL);
        }
        level.setBlock(frame.sealstone(),
                RealmPortalBlocks.sealstone().defaultBlockState().setValue(GatewrightBricksBlock.GENERATED, true),
                Block.UPDATE_ALL);
        light(level, frame, destination);
    }

    /** The sealstone's server tick: its glow, its frame's look and its portal's storm. */
    static void tickSealstone(Level level, BlockPos pos, BlockState state, SealstoneBlockEntity entity) {
        tickGlow(level, pos, state, entity);
        if (level instanceof ServerLevel server) {
            tickLook(server, pos);
            tickStorm(server, pos);
        }
    }

    /**
     * Keeps the frame's look right, every {@link #LOOK_INTERVAL} ticks (RLM-301): a lit frame shows the look of the
     * realm its portal opens onto, on a brick placed into its corner later too; a frame whose portal went dark
     * without {@link #close}, because a brick broke or an explosion took the opening, washes out. Lighting and
     * closing set the look at once; this only catches what they cannot see. Sealstones take turns by position, so
     * they do not all check on the same tick.
     */
    static void tickLook(ServerLevel level, BlockPos pos) {
        if (Math.floorMod(level.getGameTime() + pos.asLong(), LOOK_INTERVAL) != 0) {
            return;
        }
        BlockState above = level.getBlockState(pos.above());
        if (above.getBlock() instanceof RealmPortalBlock) {
            FrameLook look = destination(level, pos).map(id -> look(level, id).frame()).orElse(FrameLook.WASHED);
            dress(level, new PortalFrame.Frame(pos, above.getValue(RealmPortalBlock.AXIS)), look);
        } else if (level.getBlockState(pos).getValue(FrameLook.PROPERTY) != FrameLook.WASHED) {
            wash(level, pos);
        }
    }

    /** Whether the portal over {@code sealstone} blinks like a storm: it is lit onto a realm that has one. */
    public static boolean storms(Level level, BlockPos sealstone) {
        return destination(level, sealstone).map(id -> look(level, id).storm()).orElse(false);
    }

    /**
     * Starts a storm blink now and then (RLM-300, {@link PortalStorm}): the block event reaches every client near,
     * which darkens the portal twice. The dice come first, so a sealstone looks its realm up only on the rare tick
     * a blink would start.
     */
    private static void tickStorm(ServerLevel level, BlockPos pos) {
        if (PortalStorm.starts(level.getRandom()) && storms(level, pos)) {
            storm(level, pos);
        }
    }

    /** Sends the storm blink of the portal over {@code sealstone} to the clients near it. */
    public static void storm(ServerLevel level, BlockPos sealstone) {
        level.blockEvent(sealstone, level.getBlockState(sealstone).getBlock(), SealstoneBlockEntity.EVENT_STORM, 0);
    }

    /**
     * The sealstone's glow, every server tick (RLM-406, Matěj: "the Sealstone block would smoothly light up if player
     * with Signet item in hand"): one light level a tick towards {@link SealstoneBlock#MAX_GLOW} while a player holding
     * a signet that lights it ({@link #lightsSealstone}) in either hand stands within {@link #GLOW_RADIUS} of its centre,
     * and towards dark otherwise, so it rises or fades over 15 ticks, about a second. In a dimension without a realm
     * entry, where no signet opens a portal, it stays dark (RLM-458). Spectators count for nothing. The new state goes
     * to clients without shape updates, so nothing next to it reacts to the glow.
     */
    static void tickGlow(Level level, BlockPos pos, BlockState state, SealstoneBlockEntity entity) {
        boolean near = false;
        if (Realms.entry(level.registryAccess(), level.dimension()).isPresent()) {
            Optional<Identifier> destination = isLit(level, pos) ? entity.storedDestination() : Optional.empty();
            Vec3 centre = Vec3.atCenterOf(pos);
            for (Player player : level.players()) {
                if (!player.isSpectator() && player.distanceToSqr(centre) <= GLOW_RADIUS * GLOW_RADIUS
                        && (lightsSealstone(level, player.getMainHandItem(), destination)
                                || lightsSealstone(level, player.getOffhandItem(), destination))) {
                    near = true;
                    break;
                }
            }
        }
        int glow = state.getValue(SealstoneBlock.GLOW);
        int target = near ? SealstoneBlock.MAX_GLOW : 0;
        if (glow != target) {
            level.setBlock(pos, state.setValue(SealstoneBlock.GLOW, glow + Integer.signum(target - glow)),
                    Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        }
    }

    /**
     * Whether {@code stack} is a signet that lights a sealstone in {@code level} whose portal opens onto
     * {@code destination}, so the signet that works on it ({@link #useSignet}). In Overworld: the signet of that realm,
     * or any signet while the portal is dark, as a frame that was never opened is (RLM-406). Inside a realm: that
     * realm's own signet, which opens the frame back onto Overworld, dark or lit (Matěj, 2026-10-28). Nowhere else.
     */
    public static boolean lightsSealstone(Level level, ItemStack stack, Optional<Identifier> destination) {
        RegistryAccess registries = level.registryAccess();
        Optional<Holder.Reference<Realm>> signet = Realms.bySignet(registries, stack.getItem());
        if (signet.isEmpty() || Realms.entry(registries, level.dimension()).isEmpty()) {
            return false;
        }
        Optional<Holder.Reference<Realm>> here = Realms.of(registries, level.dimension());
        if (here.isPresent()) {
            return here.get().key().equals(signet.get().key());
        }
        return destination.isEmpty() || destination.get().equals(signet.get().key().identifier());
    }

    /** Marks {@code positions} with particles for {@link #MARK_TICKS} ticks. */
    private static void mark(ServerLevel level, List<BlockPos> positions) {
        MARKS.add(new Mark(level, List.copyOf(positions), level.getGameTime() + MARK_TICKS));
        sendMarks(level, positions);
    }

    /** Renews the marks every half second until they expire. */
    public static void onLevelTick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level) || MARKS.isEmpty()) {
            return;
        }
        long now = level.getGameTime();
        for (Iterator<Mark> it = MARKS.iterator(); it.hasNext(); ) {
            Mark mark = it.next();
            if (mark.level().getServer() != level.getServer()) {
                // A server that stopped while its frame was marked.
                it.remove();
                continue;
            }
            if (mark.level() != level) {
                continue;
            }
            if (now >= mark.until()) {
                it.remove();
            } else if (now % MARK_INTERVAL == 0) {
                sendMarks(level, mark.positions());
            }
        }
    }

    private static void sendMarks(ServerLevel level, List<BlockPos> positions) {
        for (BlockPos pos : positions) {
            level.sendParticles(MARK, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 4, 0.3, 0.3, 0.3, 0.0);
        }
    }

    /**
     * Lets the sneak gesture reach the sealstone whatever the off hand holds (RLM-133): vanilla skips a block's use while
     * the player sneaks with anything in either hand, so a shield, torch or food in the off hand would block it. Common
     * code, run on both sides; the sealstone's {@code useWithoutItem} then handles the gesture.
     */
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        if (event.getHand() == InteractionHand.MAIN_HAND && event.getEntity().isSecondaryUseActive()
                && event.getEntity().getMainHandItem().isEmpty()
                && event.getLevel().getBlockState(event.getPos()).getBlock() instanceof SealstoneBlock) {
            event.setUseBlock(TriState.TRUE);
        }
    }

    private static void tell(ServerPlayer player, Component message) {
        player.sendOverlayMessage(message);
    }
}
