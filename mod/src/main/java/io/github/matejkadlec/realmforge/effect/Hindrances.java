package io.github.matejkadlec.realmforge.effect;

import java.util.function.Predicate;
import java.util.function.ToDoubleFunction;
import net.minecraft.core.Holder;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;

/**
 * What our status effects keep their holder from doing, short of a stun (RLM-754, architecture 11.4), read by the
 * systems that ask:
 *
 * <ul>
 *   <li><b>a silence</b> (Silenced): no spells. The spell engine refuses its holder's casts and interrupts the one in
 *   progress ({@code spell/SpellCaster}, {@code spell/Casting}, {@code spell/Auras}); weapons, food, potions and what a
 *   proc casts by itself still work;</li>
 *   <li><b>less weapon damage</b> (Disarmed): {@link DamageShares} lowers its holder's weapon hits;</li>
 *   <li><b>less rage gained</b> (Dampened): {@code spell/Resources#gain} lowers it; a class without rage loses mana
 *   regeneration instead, which is a stat's modifier;</li>
 *   <li><b>no sprinting</b> (Weight of Stone): {@code mixin/PlayerSprintMixin} asks it on the client, which decides
 *   when its own player sprints and knows that player's effects.</li>
 * </ul>
 */
public final class Hindrances {
    private Hindrances() {
    }

    /** Whether {@code effect} is a silence. */
    public static boolean isSilence(Holder<MobEffect> effect) {
        return effect.value() instanceof StatusEffect status && status.isSilence();
    }

    /** Whether {@code entity} is silenced now. */
    public static boolean isSilenced(LivingEntity entity) {
        return any(entity, StatusEffect::isSilence);
    }

    /** Whether one of {@code entity}'s effects keeps it from sprinting now, on the server and on its own client. */
    public static boolean cannotSprint(LivingEntity entity) {
        return any(entity, StatusEffect::stopsSprint);
    }

    /** The share of its damage that {@code entity}'s weapon hits deal now, 1 for all of it. */
    static double weaponDamage(LivingEntity entity) {
        return product(entity, StatusEffect::weaponDamage);
    }

    /** The share of the rage it would gain that {@code entity} gains now, 1 for all of it. */
    static double rageGained(LivingEntity entity) {
        return product(entity, StatusEffect::rageGained);
    }

    private static boolean any(LivingEntity entity, Predicate<StatusEffect> rule) {
        for (MobEffectInstance instance : entity.getActiveEffects()) {
            if (instance.getEffect().value() instanceof StatusEffect status && rule.test(status)) {
                return true;
            }
        }
        return false;
    }

    private static double product(LivingEntity entity, ToDoubleFunction<StatusEffect> share) {
        double product = 1;
        for (MobEffectInstance instance : entity.getActiveEffects()) {
            if (instance.getEffect().value() instanceof StatusEffect status) {
                product *= share.applyAsDouble(status);
            }
        }
        return product;
    }
}
