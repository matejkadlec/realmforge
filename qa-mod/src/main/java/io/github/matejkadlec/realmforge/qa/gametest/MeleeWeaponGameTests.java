package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.character.CharacterBonuses;
import io.github.matejkadlec.realmforge.character.RacialPassives;
import io.github.matejkadlec.realmforge.combat.WeaponBlocks;
import io.github.matejkadlec.realmforge.compat.bettercombat.TwoHandedWeapons;
import io.github.matejkadlec.realmforge.generated.GeneratedStats;
import io.github.matejkadlec.realmforge.item.TwoHandedGear;
import io.github.matejkadlec.realmforge.spell.SpellRequirement;
import io.github.matejkadlec.realmforge.stats.CharacterStats;
import java.util.List;
import java.util.Map;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;

/**
 * RLM-617: the Katana, the Hammer and the Rapier in vanilla's seven materials, against Matěj's table of 2026-11-04,
 * written here on its own so a typo in one item's YAML shows.
 *
 * <pre>
 * Weapon  Hands       Attack speed  Damage        Other
 * Katana  two-handed  2.0           sword - 1     reach 3.5, a Better Combat combo
 * Hammer  two-handed  0.9           sword x 1.75  an area slam, 10 % Armor Shred
 * Rapier  one-handed  1.8           sword - 1     10 % Armor Shred
 * </pre>
 */
public final class MeleeWeaponGameTests {
    private static final double TOLERANCE = 1e-3;
    /** A material's prefix in our ids, and vanilla's sword of it, which a weapon's damage is counted from. */
    private static final Map<String, Item> SWORDS = Map.of(
            "wooden", Items.WOODEN_SWORD,
            "stone", Items.STONE_SWORD,
            "copper", Items.COPPER_SWORD,
            "iron", Items.IRON_SWORD,
            "golden", Items.GOLDEN_SWORD,
            "diamond", Items.DIAMOND_SWORD,
            "netherite", Items.NETHERITE_SWORD);
    /** The materials the ticket's done-when names, with their swords' damage in the tooltip, spelled out. */
    private static final Map<String, Double> NAMED_SWORD_DAMAGE = Map.of("iron", 6.0, "netherite", 8.0);
    private static final List<String> TYPES = List.of("katana", "hammer", "rapier");

    private MeleeWeaponGameTests() {
    }

    /**
     * Done when of RLM-617: each weapon's damage, attack speed and Armor Shred match the table, for iron and netherite
     * by the numbers and for every material by vanilla's sword of it; the Katana alone reaches half a block farther, and
     * each wears like the sword of its material.
     */
    @QaGameTest
    public static void theWeaponsMatchTheTable(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-weapon-table");
        player.setGameMode(GameType.SURVIVAL);
        try {
            player.doTick();
            double bareReach = player.getAttributeValue(Attributes.ENTITY_INTERACTION_RANGE);
            assertClose(helper, bareReach, 3, "a player's reach without a weapon");
            for (Map.Entry<String, Item> material : SWORDS.entrySet()) {
                ItemStack sword = new ItemStack(material.getValue());
                double swordDamage = swordDamage(helper, sword);
                Double named = NAMED_SWORD_DAMAGE.get(material.getKey());
                if (named != null) {
                    assertClose(helper, swordDamage, named, "vanilla's " + material.getKey() + " sword damage");
                }
                for (String type : TYPES) {
                    String id = material.getKey() + "_" + type;
                    ItemStack stack = new ItemStack(weapon(helper, id));
                    player.setItemSlot(EquipmentSlot.MAINHAND, stack);
                    player.doTick();
                    assertClose(helper, player.getAttributeValue(Attributes.ATTACK_DAMAGE),
                            type.equals("hammer") ? swordDamage * 1.75 : swordDamage - 1, id + " attack damage");
                    assertClose(helper, player.getAttributeValue(Attributes.ATTACK_SPEED),
                            switch (type) {
                                case "katana" -> 2.0;
                                case "hammer" -> 0.9;
                                default -> 1.8;
                            }, id + " attack speed");
                    assertClose(helper, player.getAttributeValue(GeneratedStats.ARMOR_SHRED),
                            type.equals("katana") ? 0 : 0.1, id + " Armor Shred");
                    assertClose(helper, player.getAttributeValue(Attributes.ENTITY_INTERACTION_RANGE),
                            type.equals("katana") ? 3.5 : 3, id + " reach");
                    helper.assertValueEqual(stack.getMaxDamage(), sword.getMaxDamage(), id + " durability");
                    player.setItemSlot(EquipmentSlot.MAINHAND, ItemStack.EMPTY);
                    player.doTick();
                }
            }
        } finally {
            logout(player);
        }
        helper.succeed();
    }

