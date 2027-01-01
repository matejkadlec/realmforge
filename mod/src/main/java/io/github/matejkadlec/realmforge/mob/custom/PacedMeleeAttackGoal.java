package io.github.matejkadlec.realmforge.mob.custom;

import io.github.matejkadlec.realmforge.effect.AttackPace;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;

/**
 * Vanilla's melee attack (it walks to its target and hits it once in reach and in sight), at a pace of its own: a hit
 * every {@code intervalTicks} instead of vanilla's 20 ({@code melee.attack_interval_seconds}). Vanilla keeps its
 * cooldown private and clears it whenever the goal starts again, so this goal keeps its own by game time.
 *
 * <p>Vanilla's goal also stops as soon as the mob stands at its target (its path is done) and may start again only 20
 * ticks after its last try, so a mob at a target that stands still could hit only every 20, 40 or 60 ticks: an
 * interval of 25 or 30 ticks came out as 40 (RLM-921). This goal goes on while its target is in reach and in sight.
 *
 * <p>An effect that gives attack speed (Rallied) shortens the interval ({@link AttackPace}, RLM-827).
 *
 * <p>A mob with abilities hits nothing while it casts one, nor within an interval after it ({@link MeleeMob#mayHit}).
 * Its cast begins after the goals ran, so this goal may be ticked once more before {@link CastHoldGoal} takes over; it
 * does nothing then, or vanilla's could order one more step (RLM-1009).
 */
final class PacedMeleeAttackGoal extends MeleeAttackGoal {
    private final MeleeMob melee;
    private final int intervalTicks;
    /** The game time of its next hit at the earliest. */
    private long nextAttack;

    PacedMeleeAttackGoal(MeleeMob mob, int intervalTicks) {
        super(mob, 1.0, false);
        melee = mob;
        this.intervalTicks = intervalTicks;
    }

    @Override
    public void tick() {
        if (!melee.castsAbility()) {
            super.tick();
        }
    }

    @Override
    public boolean canContinueToUse() {
        return super.canContinueToUse() || standsAtItsTarget();
    }

    /** Whether the target it could go on fighting, never a player in creative or spectator, is in reach and in sight. */
    private boolean standsAtItsTarget() {
        LivingEntity target = mob.getTarget();
        return target != null && target.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(target)
                && mob.isWithinMeleeAttackRange(target) && mob.getSensing().hasLineOfSight(target);
    }

    @Override
    protected void resetAttackCooldown() {
        super.resetAttackCooldown();
        nextAttack = mob.level().getGameTime() + AttackPace.ticks(mob, intervalTicks);
    }

    @Override
    protected boolean isTimeToAttack() {
        return mob.level().getGameTime() >= nextAttack && melee.mayHit();
    }

    @Override
    protected int getTicksUntilNextAttack() {
        return (int) Math.max(0, nextAttack - mob.level().getGameTime());
    }

    @Override
    protected int getAttackInterval() {
        return intervalTicks;
    }
}
