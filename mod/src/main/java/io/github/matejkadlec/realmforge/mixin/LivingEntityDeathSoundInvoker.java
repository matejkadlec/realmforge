package io.github.matejkadlec.realmforge.mixin;

import javax.annotation.Nullable;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

/**
 * Lets {@code spell/Decoys} play the death sound of a decoy that bursts without dying (RLM-822, architecture 11.3), of
 * any mob. The method is protected, and no event or API reaches it (architecture 19.3); an access transformer would
 * make every subclass that overrides it, ours and other mods', fail to compile. Tested by the QA mod's
 * {@code DecoyGameTests}.
 */
@Mixin(LivingEntity.class)
public interface LivingEntityDeathSoundInvoker {
    @Invoker("getDeathSound")
    @Nullable
    SoundEvent realmforge$getDeathSound();
}
