package io.github.matejkadlec.realmforge.progression;

import com.mojang.serialization.MapCodec;
import io.github.matejkadlec.realmforge.core.Requirement;
import io.github.matejkadlec.realmforge.core.RequirementTypes;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.level.block.BreakBlockEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.registries.DataPackRegistryEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Chapters, criteria triggers and statistics: the bridge to quests (architecture 16). */
public final class ProgressionFeature {
    private static final DeferredRegister<MapCodec<? extends Requirement>> REQUIREMENT_TYPES =
            RequirementTypes.deferredRegister();

    static {
        // realmforge:chapter_completed: content a chapter unlocks names the chapter (architecture 5.3, 16).
        REQUIREMENT_TYPES.register("chapter_completed", () -> ChapterCompleted.MAP_CODEC);
    }

    private ProgressionFeature() {
    }

    /** Registers the feature's registries and event listeners. Called once from {@code Realmforge}. */
    public static void register(IEventBus modBus) {
        modBus.addListener(DataPackRegistryEvent.NewRegistry.class, ProgressionRegistries::registerDataPackRegistries);
        ProgressionTriggers.register(modBus);
        ProgressionStats.register(modBus);
        modBus.addListener(FMLCommonSetupEvent.class, event -> event.enqueueWork(ProgressionStats::createStats));
        REQUIREMENT_TYPES.register(modBus);
        // Last, so a death or a break that any other listener cancels is not counted.
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, LivingDeathEvent.class, QuestCounters::onDeath);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, BreakBlockEvent.class, QuestCounters::onBlockBroken);
        NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class, QuestCounters::onServerTick);
        NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class, RaidWaves::onServerTick);
        NeoForge.EVENT_BUS.addListener(ServerStoppedEvent.class, RaidWaves::onServerStopped);
        NeoForge.EVENT_BUS.addListener(MobEffectEvent.Added.class, ProgressionStats::onEffectAdded);
    }
}
