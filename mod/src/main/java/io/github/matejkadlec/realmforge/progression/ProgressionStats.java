package io.github.matejkadlec.realmforge.progression;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedQuestStats;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.StatFormatter;
import net.minecraft.stats.Stats;
import net.minecraft.world.effect.MobEffects;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Our custom statistics ({@code minecraft:custom}, architecture 16, Q1-2), which count repeatable things for quests:
 * FTB Quests' stat task reads them, retroactively. The pipeline names the same ones ({@code schema/quest.CUSTOM_STATS}),
 * so a quest's stat task may name them, and the Statistics screen shows each under its {@code stat.realmforge.<name>}
 * text ({@code content/texts/stat.yaml}). The pipeline adds one per task of a quest that our mod counts
 * ({@link GeneratedQuestStats}, RLM-716), which {@link QuestCounters} raises.
 *
 * <p>{@link Stats#CUSTOM} keeps its statistics by the identity of the registered {@link Identifier}, so the registry
 * holds the very instance this class names, and {@link #createStats} makes their {@code Stat}s on both sides, as vanilla's
 * {@code Stats#makeCustomStat} does, so the Statistics screen lists them before the first is awarded.
 */
public final class ProgressionStats {
    private static final DeferredRegister<Identifier> STATS = DeferredRegister.create(Registries.CUSTOM_STAT,
            Realmforge.MOD_ID);

    /** {@code realmforge:dungeons_completed}: dungeon runs the player was in the party of when their goal was done. */
    public static final Identifier DUNGEONS_COMPLETED = Realmforge.id("dungeons_completed");
    /** {@code realmforge:bad_omens_received}: how often the player got Bad Omen while not having it (RLM-717). */
    public static final Identifier BAD_OMENS_RECEIVED = Realmforge.id("bad_omens_received");

    private static final List<Identifier> QUEST_STATS = GeneratedQuestStats.NAMES.stream().map(Realmforge::id).toList();

    static {
        STATS.register(DUNGEONS_COMPLETED.getPath(), () -> DUNGEONS_COMPLETED);
        STATS.register(BAD_OMENS_RECEIVED.getPath(), () -> BAD_OMENS_RECEIVED);
        QUEST_STATS.forEach(stat -> STATS.register(stat.getPath(), () -> stat));
    }

    private ProgressionStats() {
    }

    static void register(IEventBus modBus) {
        STATS.register(modBus);
    }

    /** Makes the {@code Stat} of every statistic of ours; at common setup, once the registry holds them. */
    static void createStats() {
        Stats.CUSTOM.get(DUNGEONS_COMPLETED, StatFormatter.DEFAULT);
        Stats.CUSTOM.get(BAD_OMENS_RECEIVED, StatFormatter.DEFAULT);
        QUEST_STATS.forEach(stat -> Stats.CUSTOM.get(stat, StatFormatter.DEFAULT));
    }

    /** Counts a dungeon run the player completed. */
    public static void dungeonCompleted(ServerPlayer player) {
        player.awardStat(DUNGEONS_COMPLETED);
    }

    /**
     * Counts a Bad Omen the player did not have. Returning from the End makes a new player, which gets the old one's
     * effects before it joins the level: those count for nothing.
     */
    static void onEffectAdded(MobEffectEvent.Added event) {
        if (event.getEntity() instanceof ServerPlayer player && player.isAddedToLevel()
                && event.getOldEffectInstance() == null && event.getEffectInstance().is(MobEffects.BAD_OMEN)) {
            player.awardStat(BAD_OMENS_RECEIVED);
        }
    }
}
