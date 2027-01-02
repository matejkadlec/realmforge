package io.github.matejkadlec.realmforge.world.grove;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;

/**
 * The leaves of a grove's tree (kind {@code leaves}, RLM-909): vanilla's, which decay out of reach of a log, but stony, so
 * none ever falls. Both of vanilla's own classes want a particle to drop.
 */
public final class GroveLeavesBlock extends LeavesBlock {
    public static final MapCodec<GroveLeavesBlock> CODEC = simpleCodec(GroveLeavesBlock::new);

    public GroveLeavesBlock(BlockBehaviour.Properties properties) {
        super(0, properties);
    }

    @Override
    public MapCodec<GroveLeavesBlock> codec() {
        return CODEC;
    }

    @Override
    protected void spawnFallingLeavesParticle(Level level, BlockPos pos, RandomSource random) {
        // Never called: the chance is 0.
    }
}
