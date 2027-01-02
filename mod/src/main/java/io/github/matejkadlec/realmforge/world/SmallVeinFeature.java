package io.github.matejkadlec.realmforge.world;

import io.github.matejkadlec.realmforge.Realmforge;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.OreFeature;
import net.minecraft.world.level.levelgen.feature.configurations.OreConfiguration;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * {@code realmforge:small_vein} (RLM-898): a vein of 1 to {@code size} touching ore blocks, every length as likely, with
 * the configuration of vanilla's {@code minecraft:ore}. Vanilla's own feature draws small veins badly: at size 3 two of
 * three place nothing, and a few have 4 blocks, while Undervault's gems lie in veins of at most 3.
 *
 * <p>The vein starts at the feature's position, if that block can become ore, and each further block replaces a random
 * neighbour of the vein that can. It ends early where no neighbour can.
 */
public final class SmallVeinFeature extends Feature<OreConfiguration> {
    private static final DeferredRegister<Feature<?>> FEATURES =
            DeferredRegister.create(Registries.FEATURE, Realmforge.MOD_ID);

    public static final DeferredHolder<Feature<?>, SmallVeinFeature> SMALL_VEIN =
            FEATURES.register("small_vein", SmallVeinFeature::new);

    private SmallVeinFeature() {
        super(OreConfiguration.CODEC);
    }

    public static void register(IEventBus modBus) {
        FEATURES.register(modBus);
    }

    @Override
    public boolean place(FeaturePlaceContext<OreConfiguration> context) {
        OreConfiguration config = context.config();
        if (config.size < 1) {
            return false;
        }
        RandomSource random = context.random();
        int length = 1 + random.nextInt(config.size);
        List<BlockPos> candidates = new ArrayList<>(List.of(context.origin()));
        int placed = 0;
        while (placed < length && !candidates.isEmpty()) {
            BlockPos pos = candidates.remove(random.nextInt(candidates.size()));
            if (!replace(context.level(), random, config, pos)) {
                continue;
            }
            placed++;
            for (Direction direction : Direction.values()) {
                candidates.add(pos.relative(direction));
            }
        }
        return placed > 0;
    }

    /** Turns the block into the ore of the first target that matches it; false when none does. */
    private static boolean replace(WorldGenLevel level, RandomSource random, OreConfiguration config, BlockPos pos) {
        // A long vein may reach past the chunks the generator may write to.
        if (level.isOutsideBuildHeight(pos) || !level.ensureCanWrite(pos)) {
            return false;
        }
        BlockState state = level.getBlockState(pos);
        for (OreConfiguration.TargetBlockState target : config.targetStates) {
            if (OreFeature.canPlaceOre(state, level::getBlockState, random, config, target, pos.mutable())) {
                return level.setBlock(pos, target.state, Block.UPDATE_CLIENTS);
            }
        }
        return false;
    }
}
