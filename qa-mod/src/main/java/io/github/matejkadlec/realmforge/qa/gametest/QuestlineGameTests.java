package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.spell.CastResult;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSources;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Plays the story's quests in the quest book FTB Quests loaded, from the first one on, through FTB Quests' own team
 * data: what opens a quest, what completes it and what it gives. The FTB Quests types live in {@link QuestBook}.
 */
public final class QuestlineGameTests {
    private static final String GUIDE = "guide";
    private static final String LETTER = "a_letter_from_the_sky";
    private static final String FIRST_STEPS = "first_steps";
    private static final String TALK = "the_more_you_know";

    private QuestlineGameTests() {
    }

    /**
     * The guide (RLM-768): a new player's book opens on it, every quest of it is open at once, is done with one check,
     * gives its item once and no character XP, and Maren's letter opens after the last of them, not before. The quests
     * come from the book, so one added to the guide later is checked too.
     */
    @QaGameTest
    public static void theGuideLocksChapterOne(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-guide");
        helper.assertValueEqual(QuestBook.openingPage(player), GUIDE, "the page the book opens on");
        List<String> guide = QuestBook.questsOn(GUIDE);
        helper.assertTrue(guide.size() >= 4, "the guide's quests: " + guide);
        for (String quest : guide) {
            helper.assertFalse(QuestBook.isOpen(player, LETTER), "the letter waits for " + quest);
            helper.assertTrue(QuestBook.isOpen(player, quest), quest + " is open from the start");
            player.getInventory().clearContent();
            QuestBook.submitTasks(player, quest);
            helper.assertTrue(QuestBook.isCompleted(player, quest), quest + " is done with one check");
            QuestBook.claimRewards(player, quest);
            List<ItemStack> given = items(player);
            helper.assertValueEqual(given.size(), 1, "the stacks " + quest + " gives");
            QuestBook.claimRewards(player, quest);
            helper.assertTrue(ItemStack.listMatches(items(player), given), quest + " gives its reward once");
            if (quest.equals("guide_loot")) {
                ApotheosisGems.assertGem(helper, given.getFirst(), "core/splendor", "chipped");
            }
        }
        helper.assertValueEqual(Characters.data(player).totalXp(), 0L, "the character XP of the guide");
        helper.assertTrue(QuestBook.isOpen(player, LETTER), "the letter opens after the guide's last quest");
        CastGameTests.logout(player);
        helper.succeed();
    }

    /**
     * A quest added to the guide later locks nobody out who finished the letter (RLM-768). Taking a guide quest's
     * completion back leaves a player as one added since would: a letter not read yet locks again until the quest is
     * checked, and a finished one stays completed, with its rewards to claim and the quest after it open.
     */
    @QaGameTest
    public static void aLaterGuideQuestLeavesAFinishedLetterAlone(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-guide-later");
        List<String> guide = QuestBook.questsOn(GUIDE);
        String later = guide.getLast();
        guide.forEach(quest -> QuestBook.submitTasks(player, quest));
        helper.assertTrue(QuestBook.isOpen(player, LETTER), "the letter is open after the guide");
        QuestBook.takeBack(player, later);
        helper.assertFalse(QuestBook.isOpen(player, LETTER), "an unread letter waits for the later guide quest");

        QuestBook.submitTasks(player, later);
        QuestBook.submitTasks(player, LETTER);
        helper.assertTrue(QuestBook.isCompleted(player, LETTER), "the letter is read");
        QuestBook.takeBack(player, later);
        helper.assertFalse(QuestBook.isCompleted(player, later), "the later guide quest is not done");
        helper.assertTrue(QuestBook.isOpen(player, FIRST_STEPS), "First Steps stays open after the finished letter");
        assertCompletedOnce(helper, player, LETTER, GeneratedItems.SKYHEARTHS_MIRROR.get());
        CastGameTests.logout(player);
        helper.succeed();
    }

