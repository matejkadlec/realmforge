package io.github.matejkadlec.realmforge.effect;

import io.github.matejkadlec.realmforge.generated.GeneratedEffects;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;

/**
 * Our status effects (architecture 11.4): the generated registrations from {@code content/effects/}, their damage and
 * healing over time at the pace of their first application (RLM-487), the stacks of damage over time spells keep
 * (RLM-539), stuns, silences and the other hindrances, shares of damage (RLM-754), immunities (RLM-615), how clients draw their holders, and who applied each one.
 */
public final class EffectFeature {
    private EffectFeature() {
    }

    /** Registers the feature's registries and event listeners. Called once from {@code Realmforge}. */
    public static void register(IEventBus modBus) {
        GeneratedEffects.register(modBus);
        EffectAttachments.register(modBus);
        NeoForge.EVENT_BUS.addListener(MobEffectEvent.Added.class, Effects::onEffectAdded);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Remove.class, Effects::onEffectRemoved);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Expired.class, Effects::onEffectExpired);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Remove.class, Effects::onStacksRemoved);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Expired.class, Effects::onStacksExpired);
        NeoForge.EVENT_BUS.addListener(MobEffectEvent.Added.class, EffectAges::onEffectAdded);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Remove.class, EffectAges::onEffectRemoved);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Expired.class, EffectAges::onEffectExpired);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Added.class, EffectLooks::onEffectAdded);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Remove.class, EffectLooks::onEffectRemoved);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Expired.class,
                EffectLooks::onEffectExpired);
        NeoForge.EVENT_BUS.addListener(MobEffectEvent.Added.class, EffectHits::onEffectAdded);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Remove.class, EffectHits::onEffectRemoved);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, MobEffectEvent.Expired.class, EffectHits::onEffectExpired);
        Stuns.register();
        Disarms.register();
        DamageBreaks.register();
        Immunities.register();
        DamageShares.register();
    }
}
