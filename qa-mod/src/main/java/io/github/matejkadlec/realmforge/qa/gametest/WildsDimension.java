package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.MultiNoiseBiomeSource;
import net.minecraft.world.level.biome.MultiNoiseBiomeSourceParameterLists;
import net.minecraft.world.level.dimension.BuiltinDimensionTypes;
import net.minecraft.world.level.dimension.LevelStem;
import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;
import net.minecraft.world.level.levelgen.NoiseGeneratorSettings;

/**
 * {@code realmforge_qa:wilds}, a dimension only the GameTest server has ({@code mixin/GameTestServerMixin}): generated as
 * a player's Overworld is, with its biomes and the pack's structures, for tests that look for places (RLM-319).
 */
public final class WildsDimension {
    public static final ResourceKey<LevelStem> STEM =
            ResourceKey.create(Registries.LEVEL_STEM, RealmforgeQa.id("wilds"));
    public static final ResourceKey<Level> LEVEL = Registries.levelStemToLevel(STEM);

    private WildsDimension() {
    }

    public static LevelStem create(HolderLookup.Provider worldgen) {
        return new LevelStem(
                worldgen.lookupOrThrow(Registries.DIMENSION_TYPE).getOrThrow(BuiltinDimensionTypes.OVERWORLD),
                new NoiseBasedChunkGenerator(
                        MultiNoiseBiomeSource.createFromPreset(worldgen
                                .lookupOrThrow(Registries.MULTI_NOISE_BIOME_SOURCE_PARAMETER_LIST)
                                .getOrThrow(MultiNoiseBiomeSourceParameterLists.OVERWORLD)),
                        worldgen.lookupOrThrow(Registries.NOISE_SETTINGS)
                                .getOrThrow(NoiseGeneratorSettings.OVERWORLD)));
    }
}
