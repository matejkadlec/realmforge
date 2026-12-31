package io.github.matejkadlec.realmforge.boss;

import io.github.matejkadlec.realmforge.mob.ai.Facing;
import io.github.matejkadlec.realmforge.mob.custom.CasterTactics;
import io.github.matejkadlec.realmforge.spell.Targets;
import java.util.EnumSet;
import javax.annotation.Nullable;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.pathfinder.Path;

/**
 * How a ranged boss moves between its casts (RLM-821, architecture 14.3), in place of the melee goal: it stands and
 * faces its target while it sees it within its reach, and walks towards one out of sight or farther away until it is
 * well in reach again, as a caster does ({@link CasterTactics}). It never hits in melee, takes no kiting steps, and
 * walks only as far as its path stays inside its arena. {@link BossMob} casts its abilities whatever this goal does, and
 * {@link BossHoldGoal} takes over while a cast runs.
 */
final class BossRangedGoal extends Goal {
    /** How often, in ticks, it finds a new path to its target while it closes in. */
    private static final int REPATH_INTERVAL = 10;
    private static final double SPEED = 1.0;

    private final BossMob boss;
    private final double reach;
    private int repathDelay;
    private boolean closingIn;

    BossRangedGoal(BossMob boss, double reach) {
        this.boss = boss;
        this.reach = reach;
        setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = boss.getTarget();
        return target != null && target.isAlive();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        closingIn = false;
    }

    @Override
    public void stop() {
        boss.getNavigation().stop();
    }

    @Override
    public void tick() {
        LivingEntity target = boss.getTarget();
        if (target == null) {
            return;
        }
        CasterTactics.Move move = CasterTactics.move(Targets.distance(boss, target), reach,
                boss.getSensing().hasLineOfSight(target), closingIn);
        if (move == CasterTactics.Move.HOLD) {
            closingIn = false;
            boss.getNavigation().stop();
            Facing.face(boss, target);
            return;
        }
        if (!closingIn) {
            closingIn = true;
            repathDelay = 0;
        }
        boss.getLookControl().setLookAt(target, 30.0F, 30.0F);
        if (--repathDelay <= 0) {
            repathDelay = REPATH_INTERVAL;
            Path path = boss.getNavigation().createPath(target, 1);
            cutAtArenaEdge(path);
            boss.getNavigation().moveTo(path, SPEED);
        } else {
            // Vanilla finds the path anew by itself when a block near it changes.
            cutAtArenaEdge(boss.getNavigation().getPath());
        }
    }

    /**
     * Ends {@code path} before its first spot outside the arena. An arena is a ball, so the way between two spots inside
     * it lies inside too. The block it stands in may have its middle outside: it leaves that one out and walks on.
     */
    private void cutAtArenaEdge(@Nullable Path path) {
        if (path == null || path.isDone()) {
            return;
        }
        if (path.getNextNodeIndex() == 0 && !boss.holds(path.getEntityPosAtNode(boss, 0))) {
            path.setNextNodeIndex(1);
        }
        for (int node = path.getNextNodeIndex(); node < path.getNodeCount(); node++) {
            if (!boss.holds(path.getEntityPosAtNode(boss, node))) {
                path.truncateNodes(node);
                return;
            }
        }
    }
}
