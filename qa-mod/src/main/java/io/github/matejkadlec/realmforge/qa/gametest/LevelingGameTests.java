package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.authlib.GameProfile;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.character.CharacterAttachments;
import io.github.matejkadlec.realmforge.character.CharacterBonuses;
import io.github.matejkadlec.realmforge.character.CharacterCreation;
import io.github.matejkadlec.realmforge.character.CharacterCreation.Result;
import io.github.matejkadlec.realmforge.character.CharacterData;
import io.github.matejkadlec.realmforge.character.CharacterRegistries;
import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.character.KillXp;
import io.github.matejkadlec.realmforge.character.KillXpMultiplier;
import io.github.matejkadlec.realmforge.character.Leveling;
import io.github.matejkadlec.realmforge.character.QuestXp;
import io.github.matejkadlec.realmforge.character.XpTable;
import io.github.matejkadlec.realmforge.core.CoreRegistries;
import io.github.matejkadlec.realmforge.core.Curve;
import io.github.matejkadlec.realmforge.generated.GeneratedCurves;
import io.github.matejkadlec.realmforge.generated.GeneratedStats;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.progression.Chapter;
import io.github.matejkadlec.realmforge.progression.Chapters;
import io.github.matejkadlec.realmforge.progression.ProgressionRegistries;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedChapterExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedChapterExpectations.ChapterExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedClassExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedKillXpMultiplierExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedLevelingExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedLevelingExpectations.KillSample;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedLevelingExpectations.LevelSample;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedLevelingExpectations.LevelXp;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedLevelingExpectations.QuestSample;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedRaceExpectations;
import io.github.matejkadlec.realmforge.stats.EntityLevel;
import io.github.matejkadlec.realmforge.stats.StatBonus;
import io.github.matejkadlec.realmforge.stats.StatsAttachments;
import java.util.UUID;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Registry;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.animal.pig.Pig;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.entity.monster.Witch;
import net.minecraft.world.entity.monster.zombie.Zombie;
import net.minecraft.world.phys.Vec3;

/**
 * C2 (RLM-23): leveling in the game (architecture 10.2). The XP table, kill XP and level caps match the pipeline's
 * expectations; XP stops at the level cap, and granting the chapter advancement raises the cap; hostile kills
 * give XP by the victim's level and its kill XP multiplier; players without a character gain none;
 * {@code realmforge:level_reached} completes advancements; {@code /realmforge xp} and {@code /qa level} work; a login
 * leaves the stat recompute to the first tick (RLM-202); a quest pays less XP to a player far above its level
 * (RLM-189). Players log in through {@link QaPlayers#login}.
 */
public final class LevelingGameTests {
    /** {@code data/realmforge_qa/advancement/test/level_5.json}: done once the character reaches level 5. */
    private static final Identifier LEVEL_5 = RealmforgeQa.id("test/level_5");

    private LevelingGameTests() {
    }

    @QaGameTest
    public static void xpTableMatchesThePipeline(GameTestHelper helper) {
        Curve curve = curve(helper, GeneratedCurves.XP_TO_NEXT_LEVEL);
        helper.assertFalse(GeneratedLevelingExpectations.LEVELS.isEmpty(), "no level expectations were generated");
        for (LevelXp expected : GeneratedLevelingExpectations.LEVELS) {
            helper.assertValueEqual(XpTable.toNext(curve, expected.level()), expected.toNext(),
                    "XP from level " + expected.level());
            helper.assertValueEqual(XpTable.toReach(curve, expected.level()), expected.toReach(),
                    "XP for level " + expected.level());
        }
        for (LevelSample sample : GeneratedLevelingExpectations.LEVEL_SAMPLES) {
            helper.assertValueEqual(XpTable.levelFor(curve, sample.totalXp(), sample.cap()), sample.level(),
                    "the level of " + sample.totalXp() + " XP under cap " + sample.cap());
            helper.assertValueEqual(XpTable.capped(curve, sample.totalXp(), sample.cap()), sample.cappedXp(),
                    "the XP held of " + sample.totalXp() + " under cap " + sample.cap());
        }
        helper.succeed();
    }

