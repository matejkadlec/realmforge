package io.github.matejkadlec.realmforge.effect;

import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * The attack speed that our status effects give a mob (RLM-827: Rallied). A player's attack speed is an attribute, but a
 * mob has none: vanilla's goals count fixed ticks between two attacks. So the goals that attack ask here how long a wait
 * of theirs is now: our own melee goal, and vanilla's melee and crossbow goals through {@code mixin/} (architecture
 * 11.4). Only our effects count, not the weapon in the mob's hand, whose attack speed vanilla ignores too.
 */
public final class AttackPace {
    private AttackPace() {
    }

    /** How many ticks a wait of {@code ticks} between two attacks of {@code mob} takes now: at least 1. */
    public static int ticks(Mob mob, int ticks) {
        double speed = speed(mob);
        return speed == 1 ? ticks : Math.max(1, (int) Math.round(ticks / speed));
    }

    /** The attack speed {@code entity}'s status effects of ours give it, as a factor: 1 without any, 1.1 at + 10 %. */
    public static double speed(LivingEntity entity) {
        double[] speed = {1};
        for (MobEffectInstance active : entity.getActiveEffects()) {
            if (active.getEffect().value() instanceof StatusEffect effect) {
                effect.createModifiers(active.getAmplifier(), (attribute, modifier) -> {
                    // A flat amount means attacks a second, which a mob's goal does not count in.
                    if (attribute.value() == Attributes.ATTACK_SPEED.value()
                            && modifier.operation() != AttributeModifier.Operation.ADD_VALUE) {
                        speed[0] *= 1 + modifier.amount();
                    }
                });
            }
        }
        return Mth.clamp(speed[0], 0.1, 10);
    }
}