    /**
     * Chapter 1's opening (RLM-718): Maren's letter opens after the guide and gives Skyhearth's Mirror; First Steps
     * opens after it, wants a cast spell and level 2, and gives a Backpack; The More You Know opens after that and gives
     * the Crafting Upgrade. A quest before its turn cannot be worked on, and its rewards come once.
     */
    @QaGameTest
    public static void chapterOneOpensWithMarensLetter(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-chapter-one");
        Item mirror = GeneratedItems.SKYHEARTHS_MIRROR.get();
        Item backpack = item(helper, "sophisticatedbackpacks:backpack");
        Item upgrade = item(helper, "sophisticatedbackpacks:crafting_upgrade");

        QuestBook.questsOn(GUIDE).forEach(quest -> QuestBook.submitTasks(player, quest));
        helper.assertTrue(QuestBook.isOpen(player, LETTER), "the letter waits for the guide alone");
        helper.assertFalse(QuestBook.isOpen(player, FIRST_STEPS), "First Steps waits for the letter");
        helper.assertFalse(QuestBook.isCompleted(player, LETTER), "the letter wants to be read");
        QuestBook.submitTasks(player, LETTER);
        assertCompletedOnce(helper, player, LETTER, mirror);
        long letterXp = Characters.data(player).totalXp();
        helper.assertTrue(letterXp > 0, "the letter gives character XP");

        helper.assertTrue(QuestBook.isOpen(player, FIRST_STEPS), "First Steps opens after the letter");
        helper.assertFalse(QuestBook.isOpen(player, TALK), "The More You Know waits for First Steps");
        CastGameTests.learn(helper, player, GeneratedSpells.BATTLE_SHOUT);
        CastResult cast = SpellCaster.cast(player, GeneratedSpells.BATTLE_SHOUT, SpellAim.NONE);
        helper.assertTrue(cast.success() && !cast.begun(), "Battle Shout was not cast at once: " + cast.failure());
        QuestBook.submitTasks(player, FIRST_STEPS);
        helper.assertValueEqual(Characters.level(player), 1, "the level after the letter's XP");
        helper.assertFalse(QuestBook.isCompleted(player, FIRST_STEPS), "a spell alone does not complete First Steps");
        Characters.rewardXp(player, Characters.xpToReach(player, 2).orElseThrow()
                - Characters.data(player).totalXp());
        helper.assertValueEqual(Characters.level(player), 2, "the level First Steps wants");
        QuestBook.submitTasks(player, FIRST_STEPS);
        assertCompletedOnce(helper, player, FIRST_STEPS, backpack);

        helper.assertTrue(QuestBook.isOpen(player, TALK), "The More You Know opens after First Steps");
        QuestBook.submitTasks(player, TALK);
        assertCompletedOnce(helper, player, TALK, upgrade);
        CastGameTests.logout(player);
        helper.succeed();
    }

    /** Skyhearth's Mirror survives lava and fire as a dropped item (Matěj, 2026-12-30, RLM-849) and does not stack. */
    @QaGameTest
    public static void skyhearthsMirrorSurvivesLavaAndDoesNotStack(GameTestHelper helper) {
        ItemStack mirror = new ItemStack(GeneratedItems.SKYHEARTHS_MIRROR.get());
        DamageSources sources = helper.getLevel().damageSources();
        helper.assertFalse(mirror.canBeHurtBy(sources.lava()), "lava does not take the Mirror");
        helper.assertFalse(mirror.canBeHurtBy(sources.inFire()), "fire does not take the Mirror");
        helper.assertFalse(mirror.isStackable(), "the Mirror does not stack");
        helper.succeed();
    }

    /** The quest is completed and gives {@code reward} once, however often its rewards are claimed. */
    private static void assertCompletedOnce(GameTestHelper helper, ServerPlayer player, String quest, Item reward) {
        helper.assertTrue(QuestBook.isCompleted(player, quest), quest + " is completed");
        QuestBook.claimRewards(player, quest);
        assertCount(helper, player, reward, quest + " claimed");
        long xp = Characters.data(player).totalXp();
        QuestBook.claimRewards(player, quest);
        assertCount(helper, player, reward, quest + " claimed again");
        helper.assertValueEqual(Characters.data(player).totalXp(), xp, "the character XP after a second claim");
    }

    private static void assertCount(GameTestHelper helper, ServerPlayer player, Item item, String when) {
        helper.assertValueEqual(player.getInventory().countItem(item), 1,
                BuiltInRegistries.ITEM.getKey(item) + " in the inventory, " + when);
    }

    private static List<ItemStack> items(ServerPlayer player) {
        return player.getInventory().getNonEquipmentItems().stream().filter(stack -> !stack.isEmpty())
                .map(ItemStack::copy).toList();
    }

    private static Item item(GameTestHelper helper, String id) {
        Identifier key = Identifier.parse(id);
        helper.assertTrue(BuiltInRegistries.ITEM.containsKey(key), "the pack has no item " + id);
        return BuiltInRegistries.ITEM.getValue(key);
    }
}
