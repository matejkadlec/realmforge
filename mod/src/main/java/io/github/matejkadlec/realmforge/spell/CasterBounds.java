package io.github.matejkadlec.realmforge.spell;

import java.util.Optional;
import net.minecraft.world.phys.Vec3;

/**
 * A caster that keeps to a place of its own: a boss to its arena (architecture 4.4: lower asks higher). What it summons
 * ({@link SummonEffect}) appears, and where it blinks ({@link BlinkEffect}) lies, only inside.
 */
public interface CasterBounds {
    /** Whether {@code spot} lies inside. */
    boolean holds(Vec3 spot);

    /** The middle of the place, at its floor (a boss's home); empty while the caster has none yet. */
    Optional<Vec3> middle();
}
