package io.github.matejkadlec.realmforge.client.render;

import io.github.matejkadlec.realmforge.Realmforge;
import net.minecraft.client.renderer.Sheets;
import net.minecraft.client.renderer.block.BuiltInBlockModels;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.CeilingHangingSignBlock;
import net.minecraft.world.level.block.SignBlock;
import net.minecraft.world.level.block.StandingSignBlock;
import net.minecraft.world.level.block.WallHangingSignBlock;
import net.minecraft.world.level.block.WallSignBlock;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;
import net.neoforged.neoforge.client.event.RegisterBlockModelsEvent;

/**
 * The signs of our woods (RLM-907), which vanilla's renderers draw once they know the wood: its pictures
 * ({@code textures/entity/signs/} and {@code textures/entity/signs/hanging/}), and the model a sign has where it is no
 * placed block, in a block display or an enderman's hands.
 */
public final class WoodSigns {
    private WoodSigns() {
    }

    public static void register(IEventBus modBus) {
        modBus.addListener(FMLClientSetupEvent.class, event -> event.enqueueWork(
                () -> WoodType.values().filter(WoodSigns::isOurs).forEach(Sheets::addWoodType)));
        modBus.addListener(RegisterBlockModelsEvent.class, event -> BuiltInRegistries.BLOCK.forEach(block -> {
            if (block instanceof SignBlock sign && isOurs(sign.type())) {
                event.register(model(sign), sign);
            }
        }));
    }

    private static BuiltInBlockModels.ModelFactory model(SignBlock sign) {
        WoodType wood = sign.type();
        return switch (sign) {
            case StandingSignBlock standing -> BuiltInBlockModels.createStandingSign(wood);
            case WallSignBlock wall -> BuiltInBlockModels.createWallSign(wood);
            case CeilingHangingSignBlock hanging -> BuiltInBlockModels.createCeilingHangingSign(wood);
            case WallHangingSignBlock wallHanging -> BuiltInBlockModels.createWallHangingSign(wood);
            default -> throw new IllegalStateException("No model for the sign " + sign);
        };
    }

    private static boolean isOurs(WoodType wood) {
        return wood.name().startsWith(Realmforge.MOD_ID + ":");
    }
}
