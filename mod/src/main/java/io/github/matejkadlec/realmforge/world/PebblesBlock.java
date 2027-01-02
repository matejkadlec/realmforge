package io.github.matejkadlec.realmforge.world;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A few small stones on the floor (block kind {@code pebbles}, RLM-900): without collision, replaced by a block placed
 * into them as short grass is, and lying on any block with a whole top, with which they break. The stones one sees are
 * the model's ({@code generate/pebbles.py}).
 */
public final class PebblesBlock extends Block {
    public static final String KIND = "pebbles";
    public static final MapCodec<PebblesBlock> CODEC = simpleCodec(PebblesBlock::new);
    /** The outline one aims at: the whole floor of the block, a pixel high, as a carpet's. */
    private static final VoxelShape SHAPE = Block.column(16.0, 0.0, 1.0);

    public PebblesBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    /** Provides the kind's blocks. Called once, before blocks register. */
    static void register() {
        BlockKinds.provide(KIND, properties -> new PebblesBlock(
                properties.replaceable().noCollision().pushReaction(PushReaction.DESTROY)));
    }

    @Override
    protected MapCodec<PebblesBlock> codec() {
        return CODEC;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        BlockPos below = pos.below();
        return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP);
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
            Direction directionToNeighbour, BlockPos neighbourPos, BlockState neighbourState, RandomSource random) {
        return state.canSurvive(level, pos)
                ? super.updateShape(state, level, ticks, pos, directionToNeighbour, neighbourPos, neighbourState, random)
                : Blocks.AIR.defaultBlockState();
    }
}
