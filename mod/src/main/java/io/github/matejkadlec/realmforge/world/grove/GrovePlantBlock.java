package io.github.matejkadlec.realmforge.world.grove;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.VegetationBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A grove's plant one block tall (kind {@code plant}): it stands only on {@link GroveBlocks#SOIL}. */
public final class GrovePlantBlock extends VegetationBlock {
    public static final MapCodec<GrovePlantBlock> CODEC = simpleCodec(GrovePlantBlock::new);
    /** The outline one aims at, that of vanilla's short grass and dead bush. */
    private static final VoxelShape SHAPE = Block.column(12.0, 0.0, 13.0);

    public GrovePlantBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<GrovePlantBlock> codec() {
        return CODEC;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override
    protected boolean mayPlaceOn(BlockState state, BlockGetter level, BlockPos pos) {
        return state.is(GroveBlocks.SOIL);
    }
}
