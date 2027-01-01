package io.github.matejkadlec.realmforge.mixin;

import io.github.matejkadlec.realmforge.effect.AttackPace;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;

/**
 * Makes a mob's melee as fast as our status effects say ({@link AttackPace}; Rallied on a vindicator, RLM-827): vanilla
 * waits a fixed 20 ticks between two hits, and as many before the goal starts again, which is what paces a mob at a
 * target that stands still. No event comes between them (architecture 19.3). Tested by the QA mod's {@code
 * IllusionerGameTests}.
 */
@Mixin(MeleeAttackGoal.class)
public abstract class MeleeAttackGoalMixin {
    @Shadow
    @Final
    protected PathfinderMob mob;

    @ModifyConstant(method = "resetAttackCooldown", constant = @Constant(intValue = 20))
    private int realmforge$paceHits(int ticks) {
        return AttackPace.ticks(mob, ticks);
    }

    @ModifyConstant(method = "canUse", constant = @Constant(longValue = 20))
    private long realmforge$paceStarts(long ticks) {
        return AttackPace.ticks(mob, (int) ticks);
    }
}
