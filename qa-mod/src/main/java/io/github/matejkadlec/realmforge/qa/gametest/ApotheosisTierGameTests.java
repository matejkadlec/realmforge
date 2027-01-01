package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.authlib.GameProfile;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedRealmExpectations.RealmExpectation;
import java.util.UUID;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stat;
import net.minecraft.stats.Stats;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;

/**
 * The realms raise a player's world tier (RLM-1011; the Apotheosis design, "World tiers"): Haven on the first join, the
 * realm's tier on a visit, never down. {@link ApotheosisLoot} reads the tier, so this class names no Apotheosis type
 * (the lean dev client runs without it).
 */
public final class ApotheosisTierGameTests {
    private static final Identifier TIERS_ACTIVATED = Identifier.parse("apotheosis:world_tiers_activated");

    private ApotheosisTierGameTests() {
    }

    /**
     * Done when: a new player is at Haven, the first arrival in Undervault raises them to Frontier, and the way back,
     * a second arrival and a death change nothing.
     */
    @QaGameTest
    public static void theFirstVisitToUndervaultRaisesAPlayerToFrontier(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        RealmExpectation stone = RealmGameTests.stone();
        ServerLevel realm = RealmGameTests.realm(helper, stone);
        Vec3 start = helper.absoluteVec(QaPlayers.PLATFORM_MIDDLE);
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-tier-visit");
        try {
            assertTier(helper, player, "haven", "a new player");
            helper.assertValueEqual(activations(player), 1, "the first join activated a tier, so no item is Unidentified");
            RealmGameTests.unlock(helper, player, stone);

            helper.assertTrue(RealmGameTests.teleport(player, realm, RealmGameTests.IN_REALM), "the player enters");
            assertTier(helper, player, "frontier", "after the first arrival in Undervault");
            helper.assertValueEqual(activations(player), 2, "the visit changed the tier once");

            helper.assertTrue(RealmGameTests.teleport(player, helper.getLevel(), start), "the player returns");
            assertTier(helper, player, "frontier", "back in Overworld");
            helper.assertTrue(RealmGameTests.teleport(player, realm, RealmGameTests.IN_REALM), "the player enters again");
            assertTier(helper, player, "frontier", "after the second arrival");
            helper.assertValueEqual(activations(player), 2, "neither trip set a tier again");

            player = server.getPlayerList().respawn(player, false, Entity.RemovalReason.KILLED);
            assertTier(helper, player, "frontier", "after a death");
        } finally {
            server.getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /** Done when: a visit never lowers a higher tier. */
    @QaGameTest
    public static void aVisitNeverLowersATier(GameTestHelper helper) {
        RealmExpectation stone = RealmGameTests.stone();
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-tier-higher");
        try {
            ApotheosisGameTests.run(player, "apoth set_world_tier @s summit");
            assertTier(helper, player, "summit", "set by command");
            RealmGameTests.unlock(helper, player, stone);
            helper.assertTrue(RealmGameTests.teleport(player, RealmGameTests.realm(helper, stone), RealmGameTests.IN_REALM),
                    "the player enters");
            assertTier(helper, player, "summit", "after an arrival in Undervault");
        } finally {
            ApotheosisGameTests.logout(player);
        }
        helper.succeed();
    }

    /** A refused trip is no visit: the player stays at Haven. */
    @QaGameTest
    public static void aRefusedTripRaisesNoTier(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-tier-refused");
        try {
            ServerLevel realm = RealmGameTests.realm(helper, RealmGameTests.stone());
            helper.assertFalse(RealmGameTests.teleport(player, realm, RealmGameTests.IN_REALM), "the trip is refused");
            assertTier(helper, player, "haven", "after a refused trip");
        } finally {
            ApotheosisGameTests.logout(player);
        }
        helper.succeed();
    }

    /** A relog activates no tier again. */
    @QaGameTest
    public static void aReturningPlayerActivatesNoTierAgain(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        GameProfile profile = new GameProfile(UUID.randomUUID(), "qa-tier-return");
        ServerPlayer first = QaPlayers.loginOnPlatform(helper, profile);
        server.getPlayerList().remove(first);

        ServerPlayer again = QaPlayers.loginOnPlatform(helper, profile);
        try {
            assertTier(helper, again, "haven", "after a relog");
            helper.assertValueEqual(activations(again), 1, "a relog activates no tier");
        } finally {
            server.getPlayerList().remove(again);
        }
        helper.succeed();
    }

    /** The pack's config turns changes by hand off, so the World Tier screen lowers nothing. */
    @QaGameTest
    public static void tiersCannotBeChangedByHand(GameTestHelper helper) {
        helper.assertFalse(ApotheosisLoot.manualTierChanges(), "Enable Manual World Tier Changes is off in the pack");
        helper.succeed();
    }

    private static void assertTier(GameTestHelper helper, ServerPlayer player, String tier, String when) {
        helper.assertValueEqual(ApotheosisLoot.tier(player), tier, "the world tier, " + when);
    }

    private static int activations(ServerPlayer player) {
        return player.getStats().getValue(tiersActivated());
    }

    private static Stat<Identifier> tiersActivated() {
        // The registry's own instance: a stat is looked up by identity.
        Identifier id = BuiltInRegistries.CUSTOM_STAT.getValue(TIERS_ACTIVATED);
        return Stats.CUSTOM.get(id);
    }
}