    @QaGameTest
    public static void killXpMatchesThePipeline(GameTestHelper helper) {
        Curve base = curve(helper, GeneratedCurves.KILL_XP);
        Curve below = curve(helper, GeneratedCurves.KILL_XP_BELOW_PLAYER);
        Curve above = curve(helper, GeneratedCurves.KILL_XP_ABOVE_PLAYER);
        helper.assertFalse(GeneratedLevelingExpectations.KILLS.isEmpty(), "no kill expectations were generated");
        for (KillSample sample : GeneratedLevelingExpectations.KILLS) {
            helper.assertValueEqual(KillXp.of(base, below, above, sample.victimLevel(), sample.playerLevel(),
                    sample.rank(), sample.multiplier()), sample.xp(), "a level " + sample.playerLevel()
                    + " player killing a level " + sample.victimLevel() + " mob of rank " + sample.rank() + " at "
                    + sample.multiplier());
        }
        helper.succeed();
    }

    /** RLM-189: the XP a quest pays a player, by how far above the quest they are, as the pipeline computes it. */
    @QaGameTest
    public static void questXpMatchesThePipeline(GameTestHelper helper) {
        Curve below = curve(helper, GeneratedCurves.QUEST_XP_BELOW_PLAYER);
        helper.assertFalse(GeneratedLevelingExpectations.QUESTS.isEmpty(), "no quest expectations were generated");
        for (QuestSample sample : GeneratedLevelingExpectations.QUESTS) {
            helper.assertValueEqual(QuestXp.of(below, sample.amount(), sample.questLevel(), sample.playerLevel(),
                    sample.multiplier()), sample.xp(), "a level " + sample.playerLevel() + " player's XP of "
                    + sample.amount() + " from a level " + sample.questLevel() + " quest at " + sample.multiplier());
        }
        helper.succeed();
    }

