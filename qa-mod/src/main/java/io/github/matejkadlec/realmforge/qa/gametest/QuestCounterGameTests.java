package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.progression.ProgressionRegistries;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestCounterSamples;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestCounterSamples.CounterSample;
import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import it.unimi.dsi.fastutil.longs.LongSet;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.locale.Language;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.BuiltinStructures;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.pieces.PiecesContainer;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-716: the tasks our mod counts in statistics of their own. The pipeline's sample counters
 * ({@link GeneratedQuestCounterSamples}) are raised in a pillager outpost as vanilla generates it, its base plate under
 * its watchtower, recorded in the chunks high above the test's platform, without its blocks.
 */
public final class QuestCounterGameTests {
    private static final int SKY = 40;

    private QuestCounterGameTests() {
    }

    /** Every sample has its registered statistic with a {@code Stat}, named as its task is titled, and its counter. */
    @QaGameTest
    public static void countersHaveTheirStatisticsNamedByTheirTasks(GameTestHelper helper) {
        for (CounterSample sample : GeneratedQuestCounterSamples.SAMPLES) {
            Identifier id = RealmforgeQa.id(sample.stat());
            Identifier registered = BuiltInRegistries.CUSTOM_STAT.getValue(id);
            helper.assertTrue(registered != null && Stats.CUSTOM.contains(registered), id + " has no Stat");
            helper.assertValueEqual(Language.getInstance().getOrDefault("stat." + id.toLanguageKey()), sample.title(),
                    "its name in the Statistics screen");
            helper.assertTrue(helper.getLevel().registryAccess().lookupOrThrow(ProgressionRegistries.QUEST_COUNTER)
                    .containsKey(id), id + " has no counter");
        }
        helper.succeed();
    }

    /** A kill counts when the victim or its killer stands in a piece, of the template the counter names if it does. */
    @QaGameTest
    public static void killsCountInsideTheStructure(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-counter-kill");
        try (Outpost outpost = Outpost.above(helper)) {
            BlockPos below = player.blockPosition();
            kill(helper, player, EntityType.HUSK, below);
            assertCount(helper, player, "husks", 0, "a kill below the outpost");
            kill(helper, player, EntityType.HUSK, outpost.plate);
            assertCount(helper, player, "husks", 1, "a husk on the base plate");
            assertCount(helper, player, "outpost_undead", 1, "it is undead");
            assertCount(helper, player, "village_undead", 0, "but not in a village");
            assertCount(helper, player, "tower_monsters", 0, "nor in the watchtower");
            kill(helper, player, EntityType.SPIDER, outpost.tower);
            assertCount(helper, player, "tower_monsters", 1, "a monster in the watchtower");
            assertCount(helper, player, "husks", 1, "a spider is no husk");
            kill(helper, player, EntityType.COW, outpost.tower);
            assertCount(helper, player, "tower_monsters", 1, "a cow is no monster");
            player.snapTo(Vec3.atBottomCenterOf(outpost.plate));
            kill(helper, player, EntityType.HUSK, below);
            assertCount(helper, player, "husks", 2, "a victim outside, its killer inside");
            assertCount(helper, player, "tower_monsters", 1, "the killer is not in the watchtower");
        } finally {
            CastGameTests.logout(player);
        }
        helper.succeed();
    }

    /** A block counts where it stood, for a player in Survival or Adventure mode. */
    @QaGameTest
    public static void brokenBlocksCount(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-counter-block");
        player.setGameMode(GameType.SURVIVAL);
        try (Outpost outpost = Outpost.above(helper)) {
            BlockPos outside = helper.absolutePos(new BlockPos(1, 1, 1));
            breakBlock(helper, player, Blocks.STONE, outside);
            assertCount(helper, player, "stone", 1, "stone anywhere");
            breakBlock(helper, player, Blocks.OAK_LOG, outside);
            assertCount(helper, player, "stone", 1, "a log is no stone");
            assertCount(helper, player, "outpost_logs", 0, "a log outside the outpost");
            breakBlock(helper, player, Blocks.OAK_LOG, outpost.plate);
            breakBlock(helper, player, Blocks.STONE, outpost.plate);
            assertCount(helper, player, "outpost_logs", 1, "the log inside it");
            assertCount(helper, player, "stone", 2, "stone inside it");
            player.setGameMode(GameType.CREATIVE);
            breakBlock(helper, player, Blocks.STONE, outside);
            assertCount(helper, player, "stone", 2, "stone in Creative mode");
        } finally {
            CastGameTests.logout(player);
        }
        helper.succeed();
    }

