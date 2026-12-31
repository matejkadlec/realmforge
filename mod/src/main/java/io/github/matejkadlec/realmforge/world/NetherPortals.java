package io.github.matejkadlec.realmforge.world;

import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.world.realm.RealmAccess;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.level.BlockEvent;

/**
 * Vanilla's Nether portals are dead (RLM-773; Matěj, 2026-12-28, ADR 0089): the Nether was destroyed with its gates
 * (docs/lore/outline.md), so no frame lights in any dimension, and a portal that already stands in an old world lets
 * nothing through. The dimension itself stays until M4 removes it (ADR 0025). Our realm portals are blocks of their own
 * ({@code world/realm}) and never come through here.
 */
public final class NetherPortals {
    /** How near a frame a player stands to be told why it stays dark; whoever lit it with a dispenser is near too. */
    private static final double TELL_DISTANCE = 8;

    private NetherPortals() {
    }

    /**
     * Keeps every frame dark. All of vanilla's ways to light one are fire that appears inside it (flint and steel, a
     * fire charge, lightning, lava, a dispenser), and {@code BaseFireBlock#onPlace} asks this event first. The fire
     * itself stays.
     */
    static void onPortalSpawn(BlockEvent.PortalSpawnEvent event) {
        event.setCanceled(true);
        if (event.getLevel() instanceof ServerLevel level) {
            Vec3 at = Vec3.atCenterOf(event.getPos());
            level.getPlayers(player -> !player.isSpectator() && player.position().closerThan(at, TELL_DISTANCE))
                    .forEach(NetherPortals::tell);
        }
    }

    /**
     * An entity stands in a standing Nether portal, which does nothing with it ({@code mixin/NetherPortalBlockMixin}):
     * a player is told why.
     */
    public static void onEntityInside(Entity entity) {
        if (entity instanceof ServerPlayer player && player.isAlive() && !player.isSpectator()) {
            tell(player);
        }
    }

    /** "The Nether is gone. Nothing answers.", as a realm's refusal and under its limit of once every 3 seconds. */
    private static void tell(ServerPlayer player) {
        RealmAccess.refuse(player, Component.translatable(GeneratedTexts.MESSAGE_NETHER_GONE), Component.empty());
    }
}
