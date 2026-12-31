package io.github.matejkadlec.realmforge.mixin;

import io.github.matejkadlec.realmforge.effect.Hindrances;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Keeps a player from sprinting under a status effect with {@code no_sprint} (Weight of Stone, {@code
 * effect/Hindrances}, architecture 11.4, RLM-754), as vanilla's Blindness does: the client's player neither starts nor
 * keeps a sprint while {@link Player#isMobilityRestricted}, which asks only for Blindness. The client decides when its
 * player sprints, and neither vanilla nor NeoForge has an event or an attribute for it, hence a mixin (architecture
 * 19.3). Tested by the QA mod's {@code HindranceGameTests}.
 */
@Mixin(Player.class)
public abstract class PlayerSprintMixin {
    @Inject(method = "isMobilityRestricted", at = @At("RETURN"), cancellable = true)
    private void realmforge$restrictedByEffects(CallbackInfoReturnable<Boolean> callback) {
        if (!callback.getReturnValueZ() && Hindrances.cannotSprint((Player) (Object) this)) {
            callback.setReturnValue(true);
        }
    }
}
