package io.github.matejkadlec.realmforge.world;

import com.mojang.serialization.MapCodec;
import io.github.matejkadlec.realmforge.Realmforge;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.levelgen.DensityFunction;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The types our worldgen JSON may name beside vanilla's (architecture 15.1): features, in
 * {@code content/worldgen/configured_feature/}, and density functions. A new one also joins the types
 * {@code uv run rf validate} knows, {@code tools/realmforge_tools/schema/worldgen.py}.
 */
final class WorldgenTypes {
    private static final DeferredRegister<Feature<?>> FEATURES =
            DeferredRegister.create(Registries.FEATURE, Realmforge.MOD_ID);
    private static final DeferredRegister<MapCodec<? extends DensityFunction>> DENSITY_FUNCTIONS =
            DeferredRegister.create(Registries.DENSITY_FUNCTION_TYPE, Realmforge.MOD_ID);

    static final DeferredHolder<Feature<?>, SmallVeinFeature> SMALL_VEIN =
            FEATURES.register("small_vein", SmallVeinFeature::new);
    static final DeferredHolder<Feature<?>, FloorOutcropFeature> FLOOR_OUTCROP =
            FEATURES.register("floor_outcrop", FloorOutcropFeature::new);
    static final DeferredHolder<Feature<?>, MatchPebblesFeature> MATCH_PEBBLES =
            FEATURES.register("match_pebbles", MatchPebblesFeature::new);

    static {
        DENSITY_FUNCTIONS.register("free_pillars", () -> FreePillars.MAP_CODEC);
    }

    private WorldgenTypes() {
    }

    static void register(IEventBus modBus) {
        FEATURES.register(modBus);
        DENSITY_FUNCTIONS.register(modBus);
    }
}