    /**
     * RLM-189's "Done when": a higher-level player who completes a low-level quest gets less of its XP. The quest
     * book pays through {@code /realmforge xp quest <players> <xp> <level>}: a level 1 quest pays a level 1 player in
     * full and a level 9 player a tenth, while a quest 3 levels below them still pays in full.
     */
    @QaGameTest
    public static void aQuestFarBelowThePlayerPaysLess(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerPlayer player = loginWithCharacter(helper, "qa-lvl-quest");
        QuestSample full = questSample(1, 1);
        QuestSample reduced = questSample(1, 9);
        QuestSample near = questSample(6, 9);
        helper.assertTrue(reduced.xp() < full.xp() && reduced.xp() > 0,
                "a quest 8 levels below pays less, but never nothing: " + reduced.xp() + " of " + full.xp());
        helper.assertValueEqual(near.xp(), near.amount(), "a quest 3 levels below pays in full");

        run(server, player, "realmforge xp quest @s " + full.amount() + " 1");
        helper.assertValueEqual(Characters.data(player).totalXp(), full.xp(), "a level 1 quest at level 1");

        run(server, player, "qa level 9");
        helper.assertValueEqual(Characters.level(player), 9, "/qa level 9");
        long before = Characters.data(player).totalXp();
        run(server, player, "realmforge xp quest @s " + reduced.amount() + " 1");
        helper.assertValueEqual(Characters.data(player).totalXp() - before, reduced.xp(),
                "the same quest at level 9");

        run(server, player, "qa level 9");
        before = Characters.data(player).totalXp();
        run(server, player, "realmforge xp quest @s " + near.amount() + " 6");
        helper.assertValueEqual(Characters.data(player).totalXp() - before, near.xp(), "a level 6 quest at level 9");

        // The XP multiplier still applies, after the reduction.
        run(server, player, "qa level 9");
        AttributeInstance multiplier = player.getAttribute(GeneratedStats.XP_MULTIPLIER);
        helper.assertTrue(multiplier != null, "players have the XP multiplier");
        multiplier.setBaseValue(1.5);
        before = Characters.data(player).totalXp();
        helper.assertValueEqual(Characters.rewardQuestXp(player, reduced.amount(), 1),
                questSample(1, 9, 1.5).xp(), "the same quest at level 9 and 150 %");
        helper.assertValueEqual(Characters.data(player).totalXp() - before, questSample(1, 9, 1.5).xp(),
                "the player's XP");
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    /**
     * The ticket's "Done when" (Matěj, 2026-10-15): XP stops at the cap, and granting the chapter advancement raises
     * the cap, from which XP counts toward the next level again.
     */
    @QaGameTest
    public static void xpStopsAtTheCapAndTheChapterRaisesIt(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerLevel level = helper.getLevel();
        ServerPlayer player = loginWithCharacter(helper, "qa-lvl-cap");
        ChapterExpectation chapter = GeneratedChapterExpectations.CHAPTERS.getFirst();
        Curve curve = curve(helper, GeneratedCurves.XP_TO_NEXT_LEVEL);
        helper.assertValueEqual(Characters.data(player).levelCap().orElse(0), chapter.levelCap(),
                "a new character's cap, cached at creation");

        long capXp = XpTable.toReach(curve, chapter.levelCap());
        long beyond = XpTable.toReach(curve, chapter.completedLevelCap() + 5);
        helper.assertValueEqual(Characters.rewardXp(player, beyond), capXp, "a reward counts only up to the cap");
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "the player holds the XP of the cap's level");
        helper.assertValueEqual(Characters.level(player), chapter.levelCap(), "the cap holds the level");
        assertClassBonusesAtLevel(helper, player);
        helper.assertValueEqual(Characters.rewardXp(player, 500), 0L, "a reward at the cap gives nothing");
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new BlockPos(1, 1, 1));
        MobLevels.setLevel(zombie, chapter.levelCap());
        kill(level, zombie, player);
        helper.assertTrue(zombie.isDeadOrDying(), "the zombie died");
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "nor does a kill of the player's level");

        // A save from before XP stopped at the cap: the next update (a login does one) cuts what it banked.
        player.setData(CharacterAttachments.CHARACTER, Characters.data(player).withTotalXp(beyond));
        Leveling.update(player, false);
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "banked XP is cut to the cap");
        helper.assertValueEqual(Characters.level(player), chapter.levelCap(), "and the level stays");

        AdvancementHolder advancement = server.getAdvancements().get(Identifier.parse(chapter.advancement()));
        helper.assertTrue(player.getAdvancements().award(advancement, "completed"), "the chapter advancement granted");
        helper.assertTrue(Chapters.isCompleted(player, chapterKey(chapter)), "the chapter is completed");
        helper.assertValueEqual(Characters.data(player).levelCap().orElse(0), chapter.completedLevelCap(),
                "the cap the chapter raises it to");
        helper.assertValueEqual(Characters.level(player), chapter.levelCap(), "a raised cap brings no level by itself");
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "nor any XP");
        long toNext = XpTable.toNext(curve, chapter.levelCap());
        helper.assertValueEqual(Characters.rewardXp(player, toNext), toNext, "XP counts again toward the next level");
        helper.assertValueEqual(Characters.level(player), chapter.levelCap() + 1, "and reaches it");
        assertClassBonusesAtLevel(helper, player);

        helper.assertTrue(player.getAdvancements().revoke(advancement, "completed"), "the chapter advancement revoked");
        helper.assertValueEqual(Characters.level(player), chapter.levelCap(), "revoking it lowers the cap again");
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "and cuts the XP to it");
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    /**
     * RLM-773's "Done when": chapter 2 raises the cap from 18 to 20 until chapter 3 exists. A character that is already
     * above it, from a world where the cap was 30, keeps its level and its XP and gains none, also across a login; only
     * a revoked chapter or set XP takes the level away.
     */
    @QaGameTest
    public static void chapterTwoRaisesTheCapTo20AndALevelAboveItStays(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        GameProfile profile = new GameProfile(UUID.randomUUID(), "qa-lvl-above");
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, profile);
        createCharacter(helper, player);
        Curve curve = curve(helper, GeneratedCurves.XP_TO_NEXT_LEVEL);
        award(helper, player, "chapter_1");
        helper.assertValueEqual(Characters.data(player).levelCap().orElse(0), 18, "the cap after chapter 1");
        AdvancementHolder second = award(helper, player, "chapter_2");
        helper.assertValueEqual(Characters.data(player).levelCap().orElse(0), 20, "the cap after chapter 2");
        Characters.rewardXp(player, XpTable.toReach(curve, 30));
        helper.assertValueEqual(Characters.level(player), 20, "XP stops at the new cap");

        long held = XpTable.toReach(curve, 25) + 1000;
        player.setData(CharacterAttachments.CHARACTER, Characters.data(player).withTotalXp(held));
        player.setData(StatsAttachments.LEVEL, new EntityLevel(25));
        server.getPlayerList().remove(player);
        ServerPlayer again = QaPlayers.login(server, profile);
        helper.assertValueEqual(Characters.level(again), 25, "a level above the cap survives the login");
        helper.assertValueEqual(Characters.data(again).totalXp(), held, "with its XP");
        helper.assertValueEqual(Characters.rewardXp(again, 1_000_000), 0L, "but it gains none");
        helper.assertValueEqual(Characters.data(again).totalXp(), held, "the XP after the reward");
        helper.assertValueEqual(Characters.level(again), 25, "the level after the reward");

        helper.assertTrue(again.getAdvancements().revoke(second, "completed"), "chapter 2 revoked");
        helper.assertValueEqual(Characters.level(again), 18, "a revoked chapter brings the level down to its cap");
        helper.assertValueEqual(Characters.data(again).totalXp(), XpTable.toReach(curve, 18), "and the XP");
        server.getPlayerList().remove(again);
        helper.succeed();
    }

    /** Completes the chapter {@code id} for the player, as its last quest does. */
    private static AdvancementHolder award(GameTestHelper helper, ServerPlayer player, String id) {
        AdvancementHolder advancement = helper.getLevel().getServer().getAdvancements()
                .get(Realmforge.id("chapter/" + id));
        helper.assertTrue(player.getAdvancements().award(advancement, "completed"), "completing " + id);
        return advancement;
    }

    @QaGameTest
    public static void killingAHostileMobGivesXpByItsLevel(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerLevel level = helper.getLevel();
        ServerPlayer player = loginWithCharacter(helper, "qa-lvl-kill");
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new BlockPos(1, 1, 1));
        MobLevels.setLevel(zombie, 3);
        long expected = KillXp.of(curve(helper, GeneratedCurves.KILL_XP),
                curve(helper, GeneratedCurves.KILL_XP_BELOW_PLAYER), curve(helper, GeneratedCurves.KILL_XP_ABOVE_PLAYER),
                3, Characters.level(player), 1.0, 1.0);
        helper.assertTrue(expected > 0, "a level 3 zombie gives a level 1 player XP");
        helper.assertValueEqual(Leveling.killXpMultiplier(level.registryAccess(), zombie), KillXpMultiplier.DEFAULT,
                "a zombie has no kill XP multiplier of its own");
        kill(level, zombie, player);
        helper.assertTrue(zombie.isDeadOrDying(), "the zombie died");
        helper.assertValueEqual(Characters.data(player).totalXp(), expected, "XP for the level 3 zombie");

        Pig pig = helper.spawn(EntityType.PIG, new BlockPos(3, 1, 3));
        kill(level, pig, player);
        helper.assertValueEqual(Characters.data(player).totalXp(), expected, "a pig is no enemy and gives nothing");

        ServerPlayer newcomer = QaPlayers.loginOnPlatform(helper, "qa-lvl-nochar");
        Zombie another = helper.spawn(EntityType.ZOMBIE, new BlockPos(3, 1, 1));
        kill(level, another, newcomer);
        helper.assertValueEqual(Characters.data(newcomer), CharacterData.NONE, "no XP, and no data, without a character");
        server.getPlayerList().remove(newcomer);
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    /** Kill XP multipliers (ranks) by entity type: a witch gives 1.5 times, a slime by its size. */
    @QaGameTest
    public static void killXpFollowsTheVictimsMultiplier(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerLevel level = helper.getLevel();
        ServerPlayer player = loginWithCharacter(helper, "qa-lvl-rank");
        Witch witch = helper.spawn(EntityType.WITCH, new BlockPos(1, 1, 1));
        MobLevels.setLevel(witch, 1);
        long expected = killXp(helper, 1, Characters.level(player), multiplier("minecraft:witch", -1));
        helper.assertTrue(expected > 0, "a witch gives XP");
        kill(level, witch, player);
        helper.assertValueEqual(Characters.data(player).totalXp(), expected, "XP for a level 1 witch");

        Slime small = helper.spawn(EntityType.SLIME, new BlockPos(3, 1, 1));
        small.setSize(1, true);
        MobLevels.setLevel(small, 1);
        helper.assertValueEqual(Leveling.killXpMultiplier(level.registryAccess(), small),
                multiplier("minecraft:slime", 1), "a size 1 slime's multiplier");
        kill(level, small, player);
        helper.assertValueEqual(Characters.data(player).totalXp(), expected + killXp(helper, 1,
                Characters.level(player), multiplier("minecraft:slime", 1)), "XP for a size 1 slime");

        long before = Characters.data(player).totalXp();
        Slime big = helper.spawn(EntityType.SLIME, new BlockPos(3, 1, 3));
        big.setSize(2, true);
        MobLevels.setLevel(big, 1);
        kill(level, big, player);
        long bigXp = killXp(helper, 1, Characters.level(player), multiplier("minecraft:slime", 2));
        helper.assertTrue(bigXp > 0, "a size 2 slime gives XP");
        helper.assertValueEqual(Characters.data(player).totalXp(), before + bigXp, "XP for a size 2 slime");
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    @QaGameTest
    public static void playersWithoutACharacterGainNoXp(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-lvl-none");
        helper.assertValueEqual(Characters.rewardXp(player, 1000), 0L, "a reward");
        helper.assertFalse(Characters.setTotalXp(player, 1000), "setting the XP");
        run(server, player, "realmforge xp add @s 1000");
        helper.assertValueEqual(Characters.data(player), CharacterData.NONE, "the player still has no character data");
        helper.assertValueEqual(Characters.level(player), 1, "and level 1");
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    @QaGameTest
    public static void theXpMultiplierScalesWhatAPlayerGains(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerPlayer player = loginWithCharacter(helper, "qa-lvl-mult");
        AttributeInstance multiplier = player.getAttribute(GeneratedStats.XP_MULTIPLIER);
        helper.assertTrue(multiplier != null, "players have the XP multiplier");
        helper.assertValueEqual(multiplier.getValue(), 1.0, "100 % by default");
        multiplier.setBaseValue(1.5);
        helper.assertValueEqual(Characters.rewardXp(player, 100), 150L, "100 XP at 150 %");
        helper.assertValueEqual(Characters.data(player).totalXp(), 150L, "the player's XP");
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    @QaGameTest
    public static void levelReachedCompletesAdvancements(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerPlayer player = loginWithCharacter(helper, "qa-lvl-trigger");
        AdvancementHolder level5 = server.getAdvancements().get(LEVEL_5);
        helper.assertTrue(level5 != null, "the QA advancement " + LEVEL_5 + " is loaded");
        Curve curve = curve(helper, GeneratedCurves.XP_TO_NEXT_LEVEL);
        Characters.rewardXp(player, XpTable.toReach(curve, 4));
        helper.assertValueEqual(Characters.level(player), 4, "level 4");
        helper.assertFalse(player.getAdvancements().getOrStartProgress(level5).isDone(), "not done at level 4");
        // Two levels at once: "level 5 or more" still matches level 6.
        Characters.rewardXp(player, XpTable.toReach(curve, 6) - XpTable.toReach(curve, 4));
        helper.assertValueEqual(Characters.level(player), 6, "level 6");
        helper.assertTrue(player.getAdvancements().getOrStartProgress(level5).isDone(), "done at level 6");
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    @QaGameTest
    public static void xpAndLevelCommandsChangeTheCharactersXp(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerPlayer player = loginWithCharacter(helper, "qa-lvl-cmd");
        Curve curve = curve(helper, GeneratedCurves.XP_TO_NEXT_LEVEL);
        ChapterExpectation chapter = GeneratedChapterExpectations.CHAPTERS.getFirst();

        run(server, player, "realmforge xp add @s " + XpTable.toReach(curve, 3));
        helper.assertValueEqual(Characters.level(player), 3, "/realmforge xp add");
        run(server, player, "realmforge xp set @s 0");
        helper.assertValueEqual(Characters.data(player).totalXp(), 0L, "/realmforge xp set");
        helper.assertValueEqual(Characters.level(player), 1, "the level follows the XP down");

        long capXp = XpTable.toReach(curve, chapter.levelCap());
        run(server, player, "realmforge xp set @s " + XpTable.toReach(curve, chapter.completedLevelCap()));
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "/realmforge xp set stops at the cap");
        run(server, player, "realmforge xp add @s 1000");
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "/realmforge xp add gives nothing there");
        run(server, player, "realmforge xp set @s 0");

        int high = chapter.completedLevelCap();
        run(server, player, "qa level " + high);
        helper.assertValueEqual(Characters.level(player), chapter.levelCap(), "/qa level above the cap stops at it");
        helper.assertValueEqual(Characters.data(player).totalXp(), capXp, "with the XP of the cap's level");
        run(server, player, "qa level 5");
        helper.assertValueEqual(Characters.level(player), 5, "/qa level below the cap");
        server.getPlayerList().remove(player);
        helper.succeed();
    }

    /**
     * RLM-202 (architecture 8.2): a login whose saved level no longer matches the XP (a content update changed the XP
     * curve or a chapter's cap) brings the level up to date but leaves the stat recompute to the first tick, when the
     * gear's modifiers are back. Recomputing at the login would rebuild the stat rules' modifiers from Vitality without
     * the gear, lower the max health and clamp the health, which the later recompute does not give back.
     */
    @QaGameTest
    public static void aLoginWhoseLevelChangedLeavesTheRecomputeToTheFirstTick(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        GameProfile profile = new GameProfile(UUID.randomUUID(), "qa-lvl-relog");
        ServerPlayer first = QaPlayers.loginOnPlatform(helper, profile);
        createCharacter(helper, first);
        StatsGameTests.tick(first, 1);
        double vitality = first.getAttributeValue(GeneratedStats.VITALITY);
        first.setItemSlot(EquipmentSlot.MAINHAND, StatsGameTests.stick(GeneratedStats.VITALITY, 20));
        StatsGameTests.tick(first, 1);
        helper.assertValueEqual(first.getAttributeValue(GeneratedStats.VITALITY), vitality + 20, "Vitality from gear");
        float max = first.getMaxHealth();
        first.setHealth(max);
        // A saved level the XP no longer gives: the character has level 1's XP.
        first.setData(StatsAttachments.LEVEL, new EntityLevel(3));
        server.getPlayerList().remove(first);

        ServerPlayer again = QaPlayers.login(server, profile);
        helper.assertValueEqual(Characters.level(again), 1, "the login brought the level down to what the XP gives");
        helper.assertValueEqual(again.getAttributeValue(GeneratedStats.VITALITY), vitality,
                "the gear's Vitality waits for the first tick");
        helper.assertValueEqual(again.getMaxHealth(), max, "the saved max health, computed with the gear, stands");
        StatsGameTests.tick(again, 1);
        helper.assertValueEqual(again.getAttributeValue(GeneratedStats.VITALITY), vitality + 20,
                "the gear's Vitality after the first tick");
        helper.assertValueEqual(again.getMaxHealth(), max, "the first tick's recompute, with the gear, keeps it");
        helper.assertValueEqual(again.getHealth(), max, "and the health was never clamped");
        server.getPlayerList().remove(again);
        helper.succeed();
    }

    /** A player who logs in, at the platform's middle, and creates a character of the first race and its first class. */
    private static ServerPlayer loginWithCharacter(GameTestHelper helper, String name) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name);
        createCharacter(helper, player);
        return player;
    }

    /** Moves the player to the platform's middle and creates a character of the first race and its first class. */
    private static void createCharacter(GameTestHelper helper, ServerPlayer player) {
        player.snapTo(helper.absoluteVec(new Vec3(2.5, 1, 2.5)), 0, 0);
        var race = GeneratedRaceExpectations.RACES.getFirst();
        Result result = CharacterCreation.create(player,
                ResourceKey.create(CharacterRegistries.RACE, Identifier.parse(race.id())),
                ResourceKey.create(CharacterRegistries.CLASS, Identifier.parse(race.classes().getFirst())));
        helper.assertValueEqual(result, Result.CREATED, "character creation");
    }

    /** The class and race modifiers on the player are the ones they give, the same at every level. */
    private static void assertClassBonusesAtLevel(GameTestHelper helper, ServerPlayer player) {
        helper.assertFalse(GeneratedClassExpectations.CLASSES.isEmpty(), "classes exist");
        for (StatBonus bonus : CharacterBonuses.of(Characters.data(player), player.registryAccess())) {
            AttributeInstance instance = player.getAttribute(bonus.attribute());
            helper.assertTrue(instance != null && instance.getModifier(bonus.modifier().id()) != null,
                    "modifier " + bonus.modifier().id() + " at level " + Characters.level(player));
            helper.assertValueEqual(instance.getModifier(bonus.modifier().id()).amount(), bonus.modifier().amount(),
                    bonus.modifier().id() + " at level " + Characters.level(player));
        }
    }

    /** The XP of a kill with the content's curves, at 100 % XP multiplier. */
    private static long killXp(GameTestHelper helper, int victimLevel, int playerLevel, double rank) {
        return KillXp.of(curve(helper, GeneratedCurves.KILL_XP), curve(helper, GeneratedCurves.KILL_XP_BELOW_PLAYER),
                curve(helper, GeneratedCurves.KILL_XP_ABOVE_PLAYER), victimLevel, playerLevel, rank, 1.0);
    }

    /** The pipeline's sample of a quest of a level paying a player of a level, at 100 % XP multiplier. */
    private static QuestSample questSample(int questLevel, int playerLevel) {
        return questSample(questLevel, playerLevel, 1.0);
    }

    private static QuestSample questSample(int questLevel, int playerLevel, double multiplier) {
        return GeneratedLevelingExpectations.QUESTS.stream()
                .filter(sample -> sample.questLevel() == questLevel && sample.playerLevel() == playerLevel
                        && sample.multiplier() == multiplier)
                .findFirst()
                .orElseThrow(() -> new IllegalStateException("no quest sample of level " + questLevel
                        + " for a level " + playerLevel + " player at " + multiplier));
    }

    /** The pipeline's multiplier for a mob of the entity type and size (-1: no size), from the expectations. */
    private static double multiplier(String entity, int size) {
        return GeneratedKillXpMultiplierExpectations.MULTIPLIERS.stream()
                .filter(expected -> expected.entity().equals(entity))
                .findFirst()
                .orElseThrow(() -> new IllegalStateException("no kill XP multiplier for " + entity))
                .samples().stream()
                .filter(sample -> sample.size() == size)
                .findFirst()
                .orElseThrow(() -> new IllegalStateException("no sample at size " + size + " for " + entity))
                .multiplier();
    }

    private static void kill(ServerLevel level, LivingEntity victim, ServerPlayer player) {
        victim.hurtServer(level, level.damageSources().playerAttack(player), 100_000);
    }

    private static Curve curve(GameTestHelper helper, ResourceKey<Curve> key) {
        Registry<Curve> curves = helper.getLevel().registryAccess().lookupOrThrow(CoreRegistries.CURVE);
        Curve curve = curves.getValue(key);
        helper.assertTrue(curve != null, "curve is not loaded: " + key.identifier());
        return curve;
    }

    private static ResourceKey<Chapter> chapterKey(ChapterExpectation chapter) {
        return ResourceKey.create(ProgressionRegistries.CHAPTER, Identifier.parse(chapter.id()));
    }

    private static void run(MinecraftServer server, ServerPlayer player, String command) {
        CommandSourceStack source = player.createCommandSourceStack().withPermission(PermissionSet.ALL_PERMISSIONS);
        server.getCommands().performPrefixedCommand(source, command);
    }
}
