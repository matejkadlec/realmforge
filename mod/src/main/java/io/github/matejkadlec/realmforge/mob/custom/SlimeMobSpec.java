package io.github.matejkadlec.realmforge.mob.custom;

import java.util.Optional;
import net.minecraft.resources.Identifier;

/**
 * What the YAML of a slime ({@code content/mobs/}, archetype {@code slime}, RLM-350) says beyond its entity type, size
 * and attributes. {@code GeneratedMobs} builds one per slime and hands it to {@link SlimeMob}.
 *
 * @param sounds the sounds it makes
 * @param particles the block whose break particles it throws up as it lands and bursts into when it dies
 */
public record SlimeMobSpec(Sounds sounds, Identifier particles) {
    /**
     * The sounds of a slime, by sound event id; vanilla's slime's when empty.
     *
     * @param hurt when it is hurt
     * @param death when the smallest dies
     * @param split when a larger one dies and splits
     * @param jump each jump
     * @param land each landing
     * @param attack each time its touch hurts
     */
    public record Sounds(Optional<Identifier> hurt, Optional<Identifier> death, Optional<Identifier> split,
            Optional<Identifier> jump, Optional<Identifier> land, Optional<Identifier> attack) {
    }
}
