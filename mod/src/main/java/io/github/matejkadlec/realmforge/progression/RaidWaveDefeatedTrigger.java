package io.github.matejkadlec.realmforge.progression;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import net.minecraft.advancements.criterion.ContextAwarePredicate;
import net.minecraft.advancements.criterion.EntityPredicate;
import net.minecraft.advancements.criterion.MinMaxBounds;
import net.minecraft.advancements.criterion.SimpleCriterionTrigger;
import net.minecraft.server.level.ServerPlayer;

/**
 * The criteria trigger {@code realmforge:raid_wave_defeated} (architecture 16, RLM-717): fires for the heroes of a raid
 * and the players near its center when a wave is defeated ({@link RaidWaves}). A criterion names the waves it accepts,
 * {@code "wave": {"min": 3}} for "the third wave or a later one".
 *
 * <pre>{@code "criteria": {"done": {"trigger": "realmforge:raid_wave_defeated", "conditions": {"wave": {"min": 3}}}}}</pre>
 */
public final class RaidWaveDefeatedTrigger extends SimpleCriterionTrigger<RaidWaveDefeatedTrigger.TriggerInstance> {
    @Override
    public Codec<TriggerInstance> codec() {
        return TriggerInstance.CODEC;
    }

    /** Tells the player's advancements that they helped defeat wave {@code wave} of a raid. */
    public void trigger(ServerPlayer player, int wave) {
        trigger(player, instance -> instance.matches(wave));
    }

    /**
     * One criterion's conditions: optionally which players count, and the waves it accepts (any when left out).
     *
     * @param player the players it applies to, every player when empty
     * @param wave the waves it accepts
     */
    public record TriggerInstance(Optional<ContextAwarePredicate> player, MinMaxBounds.Ints wave)
            implements SimpleCriterionTrigger.SimpleInstance {
        public static final Codec<TriggerInstance> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                        EntityPredicate.ADVANCEMENT_CODEC.optionalFieldOf("player").forGetter(TriggerInstance::player),
                        MinMaxBounds.Ints.CODEC.optionalFieldOf("wave", MinMaxBounds.Ints.ANY)
                                .forGetter(TriggerInstance::wave))
                .apply(instance, TriggerInstance::new));

        public boolean matches(int defeated) {
            return wave.matches(defeated);
        }
    }
}