    /** A place counts once: a piece by its template, and a height above the structure's lowest block. */
    @QaGameTest(timeoutTicks = 200)
    public static void placesInsideAStructureCountOnce(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-counter-reach");
        Outpost outpost = Outpost.above(helper);
        helper.startSequence()
                .thenExecuteAfter(25, () -> {
                    assertCount(helper, player, "tower", 0, "below the outpost");
                    player.snapTo(Vec3.atBottomCenterOf(outpost.plate));
                })
                .thenExecuteAfter(25, () -> {
                    assertCount(helper, player, "tower", 0, "on the base plate");
                    player.snapTo(Vec3.atBottomCenterOf(outpost.tower));
                })
                .thenExecuteAfter(25, () -> {
                    assertCount(helper, player, "tower", 1, "in the watchtower");
                    assertCount(helper, player, "tower_top", 0, "at its foot");
                    player.snapTo(Vec3.atBottomCenterOf(outpost.tower.atY(outpost.bottom + 11)));
                })
                .thenExecuteAfter(25, () -> {
                    assertCount(helper, player, "tower_top", 0, "a block too low");
                    player.snapTo(Vec3.atBottomCenterOf(outpost.tower.atY(outpost.bottom + 12)));
                })
                .thenExecuteAfter(45, () -> {
                    assertCount(helper, player, "tower_top", 1, "high enough, two checks long");
                    assertCount(helper, player, "tower", 1, "the watchtower again");
                    outpost.close();
                    CastGameTests.logout(player);
                })
                .thenSucceed();
    }

    private static void kill(GameTestHelper helper, ServerPlayer player, EntityType<? extends Mob> type, BlockPos at) {
        ServerLevel level = helper.getLevel();
        Mob victim = type.spawn(level, at, EntitySpawnReason.TRIGGERED);
        helper.assertTrue(victim != null, "a victim spawned");
        victim.setLastHurtByPlayer(player, 100);
        victim.kill(level);
        helper.assertTrue(victim.isDeadOrDying(), "the victim died");
        victim.remove(Entity.RemovalReason.KILLED);
    }

    private static void breakBlock(GameTestHelper helper, ServerPlayer player, Block block, BlockPos at) {
        helper.getLevel().setBlockAndUpdate(at, block.defaultBlockState());
        helper.assertTrue(player.gameMode.destroyBlock(at), "the player broke the block");
    }

    private static void assertCount(GameTestHelper helper, ServerPlayer player, String sample, int expected,
            String what) {
        Identifier stat = BuiltInRegistries.CUSTOM_STAT.getValue(RealmforgeQa.id("quest_sample_" + sample));
        helper.assertValueEqual(player.getStats().getValue(Stats.CUSTOM.get(stat)), expected, sample + ": " + what);
    }

    /**
     * A generated pillager outpost, moved so that the middle of its watchtower's foot is {@value #SKY} blocks above the
     * platform's middle, and recorded in the chunks it covers, as world generation records it. Closing it puts the
     * chunks' structures back.
     */
    private static final class Outpost implements AutoCloseable {
        private final List<Runnable> restore = new ArrayList<>();
        /** A place in the watchtower, at its foot. */
        private final BlockPos tower;
        /** A place on the base plate beside the watchtower. */
        private final BlockPos plate;
        /** The structure's lowest block. */
        private final int bottom;

