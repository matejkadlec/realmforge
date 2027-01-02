package io.github.matejkadlec.realmforge.world;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.FeatureConfiguration;

/**
 * {@code realmforge:match_pebbles} (RLM-900): keeps the pebbles round a chunk on the stone they belong to. A chunk's
 * ores and blobs reach a few blocks into the chunks beside it, which may have laid their pebbles already, so one in
 * twenty lay on another stone. Placed once per chunk, after everything that changes the floor, this looks at the floor
 * of the chunks beside it as far as a blob reaches: pebbles on another stone that has pebbles become that stone's, and
 * pebbles on anything else go.
 */
final class MatchPebblesFeature extends Feature<MatchPebblesFeature.Config> {
    /**
     * How far into the chunks beside it a chunk may have changed the floor: {@code minecraft:ore} of size 64, the
     * largest the realm has, reaches 8 blocks to the middle of its last ball and less than 5 more to its edge.
     */
    private static final int REACH = 13;
    private static final int CHUNK = SectionPos.SECTION_SIZE;

    /**
     * @param pebbles the pebbles of each stone
     * @param fromY a height in the open cave, from which the floor is looked for downwards
     * @param toY the lowest height a floor with pebbles has
     */
    record Config(Map<Block, Block> pebbles, int fromY, int toY) implements FeatureConfiguration {
        static final Codec<Config> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.unboundedMap(BuiltInRegistries.BLOCK.byNameCodec(), BuiltInRegistries.BLOCK.byNameCodec())
                        .fieldOf("pebbles").forGetter(Config::pebbles),
                Codec.INT.fieldOf("from_y").forGetter(Config::fromY),
                Codec.INT.fieldOf("to_y").forGetter(Config::toY))
                .apply(instance, Config::new));
    }

    MatchPebblesFeature() {
        super(Config.CODEC);
    }

    @Override
    public boolean place(FeaturePlaceContext<Config> context) {
        WorldGenLevel level = context.level();
        int minX = SectionPos.sectionToBlockCoord(SectionPos.blockToSectionCoord(context.origin().getX()));
        int minZ = SectionPos.sectionToBlockCoord(SectionPos.blockToSectionCoord(context.origin().getZ()));
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        boolean changed = false;
        for (int x = -REACH; x < CHUNK + REACH; x++) {
            for (int z = -REACH; z < CHUNK + REACH; z++) {
                boolean inside = x >= 0 && x < CHUNK && z >= 0 && z < CHUNK;
                if (!inside) {
                    changed |= match(level, context.config(), pos.set(minX + x, 0, minZ + z));
                }
            }
        }
        return changed;
    }

    private static boolean match(WorldGenLevel level, Config config, BlockPos.MutableBlockPos pos) {
        pos.setY(config.fromY);
        BlockState state = level.getBlockState(pos);
        while (state.isAir() && pos.getY() > config.toY) {
            state = level.getBlockState(pos.move(0, -1, 0));
        }
        if (!(state.getBlock() instanceof PebblesBlock)) {
            return false;
        }
        Block ground = level.getBlockState(pos.below()).getBlock();
        Block right = config.pebbles.getOrDefault(ground, Blocks.AIR);
        return !state.is(right) && level.setBlock(pos, right.defaultBlockState(), Block.UPDATE_CLIENTS);
    }
}
