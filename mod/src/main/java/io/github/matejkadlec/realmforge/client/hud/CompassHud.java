package io.github.matejkadlec.realmforge.client.hud;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.world.compass.CompassComponents;
import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import io.github.matejkadlec.realmforge.world.compass.CompassTarget;
import io.github.matejkadlec.realmforge.world.compass.WayfarersCompass;
import io.github.matejkadlec.realmforge.world.compass.net.CompassSearchingPayload;
import java.util.Optional;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;

/**
 * The lines under the crosshair while a Wayfarer's Compass is in a hand (RLM-319, architecture 15.7): what it points at
 * and how far that is, or the search that runs. The needle shows the way but neither says how far it is nor that the
 * place lies under the player's feet, so a large step up or down is named too.
 */
public final class CompassHud {
    private static final Identifier LAYER = Realmforge.id("compass");
    /** Below the crosshair and its attack indicator. */
    private static final int BELOW_CROSSHAIR = 26;
    private static final int LINE = 10;
    private static final int TITLE = 0xFF88DCC6;
    private static final int TEXT = 0xFFD8D8D8;
    /** From how many blocks up or down the height is named. */
    private static final int MIN_CLIMB = 10;

    private static Optional<CompassGoal> searching = Optional.empty();

    private CompassHud() {
    }

    /** Called once from {@code RealmforgeClient}. */
    public static void register(IEventBus modBus) {
        modBus.addListener(RegisterGuiLayersEvent.class,
                event -> event.registerAbove(VanillaGuiLayers.CROSSHAIR, LAYER, CompassHud::render));
        NeoForge.EVENT_BUS.addListener(ClientPlayerNetworkEvent.LoggingOut.class,
                event -> searching = Optional.empty());
    }

    /** A search started or ended; called by the payload's handler on the main thread. */
    public static void searching(CompassSearchingPayload payload) {
        searching = payload.goal();
    }

    private static void render(GuiGraphicsExtractor graphics, DeltaTracker deltaTracker) {
        Minecraft minecraft = Minecraft.getInstance();
        LocalPlayer player = minecraft.player;
        if (player == null || minecraft.options.hideGui || minecraft.screen != null) {
            return;
        }
        ItemStack compass = WayfarersCompass.inHand(player);
        if (compass.isEmpty()) {
            return;
        }
        int x = graphics.guiWidth() / 2;
        int y = graphics.guiHeight() / 2 + BELOW_CROSSHAIR;
        if (searching.isPresent()) {
            WayfarersCompass.title(player.registryAccess(), searching.get()).ifPresent(title ->
                    graphics.centeredText(minecraft.font, Component.translatable(GeneratedTexts.GUI_COMPASS_SEARCHING,
                            Component.translatable(title)), x, y, TEXT));
            return;
        }
        CompassTarget target = compass.get(CompassComponents.TARGET);
        if (target == null) {
            return;
        }
        WayfarersCompass.title(player.registryAccess(), CompassGoal.place(target.place())).ifPresent(title ->
                graphics.centeredText(minecraft.font, Component.translatable(title), x, y, TITLE));
        graphics.centeredText(minecraft.font, where(player, target), x, y + LINE, TEXT);
    }

    /** How far the target is, on the map, and how far up or down when that is much. */
    private static Component where(LocalPlayer player, CompassTarget target) {
        if (!target.position().dimension().equals(player.level().dimension())) {
            return Component.translatable(GeneratedTexts.GUI_COMPASS_OTHER_DIMENSION);
        }
        BlockPos position = target.position().pos();
        long distance = Math.round(Math.hypot(position.getX() + 0.5 - player.getX(),
                position.getZ() + 0.5 - player.getZ()));
        int climb = position.getY() - player.getBlockY();
        String text = Math.abs(climb) < MIN_CLIMB ? GeneratedTexts.GUI_COMPASS_DISTANCE
                : climb > 0 ? GeneratedTexts.GUI_COMPASS_DISTANCE_ABOVE : GeneratedTexts.GUI_COMPASS_DISTANCE_BELOW;
        return Component.translatable(text, String.format("%,d", distance), Math.abs(climb));
    }
}
