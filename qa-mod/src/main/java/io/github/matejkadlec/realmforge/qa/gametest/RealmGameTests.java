package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedRealmExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedRealmExpectations.RealmExpectation;
import io.github.matejkadlec.realmforge.stats.EntityLevel;
import io.github.matejkadlec.realmforge.stats.StatsAttachments;
import io.github.matejkadlec.realmforge.world.PebblesBlock;
import io.github.matejkadlec.realmforge.world.WorldRegistries;
import io.github.matejkadlec.realmforge.world.net.RealmRefusedPayload;
import io.github.matejkadlec.realmforge.world.realm.Realm;
import io.github.matejkadlec.realmforge.world.realm.Realms;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.IntPredicate;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.parrot.Parrot;
import net.minecraft.world.entity.monster.zombie.Zombie;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.levelgen.DensityFunction;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.portal.TeleportTransition;
import net.minecraft.world.level.storage.LevelData;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.Tags;
import org.slf4j.Logger;

/**
 * The stone realm, Undervault (W2a, RLM-32; realm portal spec, "Access and unlocks", "Multiplayer", "Respawn"): a
 * player teleported into the realm is refused before its unlock and below its entry level (RLM-306), each with its own
 * hint, and let in with both, a mob is kept out of the realm
 * and inside it, a death in the realm respawns in Overworld, a parrot on the shoulder stays behind, beds there set no
 * spawn and do not explode, the realm's terrain is one walkable cave floor under a ceiling, and its ores are Matěj's
 * ore table (RLM-449).
 *
 * <p>Positions in the realm are absolute: {@code /execute in} would scale relative ones by the realm's coordinate
 * scale. The realm's chunks at its origin are generated on first use, on the server thread.
 */
