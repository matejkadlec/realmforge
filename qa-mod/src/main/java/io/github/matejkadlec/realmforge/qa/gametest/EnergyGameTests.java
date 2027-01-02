package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.combat.InCombat;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.generated.GeneratedStats;
import io.github.matejkadlec.realmforge.qa.command.ResourceCommands;
import io.github.matejkadlec.realmforge.qa.command.StatsCommands;
import io.github.matejkadlec.realmforge.spell.CastFailure;
import io.github.matejkadlec.realmforge.spell.CastTexts;
import io.github.matejkadlec.realmforge.spell.ResourceTypes;
import io.github.matejkadlec.realmforge.spell.Resources;
import io.github.matejkadlec.realmforge.spell.SpellAttachments;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.List;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;

/**
 * Energy (RLM-854, architecture 11.5): a pool of 100 that starts full and regains 10 every second, in and out of
 * combat, whatever its holder's class. {@code test_energy_bolt} deals 6 fire damage for 25 energy.
 */
public final class EnergyGameTests {
    private static final double TOLERANCE = 1e-4;
    /** Marks this test's husk, as other tests' husks may stand nearby. */
    private static final String TARGET_TAG = "realmforge_qa.energy_target";

    private EnergyGameTests() {
    }

    /** A player without a character has 100 energy after the first second; an emptied pool is full again 10 s later. */
    @QaGameTest
    public static void energyStartsFullAndRegainsTenASecond(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-energy-pace");
        helper.assertFalse(player.getData(SpellAttachments.COMBAT).hasResource(ResourceTypes.ENERGY.getKey()),
                "no pool before the first second");
        seconds(player, 1);
        assertEnergy(helper, player, 100, "a new pool starts full");
        Resources.set(player, ResourceTypes.ENERGY, 0);
        seconds(player, 1);
        assertEnergy(helper, player, 10, "one second");
        seconds(player, 4);
        assertEnergy(helper, player, 50, "five seconds");
        seconds(player, 5);
        assertEnergy(helper, player, 100, "ten seconds");
        seconds(player, 1);
        assertEnergy(helper, player, 100, "never beyond 100");
        logout(player);
        helper.succeed();
    }

    /** A hit dealt gives no energy, and a fight changes nothing about its pace. */
    @QaGameTest
    public static void energyKeepsItsPaceInCombat(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-energy-combat");
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 2));
        seconds(player, 1);
        Resources.set(player, ResourceTypes.ENERGY, 0);
        player.attack(husk);
        helper.assertTrue(InCombat.isInCombat(player), "the hit puts the player in combat");
        assertEnergy(helper, player, 0, "a hit gives no energy");
        seconds(player, 2);
        helper.assertTrue(InCombat.isInCombat(player), "still in combat");
        assertEnergy(helper, player, 20, "two seconds in combat");
        logout(player);
        helper.succeed();
    }

    /** {@code /qa spell cast} takes a spell's energy; a pool short of it refuses the cast by the resource's name. */
    @QaGameTest
    public static void aSpellCostsEnergy(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-energy-cast");
        StatsCommands.setBase(player, GeneratedStats.CRIT_CHANCE, 0);
        Husk husk = SpellGameTests.husk(helper, new BlockPos(2, 1, 2));
        husk.addTag(TARGET_TAG);
        String cast = "qa spell cast realmforge:test_energy_bolt @n[type=husk,tag=" + TARGET_TAG + "]";
        seconds(player, 1);
        run(player, "qa spell learn realmforge:test_energy_bolt");
        run(player, cast);
        assertEnergy(helper, player, 75, "the cast took 25");
        assertHealth(helper, husk, SpellGameTests.HEALTH - 6, "and the bolt landed");

        run(player, "qa spell reset");
        run(player, "qa spell resource energy 20");
        run(player, cast);
        assertEnergy(helper, player, 20, "a refused cast takes nothing");
        assertHealth(helper, husk, SpellGameTests.HEALTH - 6, "and does nothing");
        CastFailure failure = SpellCaster.cast(player, GeneratedSpells.TEST_ENERGY_BOLT, husk).failureOrNull();
        helper.assertValueEqual(failure, CastFailure.NOT_ENOUGH_RESOURCE, "20 energy do not pay 25");
        helper.assertValueEqual(CastTexts.failure(failure, Spells.get(player.registryAccess(),
                        GeneratedSpells.TEST_ENERGY_BOLT).map(Holder::value)).getString(), "Not enough Energy",
                "what it reads");
        run(player, "qa spell resource energy 25");
        run(player, cast);
        assertEnergy(helper, player, 0, "exactly 25 pay it");
        assertHealth(helper, husk, SpellGameTests.HEALTH - 12, "and the second bolt landed");
        logout(player);
        helper.succeed();
    }

    /**
     * {@code /qa spell resource energy} sets the pool within its 100, and {@code /qa resource energy autofill} fills it.
     */
    @QaGameTest
    public static void qaCommandsSetAndFillEnergy(GameTestHelper helper) {
        ServerPlayer player = player(helper, "qa-energy-commands");
        run(player, "qa spell resource energy 40");
        assertEnergy(helper, player, 40, "/qa spell resource energy 40");
        run(player, "qa spell resource energy 400");
        assertEnergy(helper, player, 100, "set within the maximum");
        Resources.set(player, ResourceTypes.ENERGY, 0);
        run(player, "qa resource energy autofill true");
        assertEnergy(helper, player, 100, "autofill fills it at once");
        Resources.set(player, ResourceTypes.ENERGY, 0);
        player.doTick();
        assertEnergy(helper, player, 100, "and again on the next tick");
        run(player, "qa resource energy autofill false");
        helper.assertValueEqual(player.getData(ResourceCommands.AUTOFILL), List.of(), "autofill off");
        logout(player);
        helper.succeed();
    }

    /** A fake player at the platform's south edge, in survival, without a character. */
    private static ServerPlayer player(GameTestHelper helper, String name) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, name, new Vec3(2.5, 1, 0.5));
        player.setGameMode(GameType.SURVIVAL);
        return player;
    }

    private static void assertEnergy(GameTestHelper helper, ServerPlayer player, double expected, String what) {
        float amount = Resources.amount(player, ResourceTypes.ENERGY);
        helper.assertTrue(Math.abs(amount - expected) <= TOLERANCE,
                what + ": energy " + expected + " expected, got " + amount);
    }

    private static void assertHealth(GameTestHelper helper, Husk husk, double expected, String what) {
        helper.assertTrue(Math.abs(husk.getHealth() - expected) <= TOLERANCE,
                what + ": health " + expected + " expected, got " + husk.getHealth());
    }

    /** Plays {@code count} seconds of player ticks, which a fake player's connection never does by itself. */
    private static void seconds(ServerPlayer player, int count) {
        for (int i = 0; i < count * Resources.INTERVAL_TICKS; i++) {
            player.tickCount++;
            player.doTick();
        }
    }

    private static void run(ServerPlayer player, String command) {
        CommandSourceStack source = player.createCommandSourceStack().withPermission(PermissionSet.ALL_PERMISSIONS);
        player.level().getServer().getCommands().performPrefixedCommand(source, command);
    }

    private static void logout(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }
}
