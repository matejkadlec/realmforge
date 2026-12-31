package io.github.matejkadlec.realmforge.mob.custom;

import io.github.matejkadlec.realmforge.mob.ai.KiteRules;
import io.github.matejkadlec.realmforge.spell.Spell;
import java.util.List;
import java.util.Optional;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;

/**
 * What a custom mob's YAML says beyond its entity type, size and attributes (architecture 14.2,
 * {@code content/mobs/}): how it idles, hits and sounds, how it breaks apart, its variants and, for a caster, its
 * spells and kiting. {@code GeneratedMobs} builds one per mob and hands it to the archetype's constructor.
 *
 * @param idle what it does while it has no target
 * @param sounds the sounds it makes
 * @param deathParticles the block whose break particles it bursts into when it dies, its body gone at once; empty
 *                       for vanilla's death (it falls over and vanishes in smoke)
 * @param melee how a melee mob hits; vanilla's defaults for every other archetype
 * @param ranged how a boss that fights from a distance keeps it (RLM-821); empty for every other mob
 * @param spells a caster's spells, most important first; empty for every other archetype
 * @param kiting a caster's step between two casts; empty when it stands where it cast
 * @param variants its kinds, one rolled when it spawns; empty for a mob of one kind
 * @param enrage the effect it gives itself once when its health falls low (RLM-754); empty for none
 * @param hands where its raised hands are while it casts, from its model: a projectile its spell forms grows there
 */
public record CustomMobSpec(Idle idle, Sounds sounds, Optional<Identifier> deathParticles, Melee melee,
        Optional<Ranged> ranged, List<ResourceKey<Spell>> spells, Optional<KiteRules> kiting,
        List<Variant> variants, Optional<Enrage> enrage, Hands hands) {
    /** What a custom mob does while it has no target. */
    public enum Idle {
        /** Wanders around, as vanilla's mobs do, at the Zombified Piglin's speed ({@code mob/ai/Wandering}). */
        STROLL,
        /** Stands at the spot where it first stood on the ground, and walks back to it once it loses its target. */
        GUARD
    }

    /**
     * The sounds of a custom mob, by sound event id.
     *
     * @param ambient now and then while it lives; vanilla's none when empty
     * @param hurt when it is hurt; vanilla's for hostile mobs when empty
     * @param death when it dies; vanilla's for hostile mobs when empty
     * @param step each step; the block's own when empty, unless {@code silentSteps}
     * @param silentSteps whether it walks without a sound
     * @param attack each melee attack, as it swings (RLM-621); none when empty
     */
    public record Sounds(Optional<Identifier> ambient, Optional<Identifier> hurt, Optional<Identifier> death,
            Optional<Identifier> step, boolean silentSteps, Optional<Identifier> attack) {
    }

    /**
     * How a melee mob hits.
     *
     * @param attackIntervalTicks the ticks between two of its hits; vanilla's monsters hit every 20
     * @param knockUpBlocks how high each hit throws its target, in blocks; 0 for vanilla's knockback alone
     */
    public record Melee(int attackIntervalTicks, double knockUpBlocks) {
        /** Vanilla's melee monsters: a hit a second, no throw. */
        public static final Melee VANILLA = new Melee(20, 0);
    }

    /**
     * How a boss that fights from a distance keeps it (RLM-821, {@code boss/BossRangedGoal}): it never hits in melee.
     *
     * @param reachBlocks how near its target it stands and casts, in blocks; farther away, it walks towards it
     */
    public record Ranged(double reachBlocks) {
    }

    /**
     * One kind of a mob, rolled when it spawns and kept for its life: its texture
     * ({@code textures/entity/<mob>_<id>.png}) and its loot table ({@code realmforge:entities/<mob>/<id>}).
     *
     * @param id the variant's id, e.g. {@code sapphire}
     * @param weight how likely it is against the other variants
     */
    public record Variant(String id, int weight) {
    }

    /**
     * An effect a mob gives itself once in its life, until it dies (RLM-754: the Hewn Sentinel's Enraged).
     *
     * @param effect the status effect's id
     * @param belowHealth the share of its max health below which it gets it, a fraction
     * @param level the effect's level, 1 for the first
     */
    public record Enrage(Identifier effect, double belowHealth, int level) {
        /** One from the generated registration. */
        public static Enrage of(String effect, double belowHealth, int level) {
            return new Enrage(Identifier.parse(effect), belowHealth, level);
        }
    }

    /**
     * Where a mob's hands are while it casts with its arms raised, at the end of its arms (generate/mobs.py works it
     * out from the model), facing south: a projectile its spell forms grows there ({@code spell/SpellVisuals}).
     *
     * @param ahead blocks in front of its middle
     * @param up blocks above its feet
     */
    public record Hands(double ahead, double up) {
    }

    public CustomMobSpec {
        spells = List.copyOf(spells);
        variants = List.copyOf(variants);
    }

    /** An id from the generated registration, e.g. {@code realmforge:entity.hewn_sentinel.hurt}. */
    public static Optional<Identifier> id(String id) {
        return Optional.of(Identifier.parse(id));
    }
}