        private Outpost(GameTestHelper helper) {
            ServerLevel level = helper.getLevel();
            Holder.Reference<Structure> outpost = level.registryAccess().lookupOrThrow(Registries.STRUCTURE)
                    .getOrThrow(BuiltinStructures.PILLAGER_OUTPOST);
            BlockPos middle = helper.absolutePos(new BlockPos(2, 1 + SKY, 2));
            ChunkPos origin = ChunkPos.containing(middle);
            ChunkGenerator generator = level.getChunkSource().getGenerator();
            StructureStart generated = outpost.value().generate(outpost, level.dimension(), level.registryAccess(),
                    generator, generator.getBiomeSource(), level.getChunkSource().randomState(),
                    level.getStructureManager(), level.getSeed(), origin, 0, level, biome -> true);
            helper.assertTrue(generated.isValid(), "an outpost generated");
            List<StructurePiece> pieces = generated.getPieces();
            StructurePiece watchtower = piece(helper, pieces, "watchtower");
            StructurePiece base = piece(helper, pieces, "base_plate");
            BlockPos foot = footOf(watchtower);
            pieces.forEach(piece -> piece.move(middle.getX() - foot.getX(), middle.getY() - foot.getY(),
                    middle.getZ() - foot.getZ()));
            tower = footOf(watchtower);
            plate = beside(helper, base.getBoundingBox(), pieces);
            StructureStart start = new StructureStart(outpost.value(), origin, 0, new PiecesContainer(pieces));
            BoundingBox box = start.getBoundingBox();
            bottom = pieces.stream().mapToInt(piece -> piece.getBoundingBox().minY()).min().orElseThrow();
            for (int x = SectionPos.blockToSectionCoord(box.minX()); x <= SectionPos.blockToSectionCoord(box.maxX());
                    x++) {
                for (int z = SectionPos.blockToSectionCoord(box.minZ());
                        z <= SectionPos.blockToSectionCoord(box.maxZ()); z++) {
                    record(level.getChunk(x, z), outpost.value(), origin);
                }
            }
            record(level.getChunk(origin.x(), origin.z()), outpost.value(), origin);
            level.getChunk(origin.x(), origin.z()).setStartForStructure(outpost.value(), start);
        }

        static Outpost above(GameTestHelper helper) {
            return new Outpost(helper);
        }

        private void record(LevelChunk chunk, Structure structure, ChunkPos origin) {
            Map<Structure, StructureStart> starts = Map.copyOf(chunk.getAllStarts());
            Map<Structure, LongSet> references = new HashMap<>();
            chunk.getAllReferences().forEach((known, set) -> references.put(known, new LongOpenHashSet(set)));
            restore.addFirst(() -> {
                chunk.setAllStarts(starts);
                chunk.setAllReferences(references);
            });
            chunk.addReferenceForStructure(structure, origin.pack());
        }

        private static StructurePiece piece(GameTestHelper helper, List<StructurePiece> pieces, String template) {
            return pieces.stream()
                    .filter(piece -> piece instanceof PoolElementStructurePiece jigsaw
                            && jigsaw.getElement().toString().contains(template))
                    .findFirst().orElseThrow(() -> new IllegalStateException("the outpost has no " + template));
        }

        private static BlockPos footOf(StructurePiece piece) {
            BoundingBox box = piece.getBoundingBox();
            return box.getCenter().atY(box.minY());
        }

        /** A corner of {@code base} that no other piece covers. */
        private static BlockPos beside(GameTestHelper helper, BoundingBox base, List<StructurePiece> pieces) {
            for (BlockPos corner : List.of(new BlockPos(base.minX(), base.minY(), base.minZ()),
                    new BlockPos(base.maxX(), base.minY(), base.minZ()),
                    new BlockPos(base.minX(), base.minY(), base.maxZ()),
                    new BlockPos(base.maxX(), base.minY(), base.maxZ()))) {
                if (pieces.stream().filter(piece -> piece.getBoundingBox().isInside(corner)).count() == 1) {
                    return corner;
                }
            }
            throw new IllegalStateException("no free corner on the base plate");
        }

        @Override
        public void close() {
            restore.forEach(Runnable::run);
        }
    }
}
