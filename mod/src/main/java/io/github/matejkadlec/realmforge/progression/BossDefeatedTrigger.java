package io.github.matejkadlec.realmforge.progression;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import net.minecraft.advancements.criterion.ContextAwarePredicate;
import net.minecraft.advancements.criterion.EntityPredicate;
import net.minecraft.advancements.criterion.SimpleCriterionTrigger;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;

/**
 * The criteria trigger {@code realmforge:boss_defeated} (architecture 16, RLM-713): fires when a boss dies, for every
 * player online who damaged it since its last reset and every player inside its arena at that moment, with the boss's
 * entry in {@code realmforge:boss}. A criterion names the boss it accepts, any when left out.
 *
 * <pre>{@code "criteria": {"done": {"trigger": "realmforge:boss_defeated",
 *         "conditions": {"boss": "realmforge:astone"}}}}</pre>
 */
public final class BossDefeatedTrigger extends SimpleCriterionTrigger<BossDefeatedTrigger.TriggerInstance> {
    @Override
    public Codec<TriggerInstance> codec() {
        return TriggerInstance.CODEC;
    }

    /** Tells the player's advancements that they defeated {@code boss}. */
    public void trigger(ServerPlayer player, Identifier boss) {
        trigger(player, instance -> instance.matches(boss));
    }

    /**
     * One criterion's conditions: optionally which players count, and the boss it accepts.
     *
     * @param player the players it applies to, every player when empty
     * @param boss the boss, an id of {@code realmforge:boss}; any when empty
     */
    public record TriggerInstance(Optional<ContextAwarePredicate> player, Optional<Identifier> boss)
            implements SimpleCriterionTrigger.SimpleInstance {
        public static final Codec<TriggerInstance> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                        EntityPredicate.ADVANCEMENT_CODEC.optionalFieldOf("player").forGetter(TriggerInstance::player),
                        Identifier.CODEC.optionalFieldOf("boss").forGetter(TriggerInstance::boss))
                .apply(instance, TriggerInstance::new));

        public boolean matches(Identifier defeated) {
            return boss.isEmpty() || boss.get().equals(defeated);
        }
    }
}
