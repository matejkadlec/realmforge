package io.github.matejkadlec.realmforge.mob.custom;

import io.github.matejkadlec.realmforge.mob.ai.Facing;
import io.github.matejkadlec.realmforge.spell.SpellTarget;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.EnumSet;
import java.util.Optional;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;

/**
 * A mob that fights between its casts stands while it casts and faces what the cast aims at: the spot of a ground
 * spell, which never follows its target, or else its target (architecture 14.2). It takes the movement and look from
 * its fighting goal, and never the jump, which {@code FloatGoal} holds in water: a goal that asked for it too could not
 * start there, and the mob would walk through its cast (RLM-1009). A boss holds with its own
 * ({@code boss/BossHoldGoal}).
 */
public class CastHoldGoal extends Goal {
    private final CustomMob mob;

    public CastHoldGoal(CustomMob mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        return Spells.currentCast(mob).isPresent();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        mob.getNavigation().stop();
    }

    @Override
    public void tick() {
        mob.getNavigation().stop();
        face();
    }

    /** Turns the mob to what its cast aims at. */
    protected void face() {
        Optional<SpellTarget> spot = Spells.currentCastTarget(mob)
                .filter(target -> target.kind() == SpellTarget.Kind.POINT);
        if (spot.isPresent()) {
            Facing.face(mob, spot.get().position());
        } else {
            faceTarget();
        }
    }

    /** Turns the mob to its target where it stands now, while that lives. */
    protected final void faceTarget() {
        LivingEntity target = mob.getTarget();
        if (target != null && target.isAlive()) {
            Facing.face(mob, target);
        }
    }
}
