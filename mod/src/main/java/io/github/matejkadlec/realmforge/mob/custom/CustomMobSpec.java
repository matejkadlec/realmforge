package io.github.matejkadlec.realmforge.mob.custom;

import io.github.matejkadlec.realmforge.mob.ai.KiteRules;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellCast;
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
 * @param lurk how a mob that lurks sleeps and wakes; empty for every other idle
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
 * @param rig the bones of its model, which say what animations it has
 */
public record CustomMobSpec(Idle idle, Optional<Lurk> lurk, Sounds sounds, Optional<Identifier> deathParticles,
        Melee melee, Optional<Ranged> ranged, List<ResourceKey<Spell>> spells, Optional<KiteRules> kiting,
        List<Variant> variants, Optional<Enrage> enrage, Hands hands, Rig rig) {
    /** What a custom mob does while it has no target. */
    public enum Idle {
        /** Wanders around, as vanilla's mobs do, at the Zombified Piglin's speed ({@code mob/ai/Wandering}). */
        STROLL,
        /** Stands at the spot where it first stood on the ground, and walks back to it once it loses its target. */
        GUARD,
        /** Lies still like a rock until a player comes near or something hurts it ({@link Lurk}, RLM-934). */
        LURK
    }

    /**
     * How a mob that lurks sleeps and wakes (RLM-934).
     *
     * @param wakeRange how near a player in survival or adventure mode wakes it, in blocks in every direction
     * @param wakeTicks how long waking takes, during which it neither moves nor attacks
     * @param sleepAfterTicks how long it has no target before it lies down again where it stands
     * @param wakeSound the sound event it plays as it starts to wake; empty for none
     */
    public record Lurk(double wakeRange, int wakeTicks, int sleepAfterTicks, Optional<Identifier> wakeSound) {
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
     * @param abilities what a melee mob casts between its hits, most important first (RLM-931); empty for a boss,
     *                  whose abilities are its phases'
     */
    public record Melee(int attackIntervalTicks, double knockUpBlocks, List<Ability> abilities) {
        /** Vanilla's melee monsters: a hit a second, no throw, no abilities. */
        public static final Melee VANILLA = new Melee(20, 0, List.of());

        public Melee {
            abilities = List.copyOf(abilities);
        }
    }

    /**
     * A spell a melee mob casts between its hits (RLM-931).
     *
     * @param spell the spell
     * @param minRange how far away its target is at least, in blocks across the ground
     * @param maxRange how far away its target is at most, in blocks across the ground
     * @param cooldownTicks the ability's own pause between two casts, beside the spell's cooldown
     */
    public record Ability(ResourceKey<Spell> spell, double minRange, double maxRange, int cooldownTicks) {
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
     * Where a mob's hands are while it casts with its arms raised, at the end of its arms, or a quadruped's the middle
     * of its head's front face (generate/mobs.py works it out from the model), facing south: a projectile its spell forms grows there ({@code spell/SpellVisuals}).
     *
     * @param ahead blocks in front of its middle
     * @param up blocks above its feet
     */
    public record Hands(double ahead, double up) {
    }

    /** The bones of a custom mob's model ({@code model.rig}, RLM-933), and with them the casts it can show. */
    public enum Rig {
        /** Two arms and two legs. */
        BIPED(SpellCast.Animation.RAISE, SpellCast.Animation.SLAM),
        /** Four legs and no hands. Only its model has {@code move.lunge} and {@code misc.curled}. */
        QUADRUPED(SpellCast.Animation.CROUCH, SpellCast.Animation.CURL);

        private final SpellCast.Animation usual;
        private final SpellCast.Animation other;

        Rig(SpellCast.Animation usual, SpellCast.Animation other) {
            this.usual = usual;
            this.other = other;
        }

        /**
         * What a model of this rig plays for a spell with {@code animation}: that one if it has it, else its usual one.
         * Validation keeps a mob's own spells to its rig's animations or none, which is {@link SpellCast.Animation#RAISE};
         * {@code /qa spell cast} has it cast any.
         */
        public SpellCast.Animation shown(SpellCast.Animation animation) {
            return animation == other ? other : usual;
        }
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
