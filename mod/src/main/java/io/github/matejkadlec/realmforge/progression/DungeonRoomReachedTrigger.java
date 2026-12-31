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
 * The criteria trigger {@code realmforge:dungeon_room_reached} (architecture 16, RLM-713): fires for a party member who
 * stands in a room of their run, checked once a second, with the run's dungeon type and the room's role
 * ({@code dungeon/plan/RoomRole}'s name, a string here: {@code progression} knows nothing of dungeons). A criterion
 * names the dungeon type and the role it accepts, any when left out.
 *
 * <pre>{@code "criteria": {"done": {"trigger": "realmforge:dungeon_room_reached",
 *         "conditions": {"dungeon": "realmforge:test_dungeon", "role": "treasure"}}}}</pre>
 */
public final class DungeonRoomReachedTrigger
        extends SimpleCriterionTrigger<DungeonRoomReachedTrigger.TriggerInstance> {
    @Override
    public Codec<TriggerInstance> codec() {
        return TriggerInstance.CODEC;
    }

    /** Tells the player's advancements that they stand in a room of {@code role} in a run of {@code dungeon}. */
    public void trigger(ServerPlayer player, Identifier dungeon, String role) {
        trigger(player, instance -> instance.matches(dungeon, role));
    }

    /**
     * One criterion's conditions: optionally which players count, and the dungeon type and the room role it accepts.
     *
     * @param player the players it applies to, every player when empty
     * @param dungeon the dungeon type, an id of {@code realmforge:dungeon_type}; any when empty
     * @param role the room's role, as in {@code treasure}; any when empty
     */
    public record TriggerInstance(Optional<ContextAwarePredicate> player, Optional<Identifier> dungeon,
            Optional<String> role) implements SimpleCriterionTrigger.SimpleInstance {
        public static final Codec<TriggerInstance> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                        EntityPredicate.ADVANCEMENT_CODEC.optionalFieldOf("player").forGetter(TriggerInstance::player),
                        Identifier.CODEC.optionalFieldOf("dungeon").forGetter(TriggerInstance::dungeon),
                        Codec.STRING.optionalFieldOf("role").forGetter(TriggerInstance::role))
                .apply(instance, TriggerInstance::new));

        public boolean matches(Identifier reachedDungeon, String reachedRole) {
            return (dungeon.isEmpty() || dungeon.get().equals(reachedDungeon))
                    && (role.isEmpty() || role.get().equals(reachedRole));
        }
    }
}
