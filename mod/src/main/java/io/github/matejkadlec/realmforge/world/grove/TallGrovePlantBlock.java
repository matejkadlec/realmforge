package io.github.matejkadlec.realmforge.world.grove;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** A grove's plant two blocks tall (kind {@code double_plant}): it stands only on {@link GroveBlocks#SOIL}. */
public final class TallGrovePlantBlock extends DoublePlantBlock {
    public static final MapCodec<TallGrovePlantBlock> CODEC = simpleCodec(TallGrovePlantBlock::new);

    public TallGrovePlantBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    @Override
    public MapCodec<TallGrovePlantBlock> codec() {
        return CODEC;
    }

    @Override
    protected boolean mayPlaceOn(BlockState state, BlockGetter level, BlockPos pos) {
        return state.is(GroveBlocks.SOIL);
    }
}
