package io.github.matejkadlec.realmforge.boss;

import io.github.matejkadlec.realmforge.mob.custom.CastHoldGoal;
import java.util.EnumSet;

/**
 * A boss stands while it casts, always facing its target, and while it changes phase (architecture 14.3). It takes the
 * movement and look from its fighting goal (vanilla's melee, or {@link BossRangedGoal}), so a boss never hits in melee
 * during a cast. Unlike other mobs' hold it takes the jump as well, so in water, where a boss floats, it does not hold.
 */
final class BossHoldGoal extends CastHoldGoal {
    private final BossMob boss;

    BossHoldGoal(BossMob boss) {
        super(boss);
        this.boss = boss;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
    }

    @Override
    public boolean canUse() {
        return boss.changingPhase() || super.canUse();
    }

    /** A ground spell's ring already marks its spot, so a boss keeps its eyes on its target. */
    @Override
    protected void face() {
        faceTarget();
    }
}
