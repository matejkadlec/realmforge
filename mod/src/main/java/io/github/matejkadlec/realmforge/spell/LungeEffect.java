package io.github.matejkadlec.realmforge.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;

/**
 * {@code realmforge:lunge} (RLM-932): a mob rushes along a fixed line, or leaps along it, from where it stands through
 * the ground point its cast was aimed at ({@link LungeLine}). Nothing steers it on the way, so a player who leaves the
 * line that was marked while it cast is missed: unlike {@link ChargeEffect}, which follows its target. {@link Lunges}
 * runs it, for mobs alone; the pipeline lets only {@code npc_only} spells use it.
 *
 * @param speed how fast it moves along the line, in blocks per second
 * @param overshootBlocks how far beyond the aimed point the line ends, in blocks
 * @param liftBlocks 0 for a rush on the ground; else a leap whose top is this high above where it began, in blocks
 * @param contact what it does to each enemy it touches on the way, once per lunge
 * @param landing what it does to each enemy round where it ends
 * @param spares an entity type tag whose entities neither {@code contact} nor {@code landing} acts on (RLM-935: a
 *     pack that leaps at one spot)
 * @param endEffects what it does to the caster itself when it reaches the end of its line
 * @param blockedEffects what it does to the caster instead when a wall stopped it short; {@code endEffects} without it
 */
public record LungeEffect(double speed, double overshootBlocks, double liftBlocks, Optional<Reach> contact,
        Optional<Reach> landing, Optional<TagKey<EntityType<?>>> spares, List<SpellEffect> endEffects,
        Optional<List<SpellEffect>> blockedEffects) implements SpellEffect {
    /** The fastest a lunge goes: 3 blocks a tick. */
    public static final double MAX_SPEED = 60;
    /** The highest a leap goes, in blocks. */
    public static final double MAX_LIFT = 8;

    public static final MapCodec<LungeEffect> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance
            .group(Codec.doubleRange(0, MAX_SPEED).fieldOf("speed").forGetter(LungeEffect::speed),
                    Codec.doubleRange(0, LungeLine.MAX_LENGTH).optionalFieldOf("overshoot_blocks", 0.0)
                            .forGetter(LungeEffect::overshootBlocks),
                    Codec.doubleRange(0, MAX_LIFT).optionalFieldOf("lift_blocks", 0.0)
                            .forGetter(LungeEffect::liftBlocks),
                    Reach.CODEC.optionalFieldOf("contact").forGetter(LungeEffect::contact),
                    Reach.CODEC.optionalFieldOf("landing").forGetter(LungeEffect::landing),
                    TagKey.codec(Registries.ENTITY_TYPE).optionalFieldOf("spares").forGetter(LungeEffect::spares),
                    SpellEffect.CODEC.listOf().optionalFieldOf("end_effects", List.of())
                            .forGetter(LungeEffect::endEffects),
                    SpellEffect.CODEC.listOf().optionalFieldOf("blocked_effects")
                            .forGetter(LungeEffect::blockedEffects))
            .apply(instance, LungeEffect::new));

    public LungeEffect {
        endEffects = List.copyOf(endEffects);
        blockedEffects = blockedEffects.map(List::copyOf);
    }

    /**
     * Whom a lunge reaches and what it does to them.
     *
     * @param radius how near an enemy has to stand, in blocks across the ground, as an area measures it
     *     ({@link SpellArea#reaches})
     * @param effects what each enemy reached takes, in order
     */
    public record Reach(double radius, List<SpellEffect> effects) {
        public static final Codec<Reach> CODEC = RecordCodecBuilder.create(instance -> instance
                .group(Codec.doubleRange(0, AreaEffect.MAX_RADIUS).fieldOf("radius").forGetter(Reach::radius),
                        SpellEffect.CODEC.listOf().fieldOf("effects").forGetter(Reach::effects))
                .apply(instance, Reach::new));

        public Reach {
            effects = List.copyOf(effects);
        }
    }

    /** What the caster itself takes when a wall stops it short. */
    public List<SpellEffect> effectsWhenBlocked() {
        return blockedEffects.orElse(endEffects);
    }

    @Override
    public MapCodec<LungeEffect> codec() {
        return MAP_CODEC;
    }

    @Override
    public void apply(EffectContext context, SpellTarget target) {
        if (context.caster() instanceof Mob mob) {
            Lunges.start(context, mob, target.position(), this);
        }
    }
}
