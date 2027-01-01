package io.github.matejkadlec.realmforge.client.tooltip;

import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.world.compass.CompassComponents;
import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import io.github.matejkadlec.realmforge.world.compass.CompassTarget;
import io.github.matejkadlec.realmforge.world.compass.WayfarersCompass;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/**
 * What a Wayfarer's Compass points at, in its tooltip right under its name (RLM-319, architecture 15.7): the place, and
 * its coordinates to note down or hand to another player.
 */
public final class CompassTooltip {
    private CompassTooltip() {
    }

    public static void register() {
        NeoForge.EVENT_BUS.addListener(ItemTooltipEvent.class, CompassTooltip::onTooltip);
    }

    private static void onTooltip(ItemTooltipEvent event) {
        CompassTarget target = event.getItemStack().get(CompassComponents.TARGET);
        Minecraft minecraft = Minecraft.getInstance();
        if (target == null || minecraft.level == null || event.getToolTip().isEmpty()) {
            return;
        }
        BlockPos position = target.position().pos();
        WayfarersCompass.title(minecraft.level.registryAccess(), CompassGoal.place(target.place())).ifPresent(title ->
                event.getToolTip().addAll(1, List.of(
                        Component.translatable(GeneratedTexts.GUI_COMPASS_POINTS_AT, Component.translatable(title))
                                .withStyle(ChatFormatting.AQUA),
                        Component.translatable(GeneratedTexts.GUI_COMPASS_COORDINATES, position.getX(),
                                position.getZ()).withStyle(ChatFormatting.GRAY))));
    }
}
