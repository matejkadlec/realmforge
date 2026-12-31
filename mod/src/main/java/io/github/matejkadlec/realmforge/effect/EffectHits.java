package io.github.matejkadlec.realmforge.effect;

import com.mojang.serialization.Codec;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;

/**
 * The value of the {@code realmforge:effect_hits} attachment (RLM-754; architecture 7, 11.4): how many hits each of the
 * holder's wards ({@link StatusEffect.DamageTaken}, Stone Ward) has lowered since it was last applied, by effect. Every
 * application starts the count again, and the effect's end forgets it.
 *
 * <p>Mutable; saved with the holder, as its effects are, so a reload gives no ward its hits back; never synced, as only
 * the server reads it; not copied on death, which clears the effects.
 */
public final class EffectHits {
    public static final Codec<EffectHits> CODEC = Codec.unboundedMap(ResourceKey.codec(Registries.MOB_EFFECT),
            Codec.INT).xmap(EffectHits::new, value -> Map.copyOf(value.hits));

    private final Map<ResourceKey<MobEffect>, Integer> hits = new HashMap<>();

    public EffectHits() {
    }

    private EffectHits(Map<ResourceKey<MobEffect>, Integer> saved) {
        hits.putAll(saved);
    }

    /** Counts one more hit that {@code effect} lowered on {@code holder} and returns how many it has lowered. */
    static int count(LivingEntity holder, Holder<MobEffect> effect) {
        return effect.unwrapKey().map(key -> holder.getData(EffectAttachments.HITS).hits.merge(key, 1, Integer::sum))
                .orElse(0);
    }

    static void onEffectAdded(MobEffectEvent.Added event) {
        if (!event.getEntity().level().isClientSide()) {
            forget(event.getEntity(), event.getEffectInstance().getEffect());
        }
    }

    /** Runs last, and only when no listener kept the effect. */
    static void onEffectRemoved(MobEffectEvent.Remove event) {
        forget(event.getEntity(), event.getEffect());
    }

    static void onEffectExpired(MobEffectEvent.Expired event) {
        if (event.getEffectInstance() != null) {
            forget(event.getEntity(), event.getEffectInstance().getEffect());
        }
    }

    private static void forget(LivingEntity holder, Holder<MobEffect> effect) {
        effect.unwrapKey().ifPresent(key -> holder.getExistingData(EffectAttachments.HITS)
                .ifPresent(value -> value.hits.remove(key)));
    }
}
