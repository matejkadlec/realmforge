package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.OptionalInt;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Collectors;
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
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;

/**
 * RLM-618's Done when: the Hewn Sentinel and the Hewn Chanter spawn naturally in Undervault, the Chanter the rarer of
 * the two, on the ground and never below the realm's floor (RLM-303), and nowhere else, Overworld above all.
 */
public final class RealmSpawnGameTests {
    private static final Logger LOGGER = LogUtils.getLogger();
    /** Undervault's floor for mobs' levels (RLM-303), its entry level. */
    private static final int FLOOR = 6;
    /** Where the spawns are tried, far from the other realm tests' spots; the player stands 40 blocks above. */
    private static final ChunkPos MIDDLE = new ChunkPos(125, -125);
    private static final int CHUNK_RADIUS = 1;
    /** Spawn attempts, about 1,800 mobs in half a second: the shares are off by bad luck by a few percent only. */
    private static final int TRIES = 8000;

    private RealmSpawnGameTests() {
    }

    /**
     * Undervault's spawn table names both, the Chanter with less weight, and no monster of vanilla's (Matěj,
     * 2026-12-31); no other biome names a mob of ours.
     */
    @QaGameTest
    public static void undervaultSpawnsOnlyTheHewnAndNoOtherBiomeDoes(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Set<EntityType<?>> ours = GeneratedMobs.ALL.stream().map(mob -> mob.get()).collect(Collectors.toSet());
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
            Map<EntityType<?>, Integer> weights = monsters.stream()
                    .collect(Collectors.toMap(entry -> entry.value().type(), entry -> entry.weight()));
            Integer sentinel = weights.get(GeneratedMobs.HEWN_SENTINEL.get());
            Integer chanter = weights.get(GeneratedMobs.HEWN_CHANTER.get());
            helper.assertTrue(weights.size() == 2 && sentinel != null && chanter != null,
                    "Undervault spawns the two Hewn and no other monster, vanilla's or its boss: " + weights);
            helper.assertTrue(chanter < sentinel, "the Chanter is rarer than the Sentinel: " + weights);
        }
        helper.succeed();
    }

    /**
     * Vanilla's own natural spawning, tried all over the floor of a few chunks of the realm, spawns both Hewn, the
     * Sentinel more often, each on solid ground and at the realm's floor for a player below it. Logs what spawned.
     */
    @QaGameTest(timeoutTicks = 400)
    public static void theHewnSpawnNaturallyInUndervault(GameTestHelper helper) {
        ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
        List<ChunkAccess> chunks = new ArrayList<>();
        ChunkPos.rangeClosed(MIDDLE, CHUNK_RADIUS).forEach(pos -> chunks.add(realm.getChunk(pos.x(), pos.z())));
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-realm-spawns");
        Map<String, Integer> spawned = new TreeMap<>();
        List<String> wrong = new ArrayList<>();
        try {
            RealmGameTests.award(helper, player, "realmforge:realm/stone");
            RealmGameTests.setLevel(player, FLOOR);
            Vec3 above = new Vec3(MIDDLE.getMiddleBlockX(), 76, MIDDLE.getMiddleBlockZ());
            helper.assertTrue(player.teleportTo(realm, above.x, above.y, above.z, Set.of(), 0.0F, 0.0F, true),
                    "the unlocked player enters Undervault");
            RealmGameTests.setLevel(player, 1);
            for (int i = 0; i < TRIES; i++) {
                ChunkAccess chunk = chunks.get(i % chunks.size());
                BlockPos start = floor(realm, chunk);
                if (start == null) {
                    continue;
                }
                NaturalSpawner.spawnCategoryForPosition(MobCategory.MONSTER, realm, chunk, start,
                        (type, pos, in) -> true, (mob, in) -> {
                            count(realm, mob, spawned, wrong);
                            mob.discard();
                        });
            }
        } finally {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        LOGGER.info("Undervault's natural spawns over {} tries: {}", TRIES, spawned);
        helper.assertTrue(wrong.isEmpty(), "every spawn on the ground at the realm's floor: " + wrong);
        int sentinels = spawned.getOrDefault("hewn_sentinel", 0);
        int chanters = spawned.getOrDefault("hewn_chanter", 0);
        helper.assertTrue(chanters > 0 && sentinels > chanters && spawned.size() == 2,
                "both Hewn spawn, the Sentinel more often, and nothing else: " + spawned);
        helper.succeed();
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
                            GeneratedMobs.HEWN_CHANTER.get())) {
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
        String name = EntityType.getKey(mob.getType()).getPath();
        spawned.merge(name, 1, Integer::sum);
        BlockPos below = mob.blockPosition().below();
        if (!realm.getBlockState(below).isFaceSturdy(realm, below, Direction.UP)
                || !MobLevels.level(mob).equals(OptionalInt.of(FLOOR))) {
            wrong.add(name + " at " + mob.blockPosition() + ", level " + MobLevels.level(mob));
        }
    }

    /** The first air above the walkable cave floor (y 22 to 42) in a random column of the chunk, or null in a pillar. */
    private static BlockPos floor(ServerLevel realm, ChunkAccess chunk) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos(
                chunk.getPos().getMinBlockX() + realm.getRandom().nextInt(16), 20,
                chunk.getPos().getMinBlockZ() + realm.getRandom().nextInt(16));
        while (pos.getY() < 44) {
            if (chunk.getBlockState(pos).isAir()) {
                return pos.immutable();
            }
            pos.move(0, 1, 0);
        }
        return null;
    }
}
