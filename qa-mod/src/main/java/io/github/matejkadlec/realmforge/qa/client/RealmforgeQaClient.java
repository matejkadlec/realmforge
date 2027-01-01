package io.github.matejkadlec.realmforge.qa.client;

import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.client.boss.QaBossRenderers;
import io.github.matejkadlec.realmforge.qa.client.castanim.QaCastAnimationClient;
import io.github.matejkadlec.realmforge.qa.client.charge.QaChargeTrace;
import io.github.matejkadlec.realmforge.qa.client.combat.TrainingDummyRenderer;
import io.github.matejkadlec.realmforge.qa.client.compass.QaCompassShots;
import io.github.matejkadlec.realmforge.qa.client.gear.QaGearShots;
import io.github.matejkadlec.realmforge.qa.client.keybinds.QaKeyBindShots;
import io.github.matejkadlec.realmforge.qa.client.mobshots.QaMobShots;
import io.github.matejkadlec.realmforge.qa.client.portal.QaPortalShots;
import io.github.matejkadlec.realmforge.qa.client.rooms.QaRoomShots;
import io.github.matejkadlec.realmforge.qa.client.spellshots.QaSpellShots;
import io.github.matejkadlec.realmforge.qa.client.spelltree.QaSpellTreeShots;
import io.github.matejkadlec.realmforge.qa.client.keybinds.QaKeyCategories;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;

/** Client entry point of the QA mod: everything that touches rendering or input. Never loaded on a server. */
@Mod(value = RealmforgeQa.MOD_ID, dist = Dist.CLIENT)
public final class RealmforgeQaClient {
    public RealmforgeQaClient(IEventBus modEventBus) {
        QaCastAnimationClient.register(modEventBus);
        QaBossRenderers.register(modEventBus);
        TrainingDummyRenderer.register(modEventBus);
        QaKeyCategories.register();
        QaKeyBindShots.registerIfRequested();
        QaSpellTreeShots.registerIfRequested();
        QaCompassShots.registerIfRequested();
        QaSpellShots.registerIfRequested();
        QaGearShots.registerIfRequested();
        QaPortalShots.registerIfRequested();
        QaMobShots.registerIfRequested();
        QaRoomShots.registerIfRequested();
        QaChargeTrace.registerIfRequested();
        FtbLibraryGreetingFilter.register();
    }
}
