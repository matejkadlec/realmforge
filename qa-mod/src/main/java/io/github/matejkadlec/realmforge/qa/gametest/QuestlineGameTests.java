package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.spell.CastResult;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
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
    private static final String LETTER = "a_letter_from_the_sky";
    private static final String FIRST_STEPS = "first_steps";
    private static final String TALK = "the_more_you_know";

    private QuestlineGameTests() {
    }

    /**
     * Chapter 1's opening (RLM-718): Maren's letter is open from the start and gives Skyhearth's Mirror; First Steps
     * opens after it, wants a cast spell and level 2, and gives a Backpack; The More You Know opens after that and gives
     * the Crafting Upgrade. A quest before its turn cannot be worked on, and its rewards come once.
     */
    @QaGameTest
    public static void chapterOneOpensWithMarensLetter(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-chapter-one");
        Item mirror = GeneratedItems.SKYHEARTHS_MIRROR.get();
        Item backpack = item(helper, "sophisticatedbackpacks:backpack");
        Item upgrade = item(helper, "sophisticatedbackpacks:crafting_upgrade");

        helper.assertTrue(QuestBook.isOpen(player, LETTER), "the letter waits for nothing");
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

    private static Item item(GameTestHelper helper, String id) {
        Identifier key = Identifier.parse(id);
        helper.assertTrue(BuiltInRegistries.ITEM.containsKey(key), "the pack has no item " + id);
        return BuiltInRegistries.ITEM.getValue(key);
    }
}
