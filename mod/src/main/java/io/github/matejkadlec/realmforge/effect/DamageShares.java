package io.github.matejkadlec.realmforge.effect;

import io.github.matejkadlec.realmforge.combat.DamagePipeline;
import io.github.matejkadlec.realmforge.combat.SchoolDamageSource;
import io.github.matejkadlec.realmforge.combat.SpellSchools;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;

/**
 * Status effects that change how much a hit deals (RLM-754, architecture 11.4), on the logical server. They act on
 * what is left after armor and resistances ({@code LivingDamageEvent.Pre}), so half is exactly half, before a magic
 * shield or absorption hearts take their part.
 *
 * <ul>
 *   <li><b>{@code weapon_damage_percent}</b> (Disarmed) lowers the weapon hits of its holder, melee and projectiles, by
 *   the state of the attacker as the hit lands; a spell's hit, a Warrior's swing included, is untouched.</li>
 *   <li><b>{@code damage_taken}</b> without hits (Petrified) lowers every damage its holder takes, but what nothing
 *   stops ({@code #minecraft:bypasses_invulnerability}: {@code /kill}, the void).</li>
 *   <li><b>{@code damage_taken}</b> with hits (Stone Ward) lowers that many hits of an attacker that deal damage and
 *   ends after the last. A hit that is dodged, blocked in full or dropped by the hurt cooldown uses none up, and
 *   the ticks of a damage over time and the world's damage are neither lowered nor counted.</li>
 * </ul>
 */
public final class DamageShares {
    private DamageShares() {
    }

    static void register() {
        NeoForge.EVENT_BUS.addListener(LivingDamageEvent.Pre.class, DamageShares::onDamagePre);
        NeoForge.EVENT_BUS.addListener(LivingDamageEvent.Post.class, DamageShares::onDamagePost);
    }

    private static void onDamagePre(LivingDamageEvent.Pre event) {
        LivingEntity defender = event.getEntity();
        if (!(defender.level() instanceof ServerLevel level)) {
            return;
        }
        double share = dealt(level, event.getSource()) * taken(defender, event.getSource());
        if (share < 1) {
            event.setNewDamage((float) (event.getNewDamage() * share));
        }
    }

    /** The share of its damage that a hit of {@code source} deals: less for a weapon hit of a disarmed attacker. */
    private static double dealt(ServerLevel level, DamageSource source) {
        return source.getEntity() instanceof LivingEntity attacker && DamagePipeline.meleeOrRanged(source)
                && SpellSchools.of(level.registryAccess(), source).isEmpty() ? Hindrances.weaponDamage(attacker) : 1;
    }

    /** The share of the damage of {@code source} that {@code defender} takes. */
    private static double taken(LivingEntity defender, DamageSource source) {
        double share = 1;
        for (MobEffectInstance instance : defender.getActiveEffects()) {
            if (instance.getEffect().value() instanceof StatusEffect status && status.damageTaken().isPresent()
                    && status.damageTaken().get().lowers(isHit(defender, source), stoppable(source))) {
                share *= status.damageTaken().get().share();
            }
        }
        return share;
    }

    /** A hit that dealt damage uses up one of each ward's, and the last one ends it. */
    private static void onDamagePost(LivingDamageEvent.Post event) {
        LivingEntity defender = event.getEntity();
        if (defender.level().isClientSide() || event.getInflictedDamage() <= 0
                || !isHit(defender, event.getSource())) {
            return;
        }
        List<Holder<MobEffect>> spent = new ArrayList<>();
        for (MobEffectInstance instance : defender.getActiveEffects()) {
            Holder<MobEffect> effect = instance.getEffect();
            if (effect.value() instanceof StatusEffect status
                    && status.damageTaken().filter(StatusEffect.DamageTaken::countsHits).isPresent()
                    && EffectHits.count(defender, effect) >= status.damageTaken().get().hits()) {
                spent.add(effect);
            }
        }
        spent.forEach(defender::removeEffect);
    }

    /** Whether the damage is a hit of an attacker, not a damage over time's tick, the world's or the holder's own. */
    private static boolean isHit(LivingEntity defender, DamageSource source) {
        return source.getEntity() != null && source.getEntity() != defender && stoppable(source)
                && SchoolDamageSource.tickOf(source).isEmpty();
    }

    private static boolean stoppable(DamageSource source) {
        return !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY);
    }
}
