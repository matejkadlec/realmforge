package io.github.matejkadlec.realmforge.mixin;

import io.github.matejkadlec.realmforge.world.NetherPortals;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.InsideBlockEffectApplier;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.NetherPortalBlock;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * A Nether portal that already stands in an old world lets nothing through ({@code world/NetherPortals}, architecture
 * 15.1, RLM-773): what stands in it never starts the trip, so a player gets no countdown and no purple overlay (the
 * client runs this too). NeoForge's {@code EntityTravelToDimensionEvent} comes too late: by then vanilla has loaded the
 * other dimension and built an exit portal there, hence a mixin (architecture 19.3). Tested by the QA mod's
 * {@code NetherPortalGameTests}.
 */
@Mixin(NetherPortalBlock.class)
public abstract class NetherPortalBlockMixin {
    @Inject(method = "entityInside", at = @At("HEAD"), cancellable = true)
    private void realmforge$letNothingThrough(BlockState state, Level level, BlockPos pos, Entity entity,
            InsideBlockEffectApplier effectApplier, boolean isPrecise, CallbackInfo callback) {
        NetherPortals.onEntityInside(entity);
        callback.cancel();
    }
}