    /**
     * The Katana and the Hammer take both hands and the Rapier one, by their Better Combat presets (our weapon
     * attribute files: Better Combat's own guess for an id with "hammer" is its one-handed mace). A two-handed one is
     * raised to block (RLM-297) and empties the off hand while it is held, so no shield goes with it; none takes the
     * wands' shield lock. All are melee weapons for the melee spells.
     */
    @QaGameTest
    public static void theKatanaAndTheHammerTakeBothHands(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-weapon-hands");
        player.setGameMode(GameType.SURVIVAL);
        try {
            for (String material : SWORDS.keySet()) {
                for (String type : TYPES) {
                    String id = material + "_" + type;
                    Item item = weapon(helper, id);
                    ItemStack stack = new ItemStack(item);
                    boolean twoHanded = !type.equals("rapier");
                    helper.assertValueEqual(TwoHandedWeapons.twoHanded(item), twoHanded,
                            id + " two-handed for Better Combat");
                    helper.assertValueEqual(stack.is(TwoHandedWeapons.TWO_HANDED_WEAPONS), twoHanded,
                            id + " in the two-handed weapons tag");
                    helper.assertValueEqual(stack.is(WeaponBlocks.RAISABLE), twoHanded, id + " raised to block");
                    helper.assertFalse(stack.is(TwoHandedGear.TWO_HANDED), id + " takes no shield lock");
                    helper.assertTrue(stack.is(SpellRequirement.MELEE_WEAPONS), id + " is a melee weapon for spells");

                    player.setItemSlot(EquipmentSlot.MAINHAND, stack);
                    player.setItemSlot(EquipmentSlot.OFFHAND, new ItemStack(Items.SHIELD));
                    helper.assertValueEqual(player.getItemBySlot(EquipmentSlot.OFFHAND).is(Items.SHIELD), !twoHanded,
                            id + ": a shield in the off hand counts");
                    player.setItemSlot(EquipmentSlot.MAINHAND, ItemStack.EMPTY);
                    helper.assertTrue(player.getItemBySlot(EquipmentSlot.OFFHAND).is(Items.SHIELD),
                            "the shield counts again without " + id);
                    player.setItemSlot(EquipmentSlot.OFFHAND, ItemStack.EMPTY);
                }
            }
        } finally {
            logout(player);
        }
        helper.succeed();
    }

    /**
     * Matěj, 2026-11-04: the Human's Sword Specialization counts the Katana and the Rapier, never the Hammer, in the
     * attack damage and in the weapon's tooltip.
     */
    @QaGameTest
    public static void swordSpecializationCountsTheKatanaAndTheRapier(GameTestHelper helper) {
        ServerPlayer player = ClassKitGameTests.character(helper, "qa-weapon-sword", "warrior");
        try {
            Identifier passive = CharacterBonuses.passiveModifierId(Realmforge.id("human"), 0);
            AttributeInstance attackDamage = player.getAttribute(Attributes.ATTACK_DAMAGE);
            for (String material : List.of("iron", "netherite")) {
                for (String type : TYPES) {
                    String id = material + "_" + type;
                    ItemStack stack = new ItemStack(weapon(helper, id));
                    player.setItemSlot(EquipmentSlot.MAINHAND, stack);
                    CharacterStats.recompute(player);
                    List<String> tooltip = RacialPassives.tooltip(player, stack).stream().map(Component::getString)
                            .toList();
                    if (type.equals("hammer")) {
                        helper.assertTrue(attackDamage.getModifier(passive) == null, "nothing with the " + id);
                        helper.assertValueEqual(tooltip, List.of(), "no tooltip lines on the " + id);
                    } else {
                        helper.assertTrue(attackDamage.getModifier(passive) != null
                                        && Math.abs(attackDamage.getModifier(passive).amount() - 0.1) <= TOLERANCE,
                                "+10 % with the " + id + ": " + attackDamage.getModifier(passive));
                        helper.assertValueEqual(tooltip, List.of("Sword Specialization", " +10% Damage"),
                                "the tooltip lines on the " + id);
                    }
                }
            }
        } finally {
            logout(player);
        }
        helper.succeed();
    }