public final class RealmGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** Somewhere above the realm's floor near its origin; the trips here need no safe spot. */
    static final Vec3 IN_REALM = new Vec3(8.5, 64, 8.5);
    /** A height in the open cave everywhere but in a wall: above the highest floor, below the lowest ceiling. */
    static final int OPEN_Y = 70;
    /** The heights the walkable floor keeps in generated chunks (about y 52, RLM-893). */
    static final int LOWEST_FLOOR = 44;
    static final int HIGHEST_FLOOR = 62;
    /** A column whose first solid block lies below this height is a cave entrance, no floor (RLM-894). */
    static final int ENTRANCE_BELOW = 40;
    /** A column is open cave when its floor and ceiling lie further apart; the cave is about 48 blocks high. */
    static final int OPEN_HEIGHT = 20;
    /** A wall column holds no air between these heights: above the floor's highest, below the ceiling's lowest. */
    private static final int WALL_FROM_Y = 62;
    private static final int WALL_TO_Y = 84;
    /**
     * The mean open run between two full-height walls before RLM-893, along x and along z, measured as
     * {@link #assertWalls} does but from y 42, above the floor of that time (about y 32). Walls were 2.4 % of the
     * columns then. Matěj, 2026-10-19: "the open areas should be smaller, by like 33% maybe in general".
     */
    private static final double OLD_RUN_X = 395;
    private static final double OLD_RUN_Z = 363;

    private RealmGameTests() {
    }

    /** The refusal of a trip into a realm, with {@code hint} below its title. */
    private static RealmRefusedPayload refusal(Component hint) {
        return new RealmRefusedPayload(Component.translatable(GeneratedTexts.MESSAGE_REALM_NOT_ELIGIBLE), hint);
    }

    /**
     * Done when of W2a: a player teleported into the realm is refused before the unlock and allowed after it. The
     * player here is at the realm's entry level all along, which the realm asks for too (RLM-306).
     */
    @QaGameTest
    public static void playerIsRefusedBeforeTheUnlockAndLetInAfterIt(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        RealmExpectation expected = stone();
        ServerLevel realm = realm(helper, expected);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-access");
        try {
            Vec3 start = helper.absoluteVec(new Vec3(2.5, 1, 2.5));
            player.teleportTo(helper.getLevel(), start.x, start.y, start.z, Set.of(), 0.0F, 0.0F, true);
            setLevel(player, entryLevel(helper, expected));
            QaPlayers.sentPayloads(player, RealmRefusedPayload.class);

            helper.assertFalse(teleport(player, realm, IN_REALM), "a teleport into the realm is refused without its unlock");
            helper.assertTrue(player.level() == helper.getLevel(), "the refused player stays in Overworld");
            helper.assertTrue(player.position().closerThan(start, 0.01), "the refused player stays where they were");
            helper.assertValueEqual(QaPlayers.sentPayloads(player, RealmRefusedPayload.class),
                    List.of(refusal(Component.translatable(expected.lockedHintKey()))),
                    "the refusal says how to unlock the realm");

            award(helper, player, expected.unlockAdvancement());
            helper.assertTrue(teleport(player, realm, IN_REALM), "a teleport into the realm passes with its unlock");
            helper.assertTrue(player.level() == realm, "the unlocked player is in the realm");

            helper.assertTrue(teleport(player, helper.getLevel(), start), "the way back to Overworld is always open");
            helper.assertTrue(player.level() == helper.getLevel(), "the player is back in Overworld");
        } finally {
            server.getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /**
     * Done when of RLM-306: a player with the realm's unlock below its entry level is refused through {@code /tp}'s
     * teleport, and reads the level they need, not how to unlock the realm; at the entry level they travel. A player
     * with neither reads the unlock hint, the first of the two.
     */
    @QaGameTest
    public static void aPlayerBelowTheEntryLevelIsRefusedAndReadsTheLevel(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        RealmExpectation expected = stone();
        ServerLevel realm = realm(helper, expected);
        int entryLevel = entryLevel(helper, expected);
        helper.assertTrue(entryLevel > EntityLevel.MIN, "the stone realm has an entry level above 1: " + entryLevel);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-level");
        ServerPlayer neither = QaPlayers.loginOnPlatform(helper, "qa-realm-neither");
        try {
            Vec3 start = helper.absoluteVec(new Vec3(2.5, 1, 2.5));
            player.teleportTo(helper.getLevel(), start.x, start.y, start.z, Set.of(), 0.0F, 0.0F, true);
            award(helper, player, expected.unlockAdvancement());
            setLevel(player, entryLevel - 1);
            QaPlayers.sentPayloads(player, RealmRefusedPayload.class);

            helper.assertFalse(teleport(player, realm, IN_REALM),
                    "a teleport into the realm is refused below its entry level, unlock or not");
            helper.assertTrue(player.level() == helper.getLevel() && player.position().closerThan(start, 0.01),
                    "the refused player stays where they were");
            helper.assertValueEqual(QaPlayers.sentPayloads(player, RealmRefusedPayload.class),
                    List.of(refusal(
                            Component.translatable(GeneratedTexts.MESSAGE_REQUIRES_LEVEL, entryLevel))),
                    "the refusal names the level the realm requires");

            setLevel(neither, entryLevel - 1);
            QaPlayers.sentPayloads(neither, RealmRefusedPayload.class);
            helper.assertFalse(teleport(neither, realm, IN_REALM), "a player with neither is refused");
            helper.assertValueEqual(QaPlayers.sentPayloads(neither, RealmRefusedPayload.class),
                    List.of(refusal(Component.translatable(expected.lockedHintKey()))),
                    "a player with neither the unlock nor the level reads how to unlock the realm first");

            setLevel(player, entryLevel);
            helper.assertTrue(teleport(player, realm, IN_REALM), "at the entry level the unlocked player travels");
            helper.assertTrue(player.level() == realm, "the player is in the realm");
            helper.assertTrue(teleport(player, helper.getLevel(), start), "the way back to Overworld is always open");
        } finally {
            server.getPlayerList().remove(player);
            server.getPlayerList().remove(neither);
        }
        helper.succeed();
    }

    /**
     * Done when of W2a: a mob teleported into the realm stays where it is, as does one teleported out of it, while a
     * mob teleported within the realm moves; both of vanilla's ways to move an entity are covered.
     */
    @QaGameTest
    public static void mobsStayOutOfTheRealmAndInsideIt(GameTestHelper helper) {
        ServerLevel realm = realm(helper, stone());
        Zombie outside = helper.spawn(EntityType.ZOMBIE, new BlockPos(2, 1, 2));
        Vec3 where = outside.position();
        helper.assertTrue(outside.teleport(transition(realm, IN_REALM)) == null,
                "Entity#teleport into the realm is refused for a mob");
        helper.assertFalse(outside.teleportTo(realm, IN_REALM.x, IN_REALM.y, IN_REALM.z, Set.of(), 0.0F, 0.0F, false),
                "Entity#teleportTo (/tp) into the realm is refused for a mob");
        helper.assertTrue(outside.level() == helper.getLevel() && !outside.isRemoved()
                && outside.position().closerThan(where, 0.01), "the mob stays where it was");

        Zombie inside = EntityType.ZOMBIE.create(realm, EntitySpawnReason.COMMAND);
        helper.assertTrue(inside != null, "a zombie can be created in the realm");
        inside.snapTo(IN_REALM.x, IN_REALM.y, IN_REALM.z);
        realm.addFreshEntity(inside);
        try {
            Vec3 out = helper.absoluteVec(new Vec3(2.5, 1, 2.5));
            helper.assertTrue(inside.teleport(transition(helper.getLevel(), out)) == null,
                    "a mob in the realm cannot be teleported out of it");
            helper.assertTrue(inside.level() == realm && !inside.isRemoved(), "the mob stays in the realm");
            Vec3 within = IN_REALM.add(3, 0, 0);
            helper.assertTrue(inside.teleportTo(realm, within.x, within.y, within.z, Set.of(), 0.0F, 0.0F, false),
                    "a teleport within the realm passes");
            helper.assertTrue(inside.position().closerThan(within, 0.01), "the mob moved within the realm");
        } finally {
            inside.discard();
        }
        helper.succeed();
    }

    /**
     * Done when of W2a: a death in the realm respawns in Overworld, also for a player whose spawn point a command set
     * in the realm.
     */
    @QaGameTest
    public static void deathInTheRealmRespawnsInOverworld(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        RealmExpectation expected = stone();
        ServerLevel realm = realm(helper, expected);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-respawn");
        try {
            unlock(helper, player, expected);
            helper.assertTrue(teleport(player, realm, IN_REALM), "the unlocked player enters the realm");
            player = server.getPlayerList().respawn(player, false, Entity.RemovalReason.KILLED);
            helper.assertTrue(player.level().dimension() == Level.OVERWORLD,
                    "a death in the realm respawns in Overworld, not in " + player.level().dimension().identifier());

            // A spawn point set in the realm by command (beds there set none): two free blocks, so vanilla takes it.
            BlockPos spawn = BlockPos.containing(IN_REALM);
            realm.setBlockAndUpdate(spawn, Blocks.AIR.defaultBlockState());
            realm.setBlockAndUpdate(spawn.above(), Blocks.AIR.defaultBlockState());
            player.setRespawnPosition(new ServerPlayer.RespawnConfig(
                    LevelData.RespawnData.of(realm.dimension(), spawn, 0.0F, 0.0F), true), false);
            helper.assertTrue(teleport(player, realm, IN_REALM), "the player enters the realm again");
            player = server.getPlayerList().respawn(player, false, Entity.RemovalReason.KILLED);
            helper.assertTrue(player.level().dimension() == Level.OVERWORLD,
                    "a spawn point set in the realm still respawns in Overworld");
        } finally {
            server.getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /**
     * A parrot on a player's shoulder stays in the level the player leaves, on a trip into the realm and at a death in
     * it, also when it landed on the shoulder in the same tick (vanilla's own drop waits 20 ticks). The second parrot
     * perches once the realm's chunk has loaded its entities, so it is a real entity there before it sits down. The
     * GameTest server runs its ticks back to back, so the test generates that cave chunk on the server thread, as
     * {@code MobLevelGameTests} does: generated in the background, it was ready in time only when an earlier test had
     * made it, and the test alone timed out on tick 602. Loading its entities still runs off the server thread (about
     * 70 ticks alone); the timeout leaves room for a CI runner busy with the other GameTests' chunks.
     */
    @QaGameTest(timeoutTicks = 600)
    public static void shoulderParrotsStayBehind(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        RealmExpectation expected = stone();
        ServerLevel realm = realm(helper, expected);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-parrot");
        Vec3 start = helper.absoluteVec(new Vec3(2.5, 1, 2.5));
        player.teleportTo(helper.getLevel(), start.x, start.y, start.z, Set.of(), 0.0F, 0.0F, true);
        unlock(helper, player, expected);

        UUID first = perchParrot(helper, player, helper.getLevel());
        helper.assertTrue(teleport(player, realm, IN_REALM), "the player enters the realm");
        helper.assertTrue(player.getShoulderEntityLeft().isEmpty(), "the shoulder is empty after the trip");
        helper.assertTrue(helper.getLevel().getEntity(first) instanceof Parrot,
                "the parrot stayed in Overworld, the level the player left");
        helper.assertTrue(realm.getEntity(first) == null, "the parrot did not come along");

        long chunk = ChunkPos.containing(BlockPos.containing(IN_REALM)).pack();
        realm.getChunk(ChunkPos.getX(chunk), ChunkPos.getZ(chunk));
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(realm.areEntitiesLoaded(chunk), "the realm's chunk is loading"))
                .thenExecute(() -> {
                    UUID second = perchParrot(helper, player, realm);
                    ServerPlayer respawned = server.getPlayerList().respawn(player, false, Entity.RemovalReason.KILLED);
                    try {
                        helper.assertTrue(respawned.getShoulderEntityLeft().isEmpty(),
                                "the respawned player has no parrot");
                        helper.assertTrue(realm.getEntity(second) instanceof Parrot,
                                "the parrot stayed in the realm at the death");
                    } finally {
                        server.getPlayerList().remove(respawned);
                    }
                })
                .thenSucceed();
    }

    /** A bed in the realm sets no spawn point and does not explode: a player always respawns in Overworld. */
    @QaGameTest
    public static void bedsInTheRealmSetNoSpawnAndDoNotExplode(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        RealmExpectation expected = stone();
        ServerLevel realm = realm(helper, expected);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-bed");
        try {
            unlock(helper, player, expected);
            helper.assertTrue(teleport(player, realm, IN_REALM), "the player enters the realm");
            BlockPos foot = BlockPos.containing(IN_REALM).east();
            BlockPos head = foot.north();
            BlockState bed = Blocks.RED_BED.defaultBlockState().setValue(BedBlock.FACING, Direction.NORTH);
            realm.setBlockAndUpdate(foot, bed.setValue(BedBlock.PART, BedPart.FOOT));
            realm.setBlockAndUpdate(head, bed.setValue(BedBlock.PART, BedPart.HEAD));
            realm.setBlockAndUpdate(foot.below(), Blocks.STONE.defaultBlockState());
            realm.setBlockAndUpdate(head.below(), Blocks.STONE.defaultBlockState());

            // As a right-click on the bed: where beds explode (the Nether), this is the explosion.
            realm.getBlockState(head).useWithoutItem(realm, player,
                    new BlockHitResult(Vec3.atCenterOf(head), Direction.UP, head, false));
            helper.assertTrue(player.startSleepInBed(head).left().isPresent(), "nobody sleeps in the realm");
            helper.assertFalse(player.isSleeping(), "the player is not asleep");
            helper.assertTrue(player.getRespawnConfig() == null, "a bed in the realm sets no spawn point");
            helper.assertTrue(realm.getBlockState(head).is(Blocks.RED_BED)
                    && realm.getBlockState(foot).is(Blocks.RED_BED), "the bed did not explode");
        } finally {
            server.getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /**
     * The realm is one walkable cave floor under a ceiling (Matěj, 2026-10-15): bedrock at the bottom and the top,
     * and in most columns around the origin a floor at about y 52 (RLM-893) with tens of blocks of air above it; walls
     * and a few cave entrances (RLM-894, {@link RealmCaveGameTests}) fill the rest. Siltstone lies below the floor
     * (its mix with other stones: {@link RealmStoneGameTests}) with the ancient debris, coreslate in the ceiling
     * (swapped, Matěj, 2026-12-31, RLM-901), mottlestone in patches. Logs the measured shape.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void theRealmIsOneCaveFloorUnderACeiling(GameTestHelper helper) {
        ServerLevel realm = realm(helper, stone());
        int open = 0;
        int columns = 0;
        int lowestFloor = Integer.MAX_VALUE;
        int highestFloor = Integer.MIN_VALUE;
        int debris = 0;
        int debrisAboveFloor = 0;
        int siltstoneBelow = 0;
        int siltstoneAboveFloor = 0;
        int coreslateAbove = 0;
        int mottlestone = 0;
        // The other tests' bed and its stone, and the fossils on the floor, are not the realm's terrain.
        Set<Block> stones = Set.of(GeneratedBlocks.VAULTSTONE.get(), GeneratedBlocks.CORESLATE.get(),
                GeneratedBlocks.MOTTLESTONE.get(), GeneratedBlocks.SILTSTONE.get(), Blocks.GRAVEL, Blocks.TUFF);
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int chunkX = -2; chunkX < 2; chunkX++) {
            for (int chunkZ = -2; chunkZ < 2; chunkZ++) {
                ChunkAccess chunk = realm.getChunk(chunkX, chunkZ);
                ChunkPos chunkPos = chunk.getPos();
                for (int x = 0; x < 16; x++) {
                    for (int z = 0; z < 16; z++) {
                        int worldX = chunkPos.getMinBlockX() + x;
                        int worldZ = chunkPos.getMinBlockZ() + z;
                        columns++;
                        helper.assertTrue(chunk.getBlockState(pos.set(worldX, 0, worldZ)).is(Blocks.BEDROCK),
                                "bedrock at the realm's bottom");
                        helper.assertTrue(chunk.getBlockState(pos.set(worldX, 127, worldZ)).is(Blocks.BEDROCK),
                                "bedrock at the realm's top");
                        for (int y = 1; y < 127; y++) {
                            BlockState state = chunk.getBlockState(pos.set(worldX, y, worldZ));
                            if (state.is(GeneratedBlocks.SILTSTONE.get())) {
                                siltstoneBelow += y < 40 ? 1 : 0;
                                siltstoneAboveFloor += y > 50 ? 1 : 0;
                            }
                            coreslateAbove += y > 110 && state.is(GeneratedBlocks.CORESLATE.get()) ? 1 : 0;
                            mottlestone += state.is(GeneratedBlocks.MOTTLESTONE.get()) ? 1 : 0;
                            if (state.is(Blocks.ANCIENT_DEBRIS)) {
                                debris++;
                                if (y > 46) {
                                    debrisAboveFloor++;
                                }
                            }
                        }
                        IntPredicate solid = y -> stones.contains(
                                chunk.getBlockState(pos.set(worldX, y, worldZ)).getBlock());
                        int floor = floorBelow(solid);
                        if (floor >= ENTRANCE_BELOW && ceilingAbove(solid) - floor > OPEN_HEIGHT) {
                            open++;
                            lowestFloor = Math.min(lowestFloor, floor);
                            highestFloor = Math.max(highestFloor, floor);
                        }
                    }
                }
            }
        }
        LOGGER.info("Undervault around its origin: {} of {} columns open, floor at y {} to {}, {} ancient debris "
                + "({} above y 46)", open, columns, lowestFloor, highestFloor, debris, debrisAboveFloor);
        helper.assertTrue(open * 2 >= columns, "at least half the columns are open cave: " + open + " of " + columns);
        helper.assertTrue(lowestFloor >= LOWEST_FLOOR && highestFloor <= HIGHEST_FLOOR,
                "the walkable floor lies at about y 52: y " + lowestFloor + " to " + highestFloor);
        helper.assertValueEqual(debrisAboveFloor, 0, "ancient debris above the floor");
        helper.assertTrue(debris > 0, "ancient debris lies below the floor");
        helper.assertTrue(siltstoneBelow > columns * 15, "siltstone below the floor: " + siltstoneBelow + " blocks");
        helper.assertValueEqual(siltstoneAboveFloor, 0, "siltstone above y 50");
        helper.assertTrue(coreslateAbove > columns * 10, "coreslate in the ceiling: " + coreslateAbove + " blocks");
        helper.assertTrue(mottlestone > 0, "patches of mottlestone");
        assertCaveShape(helper, realm);
        assertWalls(helper, realm);
        helper.succeed();
    }

    /**
     * The floor of a column: the first solid block going down from {@link #OPEN_Y}, or -1 where that height lies in a
     * wall. Downwards, because caves under the floor are no floor (RLM-894); where one opens onto the floor, it is the
     * cave's own ground, below {@link #ENTRANCE_BELOW}.
     */
    static int floorBelow(IntPredicate solid) {
        if (solid.test(OPEN_Y)) {
            return -1;
        }
        int y = OPEN_Y;
        while (y > 0 && !solid.test(y)) {
            y--;
        }
        return y;
    }

    /** Whether a generated block is no part of the terrain: air, or the pebbles on the floor (RLM-900). */
    static boolean isOpen(BlockState state) {
        return state.isAir() || state.getBlock() instanceof PebblesBlock;
    }

    /** The ceiling of a column: the first solid block going up from {@link #OPEN_Y}. */
    static int ceilingAbove(IntPredicate solid) {
        int y = OPEN_Y;
        while (y < 127 && !solid.test(y)) {
            y++;
        }
        return y;
    }

    /**
     * Matěj's ore table (2026-10-25, RLM-449): iron, gold and emerald anywhere, below the floor too, as our ores set in
     * Vaultstone (RLM-897), and so the gems, far rarer (RLM-898); ancient debris only below the floor, about twice the Nether's rate; no other ore, so none of
     * vanilla's (coal and diamond stay Overworld's). Logs each ore per chunk, how many of them touch air in their chunk
     * (what a player walking the cave sees; the ores in the rock are found by digging) and how many lie in the rock
     * under the floor.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void theRealmGeneratesMatejsOreTable(GameTestHelper helper) {
        ServerLevel realm = realm(helper, stone());
        List<Block> ours = List.of(GeneratedBlocks.VAULTSTONE_IRON_ORE.get(), GeneratedBlocks.VAULTSTONE_GOLD_ORE.get(),
                GeneratedBlocks.VAULTSTONE_EMERALD_ORE.get());
        List<Block> gems = List.of(GeneratedBlocks.VAULTSTONE_RUBY_ORE.get(), GeneratedBlocks.VAULTSTONE_SAPPHIRE_ORE.get(),
                GeneratedBlocks.VAULTSTONE_TOPAZ_ORE.get());
        Map<Block, int[]> ores = new LinkedHashMap<>(); // blocks, those touching air in their chunk, those below y 40
        ours.forEach(ore -> ores.put(ore, new int[3]));
        gems.forEach(ore -> ores.put(ore, new int[3]));
        ores.put(Blocks.ANCIENT_DEBRIS, new int[3]);
        int chunks = 0;
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int chunkX = -2; chunkX < 2; chunkX++) {
            for (int chunkZ = -2; chunkZ < 2; chunkZ++) {
                ChunkAccess chunk = realm.getChunk(chunkX, chunkZ);
                chunks++;
                ChunkPos chunkPos = chunk.getPos();
                for (int x = 0; x < 16; x++) {
                    for (int z = 0; z < 16; z++) {
                        for (int y = 1; y < 127; y++) {
                            BlockState state = chunk.getBlockState(
                                    pos.set(chunkPos.getMinBlockX() + x, y, chunkPos.getMinBlockZ() + z));
                            int[] count = ores.get(state.getBlock());
                            if (count == null) {
                                helper.assertFalse(state.is(Tags.Blocks.ORES), state + " in Undervault at " + pos);
                                continue;
                            }
                            count[0]++;
                            count[1] += touchesAir(chunk, pos) ? 1 : 0;
                            count[2] += y < ENTRANCE_BELOW ? 1 : 0;
                        }
                    }
                }
            }
        }
        StringBuilder table = new StringBuilder();
        for (Map.Entry<Block, int[]> ore : ores.entrySet()) {
            table.append(String.format(Locale.ROOT, " %s %.1f (%.1f seen, %.1f below y %d)",
                    BuiltInRegistries.BLOCK.getKey(ore.getKey()).getPath(), ore.getValue()[0] / (double) chunks,
                    ore.getValue()[1] / (double) chunks, ore.getValue()[2] / (double) chunks, ENTRANCE_BELOW));
        }
        LOGGER.info("Undervault's ores per chunk over {} chunks:{}", chunks, table);
        for (Block ore : ours) {
            helper.assertTrue(ore.defaultBlockState().is(Tags.Blocks.ORES), ore + " is an ore by its tags");
            helper.assertTrue(ores.get(ore)[1] > 0, ore + " where a player sees it");
            helper.assertTrue(ores.get(ore)[2] > 0, ore + " in the rock under the floor");
        }
        // Too rare to expect each of them in the cave's sight here; RealmStoneGameTests measures them in 64 chunks.
        for (Block gem : gems) {
            helper.assertTrue(gem.defaultBlockState().is(Tags.Blocks.ORES), gem + " is an ore by its tags");
            helper.assertTrue(ores.get(gem)[0] > 0, gem + " in the realm");
        }
        // Two large and three small veins lay about 3.8 blocks a chunk (RLM-895); W2a's one of each, half that.
        helper.assertTrue(ores.get(Blocks.ANCIENT_DEBRIS)[0] >= chunks * 2,
                "ancient debris at about twice the Nether's rate: " + ores.get(Blocks.ANCIENT_DEBRIS)[0] + " in "
                        + chunks + " chunks");
        helper.assertValueEqual(ores.get(Blocks.ANCIENT_DEBRIS)[1], 0, "ancient debris touching air");
        helper.succeed();
    }

    /** Whether a side of the block at {@code pos} faces air inside its chunk. */
    private static boolean touchesAir(ChunkAccess chunk, BlockPos pos) {
        ChunkPos chunkPos = chunk.getPos();
        for (Direction direction : Direction.values()) {
            BlockPos side = pos.relative(direction);
            if (chunkPos.contains(side) && chunk.getBlockState(side).isAir()) {
                return true;
            }
        }
        return false;
    }

    /**
     * The terrain's density function over 2,048 by 2,048 blocks, one column every 16 blocks, without generating the
     * chunks: most columns are open cave whose floor lies within a few blocks of y 52 under a ceiling at about y 100,
     * and the rest are walls from floor to ceiling, with their tunnels. Cave entrances are open, but have no floor at
     * that height, so the floor's heights leave them out.
     */
    private static void assertCaveShape(GameTestHelper helper, ServerLevel realm) {
        DensityFunction density = realm.getChunkSource().randomState().router().finalDensity();
        int columns = 0;
        int open = 0;
        int entrances = 0;
        int floorNear52 = 0;
        int ceilingHigh = 0;
        for (int x = -1024; x < 1024; x += 16) {
            for (int z = -1024; z < 1024; z += 16) {
                columns++;
                IntPredicate solid = solid(density, x, z);
                int floor = floorBelow(solid);
                int ceiling = ceilingAbove(solid);
                if (floor >= 0 && ceiling - floor > OPEN_HEIGHT) {
                    open++;
                    entrances += floor < ENTRANCE_BELOW ? 1 : 0;
                    floorNear52 += floor >= 46 && floor <= 60 ? 1 : 0;
                    ceilingHigh += ceiling >= 85 ? 1 : 0;
                }
            }
        }
        LOGGER.info("Undervault's density over 2,048 blocks: {} of {} columns open, {} of them cave entrances, "
                + "{} with the floor at y 46 to 60, {} with the ceiling at y 85 or above", open, columns, entrances,
                floorNear52, ceilingHigh);
        helper.assertTrue(open >= columns * 3 / 4, "mostly open cave: " + open + " of " + columns + " columns");
        int floors = open - entrances;
        helper.assertTrue(floorNear52 >= floors * 95 / 100,
                "one walkable floor near y 52: " + floorNear52 + " of " + floors);
        helper.assertTrue(ceilingHigh >= open * 95 / 100, "a high ceiling: " + ceilingHigh + " of " + open);
    }

    /**
     * The full-height walls over the same 2,048 by 2,048 blocks, one column every 4 blocks: 10 % to 16 % of the columns
     * hold no air between {@link #WALL_FROM_Y} and {@link #WALL_TO_Y}, and the open runs between two such walls, along
     * x and along z, are on average at most 0.70 of what they were before RLM-893. The free-standing pillars are no
     * walls and count as open here ({@link RealmPillarGameTests} measures them). Logs both.
     */
    private static void assertWalls(GameTestHelper helper, ServerLevel realm) {
        DensityFunction density = realm.getChunkSource().randomState().router().finalDensity();
        DensityFunction pillars = RealmCaveGameTests.inRealm(realm, "undervault_columns");
        int size = 2048 / 4;
        boolean[][] wall = new boolean[size][size];
        int walls = 0;
        for (int i = 0; i < size; i++) {
            for (int j = 0; j < size; j++) {
                IntPredicate solid = solid(density, -1024 + 4 * i, -1024 + 4 * j);
                int y = WALL_FROM_Y;
                while (y <= WALL_TO_Y && solid.test(y)) {
                    y++;
                }
                wall[i][j] = y > WALL_TO_Y && !solid(pillars, -1024 + 4 * i, -1024 + 4 * j).test(OPEN_Y);
                walls += wall[i][j] ? 1 : 0;
            }
        }
        double share = walls / (double) (size * size);
        double runX = 4 * meanOpenRun(size, (row, at) -> wall[at][row]);
        double runZ = 4 * meanOpenRun(size, (row, at) -> wall[row][at]);
        String measured = String.format(Locale.ROOT,
                "%.1f %% of the columns are wall, the mean open run is %.0f blocks along x and %.0f along z",
                100 * share, runX, runZ);
        LOGGER.info("Undervault's full-height walls over 2,048 blocks: {}", measured);
        helper.assertTrue(share >= 0.10 && share <= 0.16, "10 % to 16 % full-height wall: " + measured);
        helper.assertTrue(runX <= 0.70 * OLD_RUN_X && runZ <= 0.70 * OLD_RUN_Z,
                "the walls stand at least 30 % closer than before RLM-893: " + measured);
    }

    /** The mean length of the open runs between two walls, over every row; runs cut off by the sample's edge don't count. */
    private static double meanOpenRun(int size, WallGrid wall) {
        int runs = 0;
        int open = 0;
        for (int row = 0; row < size; row++) {
            int lastWall = -1;
            for (int at = 0; at < size; at++) {
                if (wall.isWall(row, at)) {
                    if (lastWall >= 0 && at - lastWall > 1) {
                        runs++;
                        open += at - lastWall - 1;
                    }
                    lastWall = at;
                }
            }
        }
        return runs == 0 ? 0 : open / (double) runs;
    }

    @FunctionalInterface
    private interface WallGrid {
        boolean isWall(int row, int at);
    }

    /** Whether the terrain's density function puts rock at a height of the column at {@code x}, {@code z}. */
    static IntPredicate solid(DensityFunction density, int x, int z) {
        return y -> density.compute(new DensityFunction.SinglePointContext(x, y, z)) > 0;
    }

    /**
     * Done when of RLM-893: a fossil that {@code /place structure} puts into the open cave stands on the walkable
     * floor, in every chunk of a row that is open cave all over.
     */
    @QaGameTest(timeoutTicks = 200)
    public static void aPlacedFossilStandsOnTheFloor(GameTestHelper helper) {
        ServerLevel realm = realm(helper, stone());
        DensityFunction density = realm.getChunkSource().randomState().router().finalDensity();
        Holder.Reference<Structure> fossil = realm.registryAccess().lookupOrThrow(Registries.STRUCTURE)
                .getOrThrow(ResourceKey.create(Registries.STRUCTURE,
                        Identifier.parse("realmforge:undervault_fossil")));
        int placed = 0;
        for (int chunkX = -400; placed < 3 && chunkX < -340; chunkX += 4) {
            ChunkPos chunk = new ChunkPos(chunkX, -400);
            if (!isOpenCave(density, chunk)) {
                continue;
            }
            ChunkPos.rangeClosed(chunk, 1).forEach(near -> realm.getChunk(near.x(), near.z()));
            BlockPos middle = chunk.getMiddleBlockPosition(OPEN_Y);
            helper.getLevel().getServer().getCommands().performPrefixedCommand(
                    helper.getLevel().getServer().createCommandSourceStack().withLevel(realm),
                    String.format(Locale.ROOT, "place structure realmforge:undervault_fossil %d %d %d", middle.getX(),
                            middle.getY(), middle.getZ()));
            // The command's own start: the same seed and chunk give the same place.
            StructureStart start = fossil.value().generate(fossil, realm.dimension(), realm.registryAccess(),
                    realm.getChunkSource().getGenerator(), realm.getChunkSource().getGenerator().getBiomeSource(),
                    realm.getChunkSource().randomState(), realm.getStructureManager(), realm.getSeed(), chunk, 0, realm,
                    biome -> true);
            helper.assertTrue(start.isValid(), "a fossil has a place in the open chunk " + chunk);
            // The piece's own box: the start's is 12 blocks wider on every side, for the terrain adaptation.
            BoundingBox box = start.getPieces().getFirst().getBoundingBox();
            boolean bones = false;
            boolean onTheFloor = false;
            for (BlockPos pos : BlockPos.betweenClosed(box.minX(), box.minY(), box.minZ(), box.maxX(), box.minY(),
                    box.maxZ())) {
                bones |= realm.getBlockState(pos).is(Blocks.BONE_BLOCK);
                onTheFloor |= floorBelow(solid(density, pos.getX(), pos.getZ())) == pos.getY();
            }
            LOGGER.info("The fossil placed in chunk {} stands at y {} to {}", chunk, box.minY(), box.maxY());
            helper.assertTrue(bones, "the command placed the fossil's bones at " + box);
            helper.assertTrue(onTheFloor && box.minY() >= LOWEST_FLOOR && box.minY() <= HIGHEST_FLOOR,
                    "the fossil's lowest layer is set into the walkable floor: " + box);
            placed++;
        }
        helper.assertValueEqual(placed, 3, "fossils placed in chunks of open cave");
        helper.succeed();
    }

    /** Whether the open cave fills a chunk: no wall and no cave entrance at any of its corners or its middle. */
    private static boolean isOpenCave(DensityFunction density, ChunkPos chunk) {
        for (int[] column : new int[][] {{0, 0}, {15, 0}, {0, 15}, {15, 15}, {8, 8}}) {
            IntPredicate solid = solid(density, chunk.getMinBlockX() + column[0], chunk.getMinBlockZ() + column[1]);
            int floor = floorBelow(solid);
            if (floor < LOWEST_FLOOR || ceilingAbove(solid) - floor <= OPEN_HEIGHT) {
                return false;
            }
        }
        return true;
    }

    /** The realm's dimension: its type links at 1:8, as the Nether's, with no skylight; it is the content's realm. */
    @QaGameTest
    public static void theRealmDimensionIsTheContents(GameTestHelper helper) {
        RealmExpectation expected = stone();
        ServerLevel realm = realm(helper, expected);
        helper.assertValueEqual(realm.dimensionType().coordinateScale(), 8.0, "the realm's coordinate scale");
        helper.assertFalse(realm.dimensionType().hasSkyLight(), "the realm has no sky light");
        helper.assertTrue(realm.dimensionType().hasCeiling(), "the realm has a ceiling");
        helper.assertTrue(Realms.isRealm(realm.registryAccess(), realm.dimension()), "the dimension is a realm");
        helper.assertFalse(Realms.isRealm(realm.registryAccess(), Level.OVERWORLD), "Overworld is no realm");
        helper.succeed();
    }

    static RealmExpectation stone() {
        return GeneratedRealmExpectations.REALMS.stream()
                .filter(realm -> realm.id().equals("realmforge:stone"))
                .findFirst()
                .orElseThrow();
    }

    static ServerLevel realm(GameTestHelper helper, RealmExpectation expected) {
        ResourceKey<Level> dimension = ResourceKey.create(Registries.DIMENSION, Identifier.parse(expected.dimension()));
        ServerLevel level = helper.getLevel().getServer().getLevel(dimension);
        helper.assertTrue(level != null, "the GameTest world has no " + expected.dimension() + " dimension");
        return level;
    }

    static void award(GameTestHelper helper, ServerPlayer player, String advancement) {
        AdvancementHolder holder = player.level().getServer().getAdvancements().get(Identifier.parse(advancement));
        helper.assertTrue(holder != null, "the realm's unlock advancement exists: " + advancement);
        for (String criterion : holder.value().criteria().keySet()) {
            player.getAdvancements().award(holder, criterion);
        }
    }

    /**
     * What a realm's dimension rules ask of a player: its unlock and its entry level (RLM-306). For the tests that are
     * about something else than access.
     */
    static void unlock(GameTestHelper helper, ServerPlayer player, RealmExpectation expected) {
        award(helper, player, expected.unlockAdvancement());
        setLevel(player, Math.max(Characters.level(player), entryLevel(helper, expected)));
    }

    /** The realm's entry level: the lowest level of its band, which its dimension rules require and floor mobs at. */
    static int entryLevel(GameTestHelper helper, RealmExpectation expected) {
        Realm realm = helper.getLevel().registryAccess().lookupOrThrow(WorldRegistries.REALM)
                .getValue(Identifier.parse(expected.id()));
        helper.assertTrue(realm != null && realm.levels().isPresent(), expected.id() + " has a level band");
        return realm.levels().orElseThrow().lowest();
    }

    /** Sets a player's character level, as the level attachment holds it for a player without a character too. */
    static void setLevel(ServerPlayer player, int level) {
        player.setData(StatsAttachments.LEVEL, new EntityLevel(level));
    }

    /** A teleport as {@code /tp} and waystone warps make one; true when it happened. */
    static boolean teleport(ServerPlayer player, ServerLevel level, Vec3 to) {
        return player.teleportTo(level, to.x, to.y, to.z, Set.of(), 0.0F, 0.0F, true);
    }

    private static TeleportTransition transition(ServerLevel level, Vec3 to) {
        return new TeleportTransition(level, to, Vec3.ZERO, 0.0F, 0.0F, TeleportTransition.DO_NOTHING);
    }

    /** Spawns a parrot tamed by the player in {@code level} at the player, and puts it on their left shoulder. */
    private static UUID perchParrot(GameTestHelper helper, ServerPlayer player, ServerLevel level) {
        Parrot parrot = EntityType.PARROT.create(level, EntitySpawnReason.COMMAND);
        helper.assertTrue(parrot != null, "a parrot can be created");
        parrot.snapTo(player.getX(), player.getY(), player.getZ());
        parrot.tame(player);
        helper.assertTrue(level.addFreshEntity(parrot), "the parrot is added to its level");
        UUID id = parrot.getUUID();
        // A parrot perches only on a player standing on the ground; a fake player that was just teleported is not.
        player.setOnGround(true);
        helper.assertTrue(parrot.setEntityOnShoulder(player), "the parrot sits on the player's shoulder");
        helper.assertFalse(player.getShoulderEntityLeft().isEmpty(), "the shoulder holds the parrot");
        List<Parrot> left = level.getEntitiesOfClass(Parrot.class, new AABB(player.blockPosition()).inflate(4));
        helper.assertTrue(left.isEmpty(), "on the shoulder, the parrot is no entity");
        return id;
    }
}
