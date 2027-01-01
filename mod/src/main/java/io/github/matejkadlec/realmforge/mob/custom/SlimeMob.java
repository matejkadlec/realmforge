package io.github.matejkadlec.realmforge.mob.custom;

import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.util.GeckoLibUtil;
import io.github.matejkadlec.realmforge.effect.EffectLooks;
import io.github.matejkadlec.realmforge.effect.StatusEffect;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.attributes.DefaultAttributes;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The archetype {@code slime} (architecture 14.2, RLM-350: the Rubble Slime): vanilla's slime, so it jumps, hurts what
 * it touches, splits into smaller ones that keep its level, and gives XP and coins by its size, in a look, with sounds
 * and with attributes of our own. It is a {@link Slime} and therefore no {@link CustomMob}; {@code GeneratedMobs} lists
 * the slimes apart.
 *
 * <ul>
 *   <li><b>Attributes:</b> the type's are those of the largest slime that spawns, size {@value #LARGEST}; a smaller one
 *   has less health, damage and speed by vanilla's own proportions ({@link #setSize}).</li>
 *   <li><b>Stone, not slime:</b> it lands in its block's break particles, its model's pieces part as it jumps and clap
 *   together as it lands, and when it dies it bursts at once into particles and, larger than the smallest, into
 *   smaller slimes, without falling over.</li>
 * </ul>
 */
public class SlimeMob extends Slime implements GeoEntity {
    /** The largest size that spawns (vanilla's {@code Slime#MAX_NATURAL_SIZE}), which the type's attributes are for. */
    public static final int LARGEST = MAX_NATURAL_SIZE;
    private static final RawAnimation JUMP = RawAnimation.begin().thenPlayAndHold("move.jump");
    private static final RawAnimation LAND = RawAnimation.begin().thenPlay("move.land").thenLoop("misc.idle");

    private final SlimeMobSpec spec;
    private final AnimatableInstanceCache animations = GeckoLibUtil.createInstanceCache(this);

    public SlimeMob(EntityType<? extends SlimeMob> type, Level level, SlimeMobSpec spec) {
        super(type, level);
        this.spec = spec;
        // Created at size 1 with the largest's attributes.
        setSize(getSize(), true);
    }

    public SlimeMobSpec spec() {
        return spec;
    }

    /** Vanilla's sizes, with the attributes in proportion to the largest's as vanilla's are to its largest slime's. */
    @Override
    public void setSize(int size, boolean updateHealth) {
        super.setSize(size, false);
        double share = getSize() / (double) LARGEST;
        scale(Attributes.MAX_HEALTH, share * share);
        scale(Attributes.ATTACK_DAMAGE, share);
        scale(Attributes.MOVEMENT_SPEED, (0.2 + 0.1 * getSize()) / (0.2 + 0.1 * LARGEST));
        if (updateHealth) {
            setHealth(getMaxHealth());
        }
    }

    private void scale(Holder<Attribute> attribute, double share) {
        getAttribute(attribute).setBaseValue(DefaultAttributes.getSupplier(getType()).getBaseValue(attribute) * share);
    }

    private BlockState block() {
        return BuiltInRegistries.BLOCK.getValue(spec.particles()).defaultBlockState();
    }

    @Override
    protected ParticleOptions getParticleType() {
        return new BlockParticleOption(ParticleTypes.BLOCK, block());
    }

    /** Vanilla's touch, which names its attack sound itself, with ours. */
    @Override
    protected void dealDamage(LivingEntity target) {
        if (level() instanceof ServerLevel level && isAlive() && isWithinMeleeAttackRange(target)
                && hasLineOfSight(target)) {
            DamageSource source = damageSources().mobAttack(this);
            if (target.hurtServer(level, source, getAttackDamage())) {
                SoundEvent attack = StoneBody.sound(spec.sounds().attack(), null);
                if (attack != null) {
                    playSound(attack, 1.0F, getVoicePitch());
                }
                EnchantmentHelper.doPostAttackEffects(level, target, source);
            }
        }
    }

    @Override
    public void die(DamageSource source) {
        boolean wasDead = dead;
        super.die(source);
        if (!wasDead && dead && level() instanceof ServerLevel level) {
            StoneBody.burst(level, this, block());
        }
    }

    /** Gone at once, as every mob of ours that breaks apart; {@code Slime#remove} then puts the smaller ones there. */
    @Override
    protected void tickDeath() {
        deathTime++;
        if (!level().isClientSide() && !isRemoved()) {
            remove(RemovalReason.KILLED);
        }
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return StoneBody.sound(spec.sounds().hurt(), super.getHurtSound(source));
    }

    @Override
    protected SoundEvent getDeathSound() {
        return StoneBody.sound(isTiny() ? spec.sounds().death() : spec.sounds().split(), super.getDeathSound());
    }

    @Override
    protected SoundEvent getJumpSound() {
        return StoneBody.sound(spec.sounds().jump(), super.getJumpSound());
    }

    /** What vanilla plays as its slime lands. */
    @Override
    protected SoundEvent getSquishSound() {
        return StoneBody.sound(spec.sounds().land(), super.getSquishSound());
    }

    /** The smaller the stone, the higher it sounds. */
    @Override
    public float getVoicePitch() {
        return super.getVoicePitch() * (1.25F - 0.1F * Math.min(getSize(), LARGEST));
    }

    /** As {@link CustomMob#isFullyFrozen}: a slime drawn in ice shivers on clients, and the ice never hurts it. */
    @Override
    public boolean isFullyFrozen() {
        return super.isFullyFrozen() || level().isClientSide() && EffectLooks.has(this, StatusEffect.Look.ICE);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<SlimeMob>("Pieces",
                test -> test.setAndContinue(test.animatable().onGround() ? LAND : JUMP)));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return animations;
    }
}
