package io.github.matejkadlec.realmforge.qa.gametest;

import com.google.gson.JsonObject;
import com.mojang.authlib.GameProfile;
import com.mojang.serialization.JsonOps;
import io.github.matejkadlec.realmforge.progression.ProgressionStats;
import io.github.matejkadlec.realmforge.progression.RaidWaves;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.TaskSample;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.illager.Pillager;
import net.minecraft.world.entity.raid.Raid;

/** RLM-717: a raid's defeated waves complete raid wave tasks, and the Bad Omens a player receives are counted. */
public final class RaidWaveGameTests {
    private RaidWaveGameTests() {
    }

    /**
     * The sample task wants wave 2: wave 1 is not enough, and wave 2 counts for a player near the raid and for a hero
     * far away, not for another player far away. The raid is one in its second wave as the game would load it, apart
     * from the level's own raids, whose tick would stop it for want of a village.
     */
    @QaGameTest
    public static void defeatedWavesCompleteRaidTasks(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        TaskSample sample = QuestGameTests.sample(helper, "raid_wave", true);
        int wave = Integer.parseInt(sample.target());
        AdvancementHolder task = QuestGameTests.advancement(helper, sample);
        ServerPlayer near = QaPlayers.loginOnPlatform(helper, "qa-raid-near");
        ServerPlayer hero = QaPlayers.loginOnPlatform(helper, new GameProfile(UUID.randomUUID(), "qa-raid-hero"));
        ServerPlayer stranger = QaPlayers.loginOnPlatform(helper, "qa-raid-stranger");
        BlockPos center = near.blockPosition();
        hero.snapTo(center.getX(), center.getY(), center.getZ() + 200);
        stranger.snapTo(center.getX(), center.getY(), center.getZ() + 200);

        defeat(helper, raid(level, center, wave - 1, hero), wave - 1);
        helper.assertFalse(QuestGameTests.isDone(near, task), "an earlier wave is not enough");
        defeat(helper, raid(level, center, wave, hero), wave);
        helper.assertTrue(QuestGameTests.isDone(near, task), "a player near the raid");
        helper.assertTrue(QuestGameTests.isDone(hero, task), "a hero of the raid, far away");
        helper.assertFalse(QuestGameTests.isDone(stranger, task), "a stranger, far away");

        List.of(near, hero, stranger).forEach(CastGameTests::logout);
        helper.succeed();
    }

    /** Looks at the raid with one raider, and again without them. */
    private static void defeat(GameTestHelper helper, Raid raid, int wave) {
        ServerLevel level = helper.getLevel();
        Pillager raider = helper.spawnWithNoFreeWill(EntityType.PILLAGER, new BlockPos(1, 1, 1));
        raider.setWave(wave);
        raid.addWaveMob(level, wave, raider, false);
        helper.assertValueEqual(raid.getTotalRaidersAlive(), 1, "raiders alive");
        RaidWaves.observe(level, raid);
        raid.removeFromRaid(level, raider, true);
        raider.discard();
        helper.assertValueEqual(raid.getTotalRaidersAlive(), 0, "raiders left");
        RaidWaves.observe(level, raid);
    }

    private static Raid raid(ServerLevel level, BlockPos center, int wave, ServerPlayer hero) {
        JsonObject data = Raid.MAP_CODEC.codec().encodeStart(JsonOps.INSTANCE, new Raid(center, Difficulty.NORMAL))
                .getOrThrow().getAsJsonObject();
        data.addProperty("started", true);
        data.addProperty("groups_spawned", wave);
        data.add("heroes_of_the_village", UUIDUtil.CODEC_SET
                .encodeStart(JsonOps.INSTANCE, Set.of(hero.getUUID())).getOrThrow());
        return Raid.MAP_CODEC.codec().parse(JsonOps.INSTANCE, data).getOrThrow();
    }

    /** Bad Omen counts whenever a player gets it without having it: no refresh, and no return from the End. */
    @QaGameTest
    public static void badOmensReceivedCount(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-bad-omen");
        helper.assertValueEqual(badOmens(player), 0, "none yet");
        player.addEffect(new MobEffectInstance(MobEffects.BAD_OMEN, 600));
        helper.assertValueEqual(badOmens(player), 1, "the first");
        player.addEffect(new MobEffectInstance(MobEffects.BAD_OMEN, 1200, 1));
        helper.assertValueEqual(badOmens(player), 1, "a refresh while it lasts");
        player.removeEffect(MobEffects.BAD_OMEN);
        player.addEffect(new MobEffectInstance(MobEffects.BAD_OMEN, 600));
        helper.assertValueEqual(badOmens(player), 2, "the second");
        player.addEffect(new MobEffectInstance(MobEffects.SPEED, 600));
        helper.assertValueEqual(badOmens(player), 2, "another effect");
        ServerPlayer back = helper.getLevel().getServer().getPlayerList()
                .respawn(player, true, Entity.RemovalReason.CHANGED_DIMENSION);
        helper.assertTrue(back.hasEffect(MobEffects.BAD_OMEN), "the returned player still has it");
        helper.assertValueEqual(badOmens(back), 2, "after the return from the End");
        CastGameTests.logout(back);
        helper.succeed();
    }

    private static int badOmens(ServerPlayer player) {
        return player.getStats().getValue(Stats.CUSTOM.get(ProgressionStats.BAD_OMENS_RECEIVED));
    }
}
