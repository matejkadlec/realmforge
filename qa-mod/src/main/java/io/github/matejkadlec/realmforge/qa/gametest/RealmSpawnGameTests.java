package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.mob.custom.CustomMob;
import io.github.matejkadlec.realmforge.world.DimensionRules;
import io.github.matejkadlec.realmforge.world.MonsterCap;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.OptionalInt;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.random.Weighted;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.NaturalSpawner;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.MobSpawnSettings;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.entity.EntityTypeTest;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;
import org.slf4j.Logger;

/**
 * Undervault's natural spawns (RLM-618, RLM-937): its five mobs and nothing else, each with its share of the spawns and
 * in its groups, on the ground and never below the realm's floor (RLM-303), the Boulder Lurker asleep, and no more of
 * them than the realm's monster cap, in packs of at most two (RLM-1055). They spawn nowhere else, Overworld above all.
 */
public final class RealmSpawnGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** Undervault's floor for mobs' levels (RLM-303), its entry level. */
    private static final int FLOOR = 6;
    /** Where the spawns are tried, far from the other realm tests' spots; the player stands 40 blocks above. */
    private static final ChunkPos MIDDLE = new ChunkPos(125, -125);
    /** Two players far from each other and from {@link #MIDDLE}, so that no mob counts for both. */
    private static final ChunkPos CROWDED = new ChunkPos(-125, 125);
    private static final ChunkPos EMPTY = new ChunkPos(-125, -125);
    private static final int CHUNK_RADIUS = 1;
    /** How long the realm fills up with monsters: a minute. */
    private static final int FILL_TICKS = 1200;
    /** Spawn attempts, about 1,800 mobs in half a second: the shares are off by bad luck by a few percent only. */
    private static final int TRIES = 8000;
    /** The realm's largest pack (RLM-1055): what one attempt brings at most. */
    private static final int PACK = 2;
    /** How far a mob's share may be from the table's, in percentage points. */
    private static final double TOLERANCE = 4;
    /**
     * The spawn table (RLM-937): each mob's share of the spawns in percent, and its group. The biome's weights are
     * tuned until the shares fit; they are not the shares, as a wide mob finds room less often.
     */
    private static final Map<String, Row> TABLE = Map.of(
            "hewn_sentinel", new Row(30, 1, 1),
            "hewn_hound", new Row(22, 2, 2),
            "hewn_chanter", new Row(18, 1, 1),
            "rubble_slime", new Row(18, 1, 1),
            "boulder_lurker", new Row(12, 1, 1));

    private record Row(int share, int min, int max) {
    }

    private RealmSpawnGameTests() {
    }

    /**
     * Undervault's spawn table is exactly the five of {@link #TABLE} with their groups, and no monster of vanilla's
     * (Matěj, 2026-12-31); no other biome names a mob of ours.
     */
    @QaGameTest
    public static void undervaultSpawnsOnlyOurMobsAndNoOtherBiomeDoes(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Set<EntityType<?>> ours = Stream.concat(GeneratedMobs.ALL.stream(), GeneratedMobs.SLIMES.stream())
                .map(mob -> mob.get()).collect(Collectors.toSet());
        for (Holder.Reference<Biome> biome : level.registryAccess().lookupOrThrow(Registries.BIOME).listElements()
                .toList()) {
            String id = biome.key().identifier().toString();
            List<Weighted<MobSpawnSettings.SpawnerData>> monsters =
                    biome.value().getMobSettings().getMobs(MobCategory.MONSTER).unwrap();
            if (!id.equals("realmforge:undervault")) {
                helper.assertTrue(monsters.stream().noneMatch(entry -> ours.contains(entry.value().type())),
                        id + " spawns none of our mobs");
                continue;
            }
            helper.assertValueEqual(monsters.stream().map(entry -> name(entry.value().type())).sorted().toList(),
                    TABLE.keySet().stream().sorted().toList(), "the monsters of Undervault's spawn table");
            for (Weighted<MobSpawnSettings.SpawnerData> entry : monsters) {
                MobSpawnSettings.SpawnerData group = entry.value();
                Row row = TABLE.get(name(group.type()));
                helper.assertTrue(group.minCount() == row.min() && group.maxCount() == row.max(),
                        group.type() + " comes in groups of " + row.min() + " to " + row.max() + ": " + group);
            }
        }
        helper.succeed();
    }

    /**
     * Vanilla's own natural spawning in the realm, in one test, as both parts need the realm's monster count for
     * themselves. First tried all over the floor of a few chunks: it spawns the five of {@link #TABLE}, each within
     * {@link #TOLERANCE} of its share, on solid ground and at the realm's floor for a player below it, the Lurker
     * asleep, and no attempt brings more than the realm's largest pack, 2, whatever their types (RLM-1055).
     *
     * <p>Then the realm's monster cap (Matěj, 2027-01-02, RLM-1055: 47): run every tick in the chunks around the player
     * for a minute, it never takes the realm above the cap, and reaches it. Below the cap a monster may spawn by
     * itself; at it, it may not, while a spawner still works. Each tick's own counts and chunks decide, as another
     * test's player may be in the realm too. Logs the shares, the packs and the count.
     */
    @QaGameTest(timeoutTicks = FILL_TICKS + 400)
    public static void ourMobsSpawnByTheirSharesUpToTheRealmsCap(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        int cap = DimensionRules.of(realm.registryAccess(), realm.dimension()).flatMap(DimensionRules::monsterCap)
                .orElseThrow();
        helper.assertValueEqual(cap, 47, "Undervault's monster cap");
        ServerPlayer player = playerAboveTheFloor(helper, realm, "qa-realm-spawns", MIDDLE);
        // Generated here and now: the test server's ticks run faster than chunks generate next to them.
        ChunkPos.rangeClosed(MIDDLE, CHUNK_RADIUS + 1).forEach(pos -> realm.getChunk(pos.x(), pos.z()));
        int[] ticksAtTheCap = {0};
        helper.startSequence()
                .thenWaitUntil(() -> {
                    NaturalSpawner.SpawnState state = realm.getChunkSource().getLastSpawnState();
                    helper.assertTrue(state != null && state.getSpawnableChunkCount() > 0
                                    && monsters(state) < MonsterCap.limit(cap, state.getSpawnableChunkCount()),
                            "the realm has room for monsters around the player");
                    helper.assertTrue(realm.canSpawnEntitiesInChunk(MIDDLE), "the chunks around the player tick");
                })
                .thenExecute(() -> {
                    assertNaturalSpawnAllowed(helper, realm, MIDDLE, true);
                    assertShares(helper, realm);
                })
                .thenExecuteFor(FILL_TICKS, () -> {
                    NaturalSpawner.SpawnState state = realm.getChunkSource().getLastSpawnState();
                    int limit = MonsterCap.limit(cap, state.getSpawnableChunkCount());
                    int before = monsters(state);
                    int aroundBefore = MonsterCap.around(state, player);
                    ChunkPos.rangeClosed(MIDDLE, NaturalSpawner.SPAWN_DISTANCE_CHUNK).forEach(pos -> {
                        LevelChunk chunk = realm.getChunkSource().getChunkNow(pos.x(), pos.z());
                        if (chunk != null && realm.canSpawnEntitiesInChunk(pos)) {
                            NaturalSpawner.spawnForChunk(realm, chunk, state, List.of(MobCategory.MONSTER));
                        }
                    });
                    helper.assertTrue(monsters(state) <= Math.max(before, limit),
                            "no spawn above the cap of " + limit + ": " + before + " became " + monsters(state));
                    int around = MonsterCap.around(state, player);
                    helper.assertTrue(around <= Math.max(aroundBefore, cap),
                            "no spawn above " + cap + " around the player: " + aroundBefore + " became " + around);
                    if (monsters(state) >= limit || around >= cap) {
                        ticksAtTheCap[0]++;
                        assertNaturalSpawnAllowed(helper, realm, MIDDLE, false);
                    }
                })
                .thenExecute(() -> {
                    List<Mob> around = new ArrayList<>(realm.getEntities(EntityTypeTest.forClass(Mob.class),
                            aroundTheMiddle(), mob -> mob.getType().getCategory() == MobCategory.MONSTER));
                    LOGGER.info("Undervault's monsters around a player after {} ticks of natural spawning: {}, cap {}, "
                            + "at the cap in {} ticks", FILL_TICKS, around.size(), cap, ticksAtTheCap[0]);
                    around.forEach(Mob::discard);
                    helper.getLevel().getServer().getPlayerList().remove(player);
                    helper.assertTrue(ticksAtTheCap[0] > 0, "the realm fills up to its cap");
                    helper.assertTrue(around.size() <= cap + PACK, "the cap and one pack at most: " + around.size());
                })
                .thenSucceed();
    }

    /**
     * The cap holds for each player, not only for the realm: with two players far apart, no monster spawns by itself
     * near the one who has as many as the cap around them, although the realm has room, and near the other one may.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void oneOfTwoPlayersNeverHasBothPlayersMonsters(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        int cap = DimensionRules.of(realm.registryAccess(), realm.dimension()).flatMap(DimensionRules::monsterCap)
                .orElseThrow();
        ServerPlayer crowded = playerAboveTheFloor(helper, realm, "qa-spawns-crowd", CROWDED);
        ServerPlayer empty = playerAboveTheFloor(helper, realm, "qa-spawns-empty", EMPTY);
        for (ChunkPos middle : List.of(CROWDED, EMPTY)) {
            ChunkPos.rangeClosed(middle, CHUNK_RADIUS).forEach(pos -> realm.getChunk(pos.x(), pos.z()));
        }
        helper.startSequence()
                .thenWaitUntil(() -> {
                    NaturalSpawner.SpawnState state = realm.getChunkSource().getLastSpawnState();
                    helper.assertTrue(state != null
                                    && monsters(state) < MonsterCap.limit(cap, state.getSpawnableChunkCount()),
                            "the realm has room for monsters");
                    helper.assertTrue(near(realm, CROWDED).equals(List.of(crowded))
                            && near(realm, EMPTY).equals(List.of(empty)), "each player counts for their own chunks");
                })
                .thenExecute(() -> {
                    assertNaturalSpawnAllowed(helper, realm, CROWDED, true);
                    NaturalSpawner.SpawnState state = realm.getChunkSource().getLastSpawnState();
                    while (MonsterCap.around(state, crowded) < cap) {
                        state.localMobCapCalculator.addMob(CROWDED, MobCategory.MONSTER);
                    }
                    helper.assertTrue(monsters(state) < MonsterCap.limit(cap, state.getSpawnableChunkCount()),
                            "the realm still has room");
                    assertNaturalSpawnAllowed(helper, realm, CROWDED, false);
                    assertNaturalSpawnAllowed(helper, realm, EMPTY, true);
                    helper.getLevel().getServer().getPlayerList().remove(crowded);
                    helper.getLevel().getServer().getPlayerList().remove(empty);
                })
                .thenSucceed();
    }

    /**
     * The largest pack is Undervault's and its monsters' alone: in Overworld the same mob keeps vanilla's number, and so
     * does a bat in the realm. Only the natural spawner asks for it ({@code SpawnClusterSizeEvent}).
     */
    @QaGameTest
    public static void onlyUndervaultsMonstersComeInPacksOfTwo(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        helper.assertValueEqual(packOf(realm, GeneratedMobs.HEWN_SENTINEL.get()), PACK, "a Sentinel's pack in the realm");
        helper.assertValueEqual(packOf(helper.getLevel(), GeneratedMobs.HEWN_SENTINEL.get()), MonsterCap.VANILLA_PACK,
                "a Sentinel's pack in Overworld");
        helper.assertValueEqual(packOf(realm, EntityType.BAT), MonsterCap.VANILLA_PACK, "a bat's pack in the realm");
        helper.assertValueEqual(packOf(realm, EntityType.GHAST), 1, "a Ghast still comes alone");
        helper.succeed();
    }

    private static int packOf(ServerLevel level, EntityType<? extends Mob> type) {
        return EventHooks.getMaxSpawnClusterSize(type.create(level, EntitySpawnReason.NATURAL));
    }

    private static List<ServerPlayer> near(ServerLevel realm, ChunkPos chunk) {
        return realm.getChunkSource().chunkMap.getPlayersCloseForSpawning(chunk);
    }

    private static void assertShares(GameTestHelper helper, ServerLevel realm) {
        List<ChunkAccess> chunks = new ArrayList<>();
        ChunkPos.rangeClosed(MIDDLE, CHUNK_RADIUS).forEach(pos -> chunks.add(realm.getChunk(pos.x(), pos.z())));
        Map<String, Integer> spawned = new TreeMap<>();
        TreeMap<Integer, Integer> packs = new TreeMap<>();
        List<String> wrong = new ArrayList<>();
        for (int i = 0; i < TRIES; i++) {
            ChunkAccess chunk = chunks.get(i % chunks.size());
            BlockPos start = floor(realm, chunk);
            if (start == null) {
                continue;
            }
            int[] pack = {0};
            NaturalSpawner.spawnCategoryForPosition(MobCategory.MONSTER, realm, chunk, start,
                    (type, pos, in) -> true, (mob, in) -> {
                        count(realm, mob, spawned, wrong);
                        pack[0]++;
                        mob.discard();
                    });
            packs.merge(pack[0], 1, Integer::sum);
        }
        int all = spawned.values().stream().mapToInt(Integer::intValue).sum();
        Map<String, Double> shares = new TreeMap<>();
        spawned.forEach((name, count) -> shares.put(name, Math.round(1000.0 * count / all) / 10.0));
        LOGGER.info("Undervault's natural spawns over {} tries: {}, in percent {}, tries by pack size {}", TRIES,
                spawned, shares, packs);
        helper.assertTrue(wrong.isEmpty(), "every spawn on the ground at the realm's floor, a lurker asleep: " + wrong);
        helper.assertValueEqual(packs.lastKey(), PACK, "the most monsters of one try");
        helper.assertValueEqual(spawned.keySet(), new TreeSet<>(TABLE.keySet()), "what spawned");
        TABLE.forEach((name, row) -> helper.assertTrue(Math.abs(shares.get(name) - row.share()) <= TOLERANCE,
                name + " is " + row.share() + " % of the spawns, give or take " + TOLERANCE + ": " + shares));
    }

    /** Everything within the distance at which monsters despawn at once. */
    private static AABB aroundTheMiddle() {
        return AABB.ofSize(above(MIDDLE), 2 * NaturalSpawner.SPAWN_DISTANCE_BLOCK, 256,
                2 * NaturalSpawner.SPAWN_DISTANCE_BLOCK);
    }

    private static int monsters(NaturalSpawner.SpawnState state) {
        return state.getMobCategoryCounts().getInt(MobCategory.MONSTER);
    }

    private static void assertNaturalSpawnAllowed(GameTestHelper helper, ServerLevel realm, ChunkPos middle,
            boolean allowed) {
        List<ChunkPos> chunks = ChunkPos.rangeClosed(middle, CHUNK_RADIUS).toList();
        BlockPos spot = null;
        for (int i = 0; spot == null && i < 1000; i++) {
            ChunkPos chunk = chunks.get(i % chunks.size());
            spot = floor(realm, realm.getChunk(chunk.x(), chunk.z()));
        }
        helper.assertTrue(spot != null, "a floor around chunk " + middle);
        EntityType<?> sentinel = GeneratedMobs.HEWN_SENTINEL.get();
        helper.assertValueEqual(SpawnPlacements.checkSpawnRules(sentinel, realm, EntitySpawnReason.NATURAL, spot,
                realm.getRandom()), allowed, "a Sentinel may spawn by itself near " + middle);
        helper.assertTrue(SpawnPlacements.checkSpawnRules(sentinel, realm, EntitySpawnReason.SPAWNER, spot,
                realm.getRandom()), "a spawner works at the cap too");
    }

    /** A new player with the realm's unlock, of level 1, far enough above the floor of the chunk for spawns. */
    private static ServerPlayer playerAboveTheFloor(GameTestHelper helper, ServerLevel realm, String name,
            ChunkPos chunk) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name);
        RealmGameTests.unlock(helper, player, RealmGameTests.stone());
        helper.assertTrue(RealmGameTests.teleport(player, realm, above(chunk)),
                "the unlocked player enters Undervault");
        RealmGameTests.setLevel(player, 1);
        return player;
    }

    private static Vec3 above(ChunkPos chunk) {
        return new Vec3(chunk.getMiddleBlockX(), 76, chunk.getMiddleBlockZ());
    }

    private static String name(EntityType<?> type) {
        return EntityType.getKey(type).getPath();
    }

    /**
     * A custom mob spawns by itself in the dark only, on the ground, as vanilla's monsters, while a spawner of it
     * works in the light too, as in a torchlit dungeon room (architecture 14.2).
     */
    @QaGameTest
    public static void lightHoldsBackNaturalSpawnsButNoSpawner(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos lit = helper.absolutePos(new BlockPos(2, 1, 2));
        helper.setBlock(new BlockPos(2, 2, 2), Blocks.GLOWSTONE);
        helper.startSequence().thenWaitUntil(() -> helper.assertTrue(
                level.getBrightness(LightLayer.BLOCK, lit) > 0, "the glowstone lights the spot")).thenExecute(() -> {
                    for (EntityType<?> type : List.of(GeneratedMobs.HEWN_SENTINEL.get(),
                            GeneratedMobs.HEWN_CHANTER.get(), GeneratedMobs.HEWN_HOUND.get(),
                            GeneratedMobs.RUBBLE_SLIME.get(), GeneratedMobs.BOULDER_LURKER.get())) {
                        helper.assertTrue(SpawnPlacements.getPlacementType(type) == SpawnPlacementTypes.ON_GROUND,
                                type + " spawns on the ground");
                        helper.assertFalse(SpawnPlacements.checkSpawnRules(type, level, EntitySpawnReason.NATURAL, lit,
                                level.getRandom()), type + " does not spawn by itself in the light");
                        helper.assertTrue(SpawnPlacements.checkSpawnRules(type, level, EntitySpawnReason.SPAWNER, lit,
                                level.getRandom()), "a spawner of " + type + " works in the light");
                    }
                }).thenSucceed();
    }

    private static void count(ServerLevel realm, Mob mob, Map<String, Integer> spawned, List<String> wrong) {
        String name = name(mob.getType());
        spawned.merge(name, 1, Integer::sum);
        BlockPos below = mob.blockPosition().below();
        if (!realm.getBlockState(below).isFaceSturdy(realm, below, Direction.UP)
                || !MobLevels.level(mob).equals(OptionalInt.of(FLOOR))
                || mob instanceof CustomMob custom && custom.spec().lurk().isPresent() && !custom.isAsleep()) {
            wrong.add(name + " at " + mob.blockPosition() + ", level " + MobLevels.level(mob));
        }
    }

    /** The first air above the walkable cave floor (about y 52) in a random column of the chunk, or null in a wall. */
    private static BlockPos floor(ServerLevel realm, ChunkAccess chunk) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos(
                chunk.getPos().getMinBlockX() + realm.getRandom().nextInt(16), RealmGameTests.OPEN_Y,
                chunk.getPos().getMinBlockZ() + realm.getRandom().nextInt(16));
        int floor = RealmGameTests.floorBelow(y -> !RealmGameTests.isOpen(chunk.getBlockState(pos.setY(y))));
        return floor < 0 ? null : pos.setY(floor + 1).immutable();
    }
}
