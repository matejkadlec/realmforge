package io.github.matejkadlec.realmforge.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import io.github.matejkadlec.realmforge.effect.AttackPace;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.RangedCrossbowAttackGoal;
import org.objectweb.asm.Opcodes;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Makes a mob load and aim its crossbow as fast as our status effects say ({@link AttackPace}; Rallied on a pillager,
 * RLM-827): vanilla draws it for the crossbow's charge time and then waits 20 to 39 ticks. No event comes between them
 * (architecture 19.3). Tested by the QA mod's {@code IllusionerGameTests}.
 */
@Mixin(RangedCrossbowAttackGoal.class)
public abstract class RangedCrossbowAttackGoalMixin {
    @Shadow
    @Final
    private Mob mob;

    @ModifyExpressionValue(method = "tick", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/item/CrossbowItem;getChargeDuration(Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/entity/LivingEntity;)I"))
    private int realmforge$paceDrawing(int ticks) {
        return AttackPace.ticks(mob, ticks);
    }

    /** The first write of the delay in a tick sets it; the second counts it down. */
    @WrapOperation(method = "tick", at = @At(value = "FIELD", opcode = Opcodes.PUTFIELD, ordinal = 0,
            target = "Lnet/minecraft/world/entity/ai/goal/RangedCrossbowAttackGoal;attackDelay:I"))
    private void realmforge$paceAiming(RangedCrossbowAttackGoal<?> goal, int ticks, Operation<Void> set) {
        set.call(goal, AttackPace.ticks(mob, ticks));
    }
}
