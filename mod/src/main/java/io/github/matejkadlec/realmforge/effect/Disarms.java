package io.github.matejkadlec.realmforge.effect;

import io.github.matejkadlec.realmforge.combat.DamagePipeline;
import io.github.matejkadlec.realmforge.combat.SpellSchools;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

/**
 * Disarms (RLM-754, architecture 11.4; Matěj, 2026-12-31: "all attacks say 'Miss', instead of damage number, same as in
 * wow"): while a status effect of ours marked {@code disarm} lasts, its holder swings and shoots as usual, and every
 * weapon hit misses, melee and projectiles, as a dodged one does ({@link DamagePipeline#missed}). It goes by the state
 * of the attacker as the hit lands. Spells hit, a Warrior's swings too: their hits are school damage. Players, mobs and
 * bosses alike, on the logical server.
 */
public final class Disarms {
    private Disarms() {
    }

    static void register() {
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, LivingIncomingDamageEvent.class, Disarms::onIncomingDamage);
    }

    /** Before the damage pipeline, so a hit misses once, never dodged or blocked as well. */
    private static void onIncomingDamage(LivingIncomingDamageEvent event) {
        LivingEntity defender = event.getEntity();
        DamageSource source = event.getSource();
        if (defender.level() instanceof ServerLevel level && source.getEntity() instanceof LivingEntity attacker
                && Hindrances.isDisarmed(attacker) && DamagePipeline.meleeOrRanged(source)
                && SpellSchools.of(level.registryAccess(), source).isEmpty()) {
            event.setCanceled(true);
            DamagePipeline.missed(defender, source);
        }
    }
}
