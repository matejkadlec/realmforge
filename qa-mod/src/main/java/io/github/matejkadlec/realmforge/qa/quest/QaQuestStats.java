package io.github.matejkadlec.realmforge.qa.quest;

import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestCounterSamples;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.stats.StatFormatter;
import net.minecraft.stats.Stats;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The statistics of the pipeline's sample counted tasks (RLM-716), registered as {@code ProgressionStats} registers the
 * quests': the Statistics screen of a dev run lists them under their titles.
 */
public final class QaQuestStats {
    private static final DeferredRegister<Identifier> STATS = DeferredRegister.create(Registries.CUSTOM_STAT,
            RealmforgeQa.MOD_ID);
    private static final List<Identifier> SAMPLES = GeneratedQuestCounterSamples.SAMPLES.stream()
            .map(sample -> RealmforgeQa.id(sample.stat())).toList();

    static {
        SAMPLES.forEach(stat -> STATS.register(stat.getPath(), () -> stat));
    }

    private QaQuestStats() {
    }

    public static void register(IEventBus modBus) {
        STATS.register(modBus);
        modBus.addListener(FMLCommonSetupEvent.class, event -> event.enqueueWork(
                () -> SAMPLES.forEach(stat -> Stats.CUSTOM.get(stat, StatFormatter.DEFAULT))));
    }
}
