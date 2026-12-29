package io.github.matejkadlec.realmforge.client.animation;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellRequirement;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.neoforged.neoforge.common.Tags;

/**
 * What a swing moves (RLM-444, architecture 11.6): a Warrior spell's weapon or shield, and the arms that move it.
 *
 * <p>The animations are keyed for a right-handed player, the weapon in the right hand and the shield in the left; one
 * whose tool is on the other side ({@link #mirrored}) plays mirrored. Slam and Reckless Strike swing the main hand's
 * weapon; a spell that needs a shield ({@link SpellRequirement#SHIELD}) moves the shield, in whichever hand it is.
 *
 * @param arm the arm that holds the tool
 * @param shield whether the tool is a shield, not a weapon
 * @param bothHands whether the other hand holds the weapon too: a two-handed one, with nothing in the off hand
 */
public record WeaponMove(HumanoidArm arm, boolean shield, boolean bothHands) {
    /** Every weapon Better Combat calls two-handed, bound by {@code compat/bettercombat/TwoHandedWeapons}. */
    private static final TagKey<Item> TWO_HANDED_WEAPONS =
            TagKey.create(Registries.ITEM, Realmforge.id("two_handed_weapons"));

    /** What {@code player} moves as they cast {@code spell}. */
    public static WeaponMove of(Player player, Spell spell) {
        if (spell.requires().contains(SpellRequirement.SHIELD)) {
            boolean offHand = player.getItemInHand(InteractionHand.OFF_HAND).is(Tags.Items.TOOLS_SHIELD);
            return new WeaponMove(offHand ? player.getMainArm().getOpposite() : player.getMainArm(), true, false);
        }
        boolean bothHands = player.getMainHandItem().is(TWO_HANDED_WEAPONS) && player.getOffhandItem().isEmpty();
        return new WeaponMove(player.getMainArm(), false, bothHands);
    }

    /** Whether the tool is not in the hand its animation is keyed for: the right for a weapon, the left for a shield. */
    boolean mirrored() {
        return arm != (shield ? HumanoidArm.LEFT : HumanoidArm.RIGHT);
    }
}
