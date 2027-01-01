package io.github.matejkadlec.realmforge.mob.custom;

import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.object.PlayState;
import com.geckolib.constant.DefaultAnimations;
import io.github.matejkadlec.realmforge.mob.ai.KnockUp;
import io.github.matejkadlec.realmforge.spell.CastEndedEvent;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * The melee archetype (architecture 14.2, {@code archetype: melee}): it walks up to its target and hits it with its
 * attack damage, as vanilla's melee monsters do, at its own pace ({@link PacedMeleeAttackGoal}). Each attack plays the
 * model's {@code attack.swing} animation to its end, a triggered animation: vanilla's arm swing lasts only 6 ticks, and
 * a stone golem raises and drops its arms slower than that (Matěj's playtest, 2026-10-24). With
 * {@code knock_up_blocks}, each hit throws its target that high on top of vanilla's push back (less the target's
 * knockback resistance).
 *
 * <p><b>Abilities</b> ({@code melee.abilities}, RLM-931): between its hits it casts spells, as a boss does. Every few
 * ticks, with a target it sees, it casts the first one that is off its cooldowns and whose range window its target
 * stands in, measured across the ground ({@link MobAbilities}). While a cast runs it stands, faces what it aims at
 * ({@link CastHoldGoal}) and hits nothing, and its next hit comes one attack interval after the cast's end at the
 * earliest; a lunge the cast began (RLM-932) counts as part of it. A stun ends the cast, and a stunned mob's AI does not
 * run, so it casts nothing. A boss ({@code boss/BossMob}) is a melee mob without these: its abilities are its phases'.
 */
public class MeleeMob extends CustomMob {
    private static final String ATTACK_CONTROLLER = "Attack";
    private static final String SWING = "swing";

    /** When each ability may be cast again, in game time; its own cooldown, beside the spell's. */
    private final Map<ResourceKey<Spell>, Long> abilityReady = new HashMap<>();
    private int castDelay;
    /** The game time of its first hit after its last ability at the earliest; 0 for a mob without abilities. */
    private long hitsAgain;

    public MeleeMob(EntityType<? extends MeleeMob> type, Level level, CustomMobSpec spec) {
        super(type, level, spec);
    }

    @Override
    protected void addFightGoals() {
        if (hasAbilities()) {
            goalSelector.addGoal(1, new CastHoldGoal(this));
        }
        goalSelector.addGoal(2, new PacedMeleeAttackGoal(this, spec().melee().attackIntervalTicks()));
    }

    private boolean hasAbilities() {
        return !spec().melee().abilities().isEmpty();
    }

    /** Whether its abilities let it hit in melee now: none is being cast, and the last one ended an interval ago. */
    boolean mayHit() {
        return !castsAbility() && level().getGameTime() >= hitsAgain;
    }

    /** Whether it casts one of its abilities now; never for a boss, whose spells are its phases'. */
    boolean castsAbility() {
        return hasAbilities() && Spells.currentCast(this).isPresent();
    }

    /** {@code CastEndedEvent}: a melee mob's ability ended, finished or not (registered by {@code MobFeature}). */
    public static void onCastEnded(CastEndedEvent event) {
        if (event.getCaster() instanceof MeleeMob mob && mob.hasAbilities()) {
            mob.holdHits();
        }
    }

    /** A lunge its cast began holds its hits as the cast does, until it ends. */
    @Override
    public void aiStep() {
        if (!level().isClientSide() && hasAbilities() && isLunging()) {
            holdHits();
        }
        super.aiStep();
    }

    /** Its next hit comes one attack interval from now at the earliest. */
    private void holdHits() {
        hitsAgain = level().getGameTime() + spec().melee().attackIntervalTicks();
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        LivingEntity target = getTarget();
        if (!hasAbilities() || target == null || !target.isAlive() || Spells.currentCast(this).isPresent()
                || --castDelay > 0) {
            return;
        }
        castDelay = MobAbilities.CAST_INTERVAL;
        if (getSensing().hasLineOfSight(target)) {
            castAbility(level.getGameTime(), target);
        }
    }

    /** Casts the first ability that is ready, whose range window holds {@code target} and that the engine lets it cast. */
    private void castAbility(long now, LivingEntity target) {
        double distance = target.position().subtract(position()).horizontalDistance();
        for (CustomMobSpec.Ability ability : spec().melee().abilities()) {
            if (abilityReady.getOrDefault(ability.spell(), 0L) <= now && distance >= ability.minRange()
                    && distance <= ability.maxRange() && MobAbilities.cast(this, ability.spell(), target)) {
                abilityReady.put(ability.spell(), now + ability.cooldownTicks());
                getNavigation().stop();
                // The step its navigation ordered earlier in this tick, which it would still take.
                getMoveControl().setWait();
                // An instant spell is over at once, without a CastEndedEvent.
                holdHits();
                return;
            }
        }
    }

    @Override
    public boolean doHurtTarget(ServerLevel level, Entity target) {
        boolean hit = super.doHurtTarget(level, target);
        double knockUp = spec().melee().knockUpBlocks();
        if (hit && knockUp > 0 && target instanceof LivingEntity living && living.isAlive()) {
            double resisted = knockUp * (1 - living.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
            if (resisted > 0) {
                Vec3 motion = living.getDeltaMovement();
                living.setDeltaMovement(motion.x, KnockUp.velocity(resisted), motion.z);
                // A player moves on its client: the server sends it the new motion.
                living.hurtMarked = true;
            }
        }
        return hit;
    }

    /**
     * Every attack swings its arms (MeleeAttackGoal swings before it hits): clients play the whole animation, and
     * everyone near hears its attack sound, if it has one (RLM-621).
     */
    @Override
    public void swing(InteractionHand hand, boolean sendToSwingingEntity) {
        super.swing(hand, sendToSwingingEntity);
        if (level() instanceof ServerLevel) {
            triggerAnim(ATTACK_CONTROLLER, SWING);
            spec().sounds().attack().map(BuiltInRegistries.SOUND_EVENT::getValue)
                    .ifPresent(sound -> playSound(sound, 1.0F, getVoicePitch()));
        }
    }

    @Override
    protected void addActionControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<MeleeMob>(ATTACK_CONTROLLER, test -> PlayState.STOP)
                .triggerableAnim(SWING, DefaultAnimations.ATTACK_SWING));
    }
}
