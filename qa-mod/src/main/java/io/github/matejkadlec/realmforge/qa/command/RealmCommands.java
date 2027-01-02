package io.github.matejkadlec.realmforge.qa.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.DynamicCommandExceptionType;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import io.github.matejkadlec.realmforge.world.PebblesBlock;
import io.github.matejkadlec.realmforge.world.WorldRegistries;
import io.github.matejkadlec.realmforge.world.realm.PortalSpots;
import io.github.matejkadlec.realmforge.world.realm.Realm;
import io.github.matejkadlec.realmforge.world.realm.RealmPortalBlocks;
import io.github.matejkadlec.realmforge.world.realm.RealmPortalLinker;
import io.github.matejkadlec.realmforge.world.realm.RealmPortals;
import io.github.matejkadlec.realmforge.world.realm.Realms;
import java.util.Comparator;
import java.util.Locale;
import java.util.Objects;
import java.util.Set;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.IdentifierArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * {@code /qa realm} for realms without the realm portal (W2a; the portal, W2b, needs a frame and a signet):
 * <ul>
 *   <li>{@code /qa realm enter <realm> [<x> <z>]} takes the player to the realm's floor at x, z (0, 0 by default):
 *       the highest standing spot below y {@value #SEARCH_FROM_Y} with two blocks of air above it, in a realm never
 *       below its arrival heights, so not in a cave under the floor (RLM-894): over a cave entrance or in a wall, the
 *       nearest floor within {@value #FLOOR_RADIUS} blocks, and never the inside of a hollow pillar (RLM-899), which has
 *       no way out. It moves the player as {@code /tp} does, so a player
 *       without the realm's unlock is refused as on every way in;
 *   <li>{@code /qa realm unlock <realm>} and {@code /qa realm lock <realm>} grant and revoke the realm's unlock
 *       advancement, as {@code /advancement grant|revoke @s only realmforge:realm/<realm>} does;
 *   <li>{@code /qa realm storm} starts a storm blink now on the nearest lit realm portal within
 *       {@value #STORM_RADIUS} blocks whose realm has one (RLM-300): in play it comes at random, about every 15
 *       seconds.
 * </ul>
 */
public final class RealmCommands {
    /** Where the floor search starts: above Undervault's floor (about y 52), below its ceiling (about y 100). */
    static final int SEARCH_FROM_Y = 72;
    /** How far {@code /qa realm enter} looks for a floor when its column has none. */
    static final int FLOOR_RADIUS = 16;
    /** How far {@code /qa realm storm} looks for a sealstone. */
    static final int STORM_RADIUS = 16;

    private static final SuggestionProvider<CommandSourceStack> REALMS = (context, builder) ->
            SharedSuggestionProvider.suggestResource(context.getSource().getServer().registryAccess()
                    .lookupOrThrow(WorldRegistries.REALM).keySet(), builder);
    private static final DynamicCommandExceptionType UNKNOWN_REALM =
            new DynamicCommandExceptionType(id -> Component.literal("Unknown realm " + id));
    private static final DynamicCommandExceptionType NO_LEVEL =
            new DynamicCommandExceptionType(id -> Component.literal("The dimension " + id + " is not loaded"));
    private static final DynamicCommandExceptionType NO_FLOOR =
            new DynamicCommandExceptionType(where -> Component.literal("No floor to stand on at " + where));
    private static final SimpleCommandExceptionType NO_STORM = new SimpleCommandExceptionType(Component.literal(
            "No lit realm portal with a storm within " + STORM_RADIUS + " blocks (Undervault's has one)"));

    private RealmCommands() {
    }

    static LiteralArgumentBuilder<CommandSourceStack> build() {
        return Commands.literal("realm")
                .then(Commands.literal("enter").then(Commands.argument("realm", IdentifierArgument.id()).suggests(REALMS)
                        .executes(context -> enter(context, 0, 0))
                        .then(Commands.argument("x", IntegerArgumentType.integer())
                                .then(Commands.argument("z", IntegerArgumentType.integer())
                                        .executes(context -> enter(context, IntegerArgumentType.getInteger(context, "x"),
                                                IntegerArgumentType.getInteger(context, "z")))))))
                .then(Commands.literal("unlock").then(Commands.argument("realm", IdentifierArgument.id())
                        .suggests(REALMS).executes(context -> unlock(context, true))))
                .then(Commands.literal("lock").then(Commands.argument("realm", IdentifierArgument.id())
                        .suggests(REALMS).executes(context -> unlock(context, false))))
                .then(Commands.literal("storm").executes(RealmCommands::storm));
    }

    private static int storm(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerPlayer player = context.getSource().getPlayerOrException();
        ServerLevel level = player.level();
        BlockPos sealstone = level.getPoiManager()
                .findAll(type -> type.is(RealmPortalBlocks.SEALSTONE_POI), pos -> RealmPortals.storms(level, pos),
                        player.blockPosition(), STORM_RADIUS, PoiManager.Occupancy.ANY)
                .min(Comparator.comparingDouble(pos -> pos.distSqr(player.blockPosition())))
                .orElseThrow(NO_STORM::create);
        RealmPortals.storm(level, sealstone);
        context.getSource().sendSuccess(() -> Component.literal(String.format(Locale.ROOT,
                "A storm blinks over the portal at %d %d %d", sealstone.getX(), sealstone.getY(), sealstone.getZ())),
                false);
        return 1;
    }

    private static int enter(CommandContext<CommandSourceStack> context, int x, int z) throws CommandSyntaxException {
        ServerPlayer player = context.getSource().getPlayerOrException();
        Realm realm = realm(context);
        ServerLevel level = context.getSource().getServer().getLevel(realm.dimension());
        if (level == null) {
            throw NO_LEVEL.create(realm.dimension().identifier());
        }
        int lowest = level.dimension() == Level.OVERWORLD ? level.getMinY() + 1 : realm.arrival().minY();
        BlockPos floor = nearestFloor(level, x, z, lowest);
        if (floor == null) {
            throw NO_FLOOR.create(x + ", " + z);
        }
        boolean moved = player.teleportTo(level, floor.getX() + 0.5, floor.getY() + 1, floor.getZ() + 0.5, Set.of(),
                player.getYRot(), player.getXRot(), true);
        if (!moved) {
            context.getSource().sendFailure(Component.literal("Refused: you lack the unlock of "
                    + IdentifierArgument.getId(context, "realm") + " (/qa realm unlock) or its entry level (/qa level)"));
            return 0;
        }
        context.getSource().sendSuccess(() -> Component.literal(String.format(Locale.ROOT, "Entered %s at %d %d %d",
                IdentifierArgument.getId(context, "realm"), floor.getX(), floor.getY() + 1, floor.getZ())), false);
        return 1;
    }

    private static int unlock(CommandContext<CommandSourceStack> context, boolean grant) throws CommandSyntaxException {
        ServerPlayer player = context.getSource().getPlayerOrException();
        Identifier id = IdentifierArgument.getId(context, "realm");
        realm(context);
        Identifier unlock = Realms.unlockAdvancement(ResourceKey.create(WorldRegistries.REALM, id));
        AdvancementHolder holder = context.getSource().getServer().getAdvancements().get(unlock);
        if (holder == null) {
            throw UNKNOWN_REALM.create(unlock);
        }
        for (String criterion : holder.value().criteria().keySet()) {
            if (grant) {
                player.getAdvancements().award(holder, criterion);
            } else {
                player.getAdvancements().revoke(holder, criterion);
            }
        }
        context.getSource().sendSuccess(() -> Component.literal((grant ? "Unlocked " : "Locked ") + id), false);
        return 1;
    }

    private static Realm realm(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        Identifier id = IdentifierArgument.getId(context, "realm");
        Realm realm = context.getSource().registryAccess().lookupOrThrow(WorldRegistries.REALM).getValue(id);
        if (realm == null) {
            throw UNKNOWN_REALM.create(id);
        }
        return realm;
    }

    /** The floor nearest to the column at {@code x}, {@code z}, its own first, or null without one near. */
    private static BlockPos nearestFloor(ServerLevel level, int x, int z, int lowest) {
        return BlockPos.betweenClosedStream(-FLOOR_RADIUS, 0, -FLOOR_RADIUS, FLOOR_RADIUS, 0, FLOOR_RADIUS)
                .map(BlockPos::immutable)
                .sorted(Comparator.comparingDouble(offset -> offset.distSqr(BlockPos.ZERO)))
                .map(offset -> floor(level, x + offset.getX(), z + offset.getZ(), lowest))
                .filter(Objects::nonNull)
                .filter(floor -> !PortalSpots.isInShaft(RealmPortalLinker.terrain(level), floor.above()))
                .findFirst().orElse(null);
    }

    /**
     * The highest block from {@link #SEARCH_FROM_Y} down to {@code lowest} whose top a player stands on, with two blocks
     * of air above it, or pebbles and air.
     */
    private static BlockPos floor(ServerLevel level, int x, int z, int lowest) {
        level.getChunk(x >> 4, z >> 4);
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos(x, SEARCH_FROM_Y, z);
        for (int y = SEARCH_FROM_Y; y >= lowest; y--) {
            pos.setY(y);
            BlockState feet = level.getBlockState(pos.above());
            if ((feet.isAir() || feet.getBlock() instanceof PebblesBlock) && level.getBlockState(pos.above(2)).isAir()
                    && level.getBlockState(pos).isFaceSturdy(level, pos, Direction.UP)) {
                return pos.immutable();
            }
        }
        return null;
    }
}
