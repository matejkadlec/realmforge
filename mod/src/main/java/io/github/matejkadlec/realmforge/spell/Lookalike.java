package io.github.matejkadlec.realmforge.spell;

import net.minecraft.world.entity.LivingEntity;

/**
 * A mob that can take over what varies in another's look, when it is summoned as its decoy ({@link Decoys}, RLM-822): a
 * custom mob its variant (architecture 4.4: lower asks higher).
 */
public interface Lookalike {
    /** Takes over what it can of {@code other}'s look. On the server. */
    void lookLike(LivingEntity other);
}