    /**
     * Each takes the melee weapon enchantments (Sharpness, Fire Aspect, Looting, Knockback) but never Sweeping Edge,
     * which is the sword's own; the two blades cut like a sword (cobwebs fast, bamboo at once) and the Hammer mines
     * nothing faster; none breaks a block in creative mode.
     */
    @QaGameTest
    public static void theWeaponsEnchantAndCutAsTheirKind(GameTestHelper helper) {
        for (String material : SWORDS.keySet()) {
            for (String type : TYPES) {
                String id = material + "_" + type;
                ItemStack stack = new ItemStack(weapon(helper, id));
                helper.assertTrue(stack.is(ItemTags.MELEE_WEAPON_ENCHANTABLE), id + " takes Looting and Knockback");
                helper.assertTrue(stack.is(ItemTags.SHARP_WEAPON_ENCHANTABLE), id + " takes Sharpness");
                helper.assertTrue(stack.is(ItemTags.FIRE_ASPECT_ENCHANTABLE), id + " takes Fire Aspect");
                helper.assertFalse(stack.is(ItemTags.SWEEPING_ENCHANTABLE), id + " takes no Sweeping Edge");
                helper.assertFalse(stack.is(ItemTags.SWORDS), id + " is no vanilla sword");
                boolean blade = !type.equals("hammer");
                assertClose(helper, stack.getDestroySpeed(Blocks.COBWEB.defaultBlockState()), blade ? 15 : 1,
                        id + " speed through a cobweb");
                helper.assertValueEqual(stack.getDestroySpeed(Blocks.BAMBOO.defaultBlockState()) > 1000, blade,
                        id + " cuts bamboo at once");
                assertClose(helper, stack.getDestroySpeed(Blocks.STONE.defaultBlockState()), 1, id + " speed on stone");
                helper.assertFalse(stack.get(DataComponents.TOOL).canDestroyBlocksInCreative(),
                        id + " breaks no block in creative mode");
            }
        }
        helper.succeed();
    }

    /** A sword's damage as its tooltip shows it: a player's 1 plus the sword's base attack damage modifier. */
    private static double swordDamage(GameTestHelper helper, ItemStack sword) {
        ItemAttributeModifiers modifiers = sword.getOrDefault(DataComponents.ATTRIBUTE_MODIFIERS,
                ItemAttributeModifiers.EMPTY);
        return 1 + modifiers.modifiers().stream()
                .filter(entry -> entry.modifier().id().equals(Item.BASE_ATTACK_DAMAGE_ID))
                .mapToDouble(entry -> entry.modifier().amount())
                .findFirst()
                .orElseThrow(() -> helper.assertionException(sword + " has no base attack damage"));
    }

    private static Item weapon(GameTestHelper helper, String id) {
        Item item = BuiltInRegistries.ITEM.getValue(Realmforge.id(id));
        helper.assertTrue(item != null && item != Items.AIR, "no item realmforge:" + id);
        return item;
    }

    private static void assertClose(GameTestHelper helper, double got, double want, String what) {
        helper.assertTrue(Math.abs(got - want) <= TOLERANCE, what + ": expected " + want + ", got " + got);
    }

    private static void logout(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }
}
