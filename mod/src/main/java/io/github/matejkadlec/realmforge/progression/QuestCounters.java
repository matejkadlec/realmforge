package io.github.matejkadlec.realmforge.progression;

import it.unimi.dsi.fastutil.longs.LongSet;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.pools.ListPoolElement;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElement;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.level.block.BreakBlockEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Raises the statistics of the quests' counted tasks (RLM-716, architecture 16), what FTB Quests' own tasks cannot
 * count: kills inside a structure, broken blocks, and a place inside a structure reached. Each {@link QuestCounter} says
 * what raises its statistic; FTB Quests' stat task reads the statistic.
 */
public final class QuestCounters {
    /** How often the places to reach are checked, in ticks. */
    private static final int REACH_INTERVAL = 20;

    private QuestCounters() {
    }

    /** A kill counts for the player who gets the credit, when the victim or that player stands in the structure. */
    static void onDeath(LivingDeathEvent event) {
        LivingEntity victim = event.getEntity();
        if (victim.level() instanceof ServerLevel level && victim.getLastHurtByPlayer() instanceof ServerPlayer player) {
            for (QuestCounter counter : counters(level.getServer(), QuestCounter.Event.KILL)) {
                if (counter.matches(victim) && (isInside(level, victim.blockPosition(), counter)
                        || isInside(player.level(), player.blockPosition(), counter))) {
                    award(player, counter);
                }
            }
        }
    }

    /** A block broken in Survival or Adventure mode counts where it stood. */
    static void onBlockBroken(BreakBlockEvent event) {
        if (event.getPlayer() instanceof ServerPlayer player && player.gameMode.isSurvival()) {
            ServerLevel level = player.level();
            for (QuestCounter counter : counters(level.getServer(), QuestCounter.Event.BLOCK_BREAK)) {
                if (counter.matches(event.getState())
                        && (counter.structures().isEmpty() || isInside(level, event.getPos(), counter))) {
                    award(player, counter);
                }
            }
        }
    }

    /** Once a second, while a quest has a place to reach: the statistic of a place goes to 1 the first time. */
    static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getTickCount() % REACH_INTERVAL != 0) {
            return;
        }
        List<QuestCounter> counters = counters(server, QuestCounter.Event.REACH);
        if (counters.isEmpty()) {
            return;
        }
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            if (player.isSpectator() || !player.level().structureManager().hasAnyStructureAt(player.blockPosition())) {
                continue;
            }
            for (QuestCounter counter : counters) {
                if (count(player, counter) == 0 && hasReached(player, counter)) {
                    award(player, counter);
                }
            }
        }
    }

    private static List<QuestCounter> counters(MinecraftServer server, QuestCounter.Event event) {
        return server.registryAccess().lookupOrThrow(ProgressionRegistries.QUEST_COUNTER).stream()
                .filter(counter -> counter.event() == event).toList();
    }

    private static boolean isInside(ServerLevel level, BlockPos pos, QuestCounter counter) {
        return startsAt(level, pos, counter).stream().anyMatch(start -> hasPieceAt(start, pos, counter.piece()));
    }

    private static boolean hasReached(ServerPlayer player, QuestCounter counter) {
        BlockPos pos = player.blockPosition();
        return startsAt(player.level(), pos, counter).stream().anyMatch(start -> hasPieceAt(start, pos, counter.piece())
                && counter.height().map(height -> player.getY() - lowestBlock(start) >= height).orElse(true));
    }

    /** By the pieces: the start's own box is 12 blocks larger each way for a structure that adapts the terrain. */
    private static int lowestBlock(StructureStart start) {
        return start.getPieces().stream().mapToInt(piece -> piece.getBoundingBox().minY()).min().orElseThrow();
    }

    /** The counter's structures whose start is known in the chunk of {@code pos}, which may lie outside their pieces. */
    private static List<StructureStart> startsAt(ServerLevel level, BlockPos pos, QuestCounter counter) {
        StructureManager manager = level.structureManager();
        Registry<Structure> structures = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
        List<StructureStart> starts = new ArrayList<>();
        for (Map.Entry<Structure, LongSet> reference : manager.getAllStructuresAt(pos).entrySet()) {
            Holder<Structure> structure = structures.wrapAsHolder(reference.getKey());
            if (counter.structures().stream().anyMatch(wanted -> QuestCounter.matches(wanted, structure))) {
                manager.fillStartsForStructure(reference.getKey(), reference.getValue(), starts::add);
            }
        }
        return starts;
    }

    private static boolean hasPieceAt(StructureStart start, BlockPos pos, Optional<String> template) {
        return start.getPieces().stream().anyMatch(piece -> piece.getBoundingBox().isInside(pos)
                && template.map(text -> isBuiltFrom(piece, text)).orElse(true));
    }

    private static boolean isBuiltFrom(StructurePiece piece, String text) {
        return piece instanceof PoolElementStructurePiece jigsaw && isBuiltFrom(jigsaw.getElement(), text);
    }

    /** Whether the id of a template of {@code element} contains {@code text}; a list places all its elements at once. */
    private static boolean isBuiltFrom(StructurePoolElement element, String text) {
        return switch (element) {
            case SinglePoolElement single -> single.getTemplateLocation().toString().contains(text);
            case ListPoolElement list -> list.getElements().stream().anyMatch(part -> isBuiltFrom(part, text));
            default -> false;
        };
    }

    private static int count(ServerPlayer player, QuestCounter counter) {
        Identifier statistic = BuiltInRegistries.CUSTOM_STAT.getValue(counter.statistic());
        return statistic == null ? 0 : player.getStats().getValue(Stats.CUSTOM.get(statistic));
    }

    /** Raises the counter's statistic, by the registered instance, which statistics are kept by. */
    private static void award(ServerPlayer player, QuestCounter counter) {
        Identifier statistic = BuiltInRegistries.CUSTOM_STAT.getValue(counter.statistic());
        if (statistic != null) {
            player.awardStat(statistic);
        }
    }
}
