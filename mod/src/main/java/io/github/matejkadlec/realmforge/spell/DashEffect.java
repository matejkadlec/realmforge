package io.github.matejkadlec.realmforge.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * {@code realmforge:dash}: throws the caster toward the target (an enemy, a ground point, or along a direction) with a
 * burst of speed, which friction then slows as for any push: about 2 blocks on the ground for a strength of 1, and
 * farther with a lift, as the air slows less. A backward dash (RLM-805: a ranged class's leap back) throws it against
 * its look instead, level with the ground, so looking up or down never changes where it goes. A player's client moves
 * the player once the server sends the burst.
 *
 * @param strength the burst's speed in blocks per tick at rank 1
 * @param strengthPerLevel added to it for every rank above 1
 * @param lift upward speed in blocks per tick added to the throw
 * @param backward whether it goes against the caster's look; the pipeline allows it with a direction only
 */
public record DashEffect(double strength, double strengthPerLevel, double lift, boolean backward)
        implements SpellEffect {
    public static final double MAX_STRENGTH = 5;
    public static final double MAX_LIFT = 2;

    public static final MapCodec<DashEffect> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance
            .group(Codec.doubleRange(0, MAX_STRENGTH).fieldOf("strength").forGetter(DashEffect::strength),
                    Codec.doubleRange(0, MAX_STRENGTH).optionalFieldOf("strength_per_level", 0.0)
                            .forGetter(DashEffect::strengthPerLevel),
                    Codec.doubleRange(0, MAX_LIFT).optionalFieldOf("lift", 0.0).forGetter(DashEffect::lift),
                    Codec.BOOL.optionalFieldOf("backward", false).forGetter(DashEffect::backward))
            .apply(instance, DashEffect::new));

    @Override
    public MapCodec<DashEffect> codec() {
        return MAP_CODEC;
    }

    /** The burst's speed in blocks per tick at rank {@code level}. */
    public double strengthAt(int level) {
        return strength + strengthPerLevel * (level - 1);
    }

    @Override
    public void apply(EffectContext context, SpellTarget target) {
        LivingEntity caster = context.caster();
        Vec3 direction = direction(caster, target);
        if (direction.lengthSqr() < 1e-8) {
            return;
        }
        caster.setDeltaMovement(direction.normalize().scale(strengthAt(context.spellLevel())).add(0, lift, 0));
        caster.hurtMarked = true;
    }

    private Vec3 direction(LivingEntity caster, SpellTarget target) {
        if (backward) {
            // From the yaw alone: the look itself has no horizontal part left when the caster looks straight down.
            return Vec3.directionFromRotation(0, caster.getYRot()).reverse();
        }
        return target.kind() == SpellTarget.Kind.DIRECTION
                ? target.direction()
                : target.position().subtract(caster.position());
    }
}
