package io.github.matejkadlec.realmforge.qa;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.qa.boss.QaBosses;
import io.github.matejkadlec.realmforge.qa.castanim.QaCastAnimation;
import io.github.matejkadlec.realmforge.qa.combat.CastLog;
import io.github.matejkadlec.realmforge.qa.combat.SoundLog;
import io.github.matejkadlec.realmforge.qa.combat.CombatLog;
import io.github.matejkadlec.realmforge.qa.combat.QaItems;
import io.github.matejkadlec.realmforge.qa.combat.QaProcs;
import io.github.matejkadlec.realmforge.qa.combat.TrainingDummy;
import io.github.matejkadlec.realmforge.qa.command.QaCommands;
import io.github.matejkadlec.realmforge.qa.command.ResourceCommands;
import io.github.matejkadlec.realmforge.qa.gametest.QaGameTests;
import io.github.matejkadlec.realmforge.qa.instance.GameTestChunkLoads;
import io.github.matejkadlec.realmforge.qa.instance.InstanceBench;
import io.github.matejkadlec.realmforge.qa.quest.QaQuestStats;
import net.minecraft.resources.Identifier;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import org.slf4j.Logger;

/** Entry point of the dev-only Realmforge QA mod. Never released. */
@Mod(RealmforgeQa.MOD_ID)
public final class RealmforgeQa {
    public static final String MOD_ID = "realmforge_qa";
    public static final Logger LOGGER = LogUtils.getLogger();

    public RealmforgeQa(IEventBus modEventBus) {
        QaCastAnimation.register(modEventBus);
        QaGameTests.register(modEventBus);
        TrainingDummy.register(modEventBus);
        QaItems.register(modEventBus);
        QaBosses.register(modEventBus);
        QaQuestStats.register(modEventBus);
        ResourceCommands.register(modEventBus);
        CombatLog.register();
        CastLog.register();
        SoundLog.register();
        QaProcs.register();
        NeoForge.EVENT_BUS.addListener(RegisterCommandsEvent.class, QaCommands::register);
        NeoForge.EVENT_BUS.addListener(ServerTickEvent.Pre.class,
                event -> GameTestChunkLoads.beforeTick(event.getServer()));
        NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class,
                event -> InstanceBench.onServerTick(event.getServer()));
        NeoForge.EVENT_BUS.addListener(ServerStoppedEvent.class, event -> InstanceBench.onServerStopped());
    }

    /** Returns {@code realmforge_qa:<path>}. */
    public static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MOD_ID, path);
    }
}
