package io.github.matejkadlec.realmforge.mixin;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import io.github.matejkadlec.realmforge.effect.AttackPace;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Makes a mob draw its crossbow as fast as our status effects say ({@link AttackPace}; Rallied on a pillager, RLM-827).
 * The draw time is changed here and not in the mob's goal: the item loads its projectile only once its own draw time is
 * over, so a goal that let go earlier would shoot an empty crossbow. A player's draw time stays. Tested by the QA mod's
 * {@code IllusionerGameTests}.
 */
@Mixin(CrossbowItem.class)
public abstract class CrossbowItemMixin {
    @ModifyReturnValue(method = "getChargeDuration", at = @At("RETURN"))
    private static int realmforge$paceDrawing(int ticks, ItemStack crossbow, LivingEntity user) {
        return user instanceof Mob mob ? AttackPace.ticks(mob, ticks) : ticks;
    }
}
