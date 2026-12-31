package io.github.matejkadlec.realmforge.progression;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import net.minecraft.advancements.criterion.ContextAwarePredicate;
import net.minecraft.advancements.criterion.EntityPredicate;
import net.minecraft.advancements.criterion.SimpleCriterionTrigger;
import net.minecraft.server.level.ServerPlayer;

/**
 * The criteria trigger {@code realmforge:portal_frame_built} (architecture 16, RLM-713): fires for the player who places
 * the block that completes a realm portal's frame with a free opening, and for a player who lights a portal, so a frame
 * that stood before counts once they open it. The frame a trip builds has no builder and fires nothing.
 *
 * <pre>{@code "criteria": {"done": {"trigger": "realmforge:portal_frame_built"}}}</pre>
 */
public final class PortalFrameBuiltTrigger extends SimpleCriterionTrigger<PortalFrameBuiltTrigger.TriggerInstance> {
    @Override
    public Codec<TriggerInstance> codec() {
        return TriggerInstance.CODEC;
    }

    /** Tells the player's advancements that they raised a frame. */
    public void trigger(ServerPlayer player) {
        trigger(player, instance -> true);
    }

    /**
     * One criterion's conditions: optionally which players count.
     *
     * @param player the players it applies to, every player when empty
     */
    public record TriggerInstance(Optional<ContextAwarePredicate> player)
            implements SimpleCriterionTrigger.SimpleInstance {
        public static final Codec<TriggerInstance> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                        EntityPredicate.ADVANCEMENT_CODEC.optionalFieldOf("player").forGetter(TriggerInstance::player))
                .apply(instance, TriggerInstance::new));
    }
}
