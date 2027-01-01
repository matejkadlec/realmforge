package io.github.matejkadlec.realmforge.world.compass;

import io.github.matejkadlec.realmforge.Realmforge;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** The item stack data components {@code world} owns (architecture 15.7). */
public final class CompassComponents {
    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, Realmforge.MOD_ID);

    /**
     * {@code realmforge:compass_target}: what a Wayfarer's Compass points at, absent until its first find. Saved with
     * the stack, and sent to clients for the window, the tooltip and the line under the crosshair.
     */
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<CompassTarget>> TARGET =
            COMPONENTS.registerComponentType("compass_target", builder -> builder.persistent(CompassTarget.CODEC)
                    .networkSynchronized(CompassTarget.STREAM_CODEC));

    private CompassComponents() {
    }

    public static void register(IEventBus modBus) {
        COMPONENTS.register(modBus);
    }
}
