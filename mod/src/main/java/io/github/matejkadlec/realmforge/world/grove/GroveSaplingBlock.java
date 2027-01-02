package io.github.matejkadlec.realmforge.world.grove;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.SaplingBlock;
import net.minecraft.world.level.block.grower.TreeGrower;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The sapling of a grove's tree (kind {@code sapling}, RLM-909): vanilla's, but it stands only on {@link GroveBlocks#SOIL}
 * and grows in any light, since Undervault's floor is dark.
 */
public final class GroveSaplingBlock extends SaplingBlock {
    public static final MapCodec<GroveSaplingBlock> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            TreeGrower.CODEC.fieldOf("tree").forGetter(block -> block.treeGrower), propertiesCodec())
            .apply(instance, GroveSaplingBlock::new));
    /** One random tick in this many brings the sapling a step further, as vanilla's. */
    private static final int GROWTH_CHANCE = 7;

    public GroveSaplingBlock(TreeGrower tree, BlockBehaviour.Properties properties) {
        super(tree, properties);
    }

    @Override
    public MapCodec<GroveSaplingBlock> codec() {
        return CODEC;
    }

    @Override
    protected boolean mayPlaceOn(BlockState state, BlockGetter level, BlockPos pos) {
        return state.is(GroveBlocks.SOIL);
    }

    /** Vanilla's without its light check, and so without the chunks that check reads. */
    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (random.nextInt(GROWTH_CHANCE) == 0) {
            advanceTree(level, pos, state, random);
        }
    }
}
