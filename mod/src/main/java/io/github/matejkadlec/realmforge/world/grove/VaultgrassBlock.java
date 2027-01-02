package io.github.matejkadlec.realmforge.world.grove;

import com.mojang.serialization.MapCodec;
import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.BonemealableBlock;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The Vaultgrass Block, the ground of Undervault's groves (kind {@code vaultgrass}, RLM-908). It is to Vaultdirt what
 * vanilla's grass block is to dirt, and no {@code GrassBlock}, which would spread onto vanilla's dirt and grow its flowers:
 * it spreads in any light, since Undervault's floor is dark, and bone meal grows only Stone Grass and Tall Stone Grass.
 */
public final class VaultgrassBlock extends Block implements BonemealableBlock {
    public static final MapCodec<VaultgrassBlock> CODEC = simpleCodec(VaultgrassBlock::new);
    /** How many places a random tick tries to spread to. */
    private static final int SPREAD_TRIES = 4;
    /** How far the grass spreads: a block to each side and up, and three down, as vanilla's. */
    private static final int SPREAD_SIDE = 1;
    private static final int SPREAD_UP = 1;
    private static final int SPREAD_DOWN = 3;
    /** How many places one bone meal tries, and how far from the block they are. */
    private static final int LEAST_GROWTH_TRIES = 12;
    private static final int MOST_GROWTH_TRIES = 24;
    private static final int GROWTH_SIDE = 3;
    private static final int GROWTH_UP_DOWN = 1;
    /** One in this many grasses is a tall one, where it has the room. */
    private static final int TALL_CHANCE = 6;

    public VaultgrassBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<VaultgrassBlock> codec() {
        return CODEC;
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (!level.isAreaLoaded(pos, SPREAD_DOWN)) {
            return;
        }
        if (isSmothered(level, pos)) {
            level.setBlockAndUpdate(pos, GeneratedBlocks.VAULTDIRT.get().defaultBlockState());
            return;
        }
        for (int i = 0; i < SPREAD_TRIES; i++) {
            BlockPos target = pos.offset(Mth.nextInt(random, -SPREAD_SIDE, SPREAD_SIDE),
                    Mth.nextInt(random, -SPREAD_DOWN, SPREAD_UP), Mth.nextInt(random, -SPREAD_SIDE, SPREAD_SIDE));
            if (level.getBlockState(target).is(GeneratedBlocks.VAULTDIRT.get()) && !isSmothered(level, target)) {
                level.setBlockAndUpdate(target, defaultBlockState());
            }
        }
    }

    /** Whether no grass lives at {@code pos}: a solid, opaque block lies on it, or water or lava fills the one above. */
    private static boolean isSmothered(LevelReader level, BlockPos pos) {
        BlockState above = level.getBlockState(pos.above());
        return above.isSolidRender() || above.getFluidState().isFull();
    }

    @Override
    public boolean isValidBonemealTarget(LevelReader level, BlockPos pos, BlockState state) {
        return isFree(level, pos.above());
    }

    @Override
    public boolean isBonemealSuccess(Level level, RandomSource random, BlockPos pos, BlockState state) {
        return true;
    }

    @Override
    public void performBonemeal(ServerLevel level, RandomSource random, BlockPos pos, BlockState state) {
        int tries = Mth.nextInt(random, LEAST_GROWTH_TRIES, MOST_GROWTH_TRIES);
        for (int i = 0; i < tries; i++) {
            BlockPos ground = pos.offset(Mth.nextInt(random, -GROWTH_SIDE, GROWTH_SIDE),
                    Mth.nextInt(random, -GROWTH_UP_DOWN, GROWTH_UP_DOWN), Mth.nextInt(random, -GROWTH_SIDE, GROWTH_SIDE));
            BlockPos plant = ground.above();
            if (!level.getBlockState(ground).is(this) || !isFree(level, plant)) {
                continue;
            }
            if (random.nextInt(TALL_CHANCE) == 0 && isFree(level, plant.above())) {
                DoublePlantBlock.placeAt(level, GeneratedBlocks.TALL_STONE_GRASS.get().defaultBlockState(), plant,
                        Block.UPDATE_ALL);
            } else {
                level.setBlockAndUpdate(plant, GeneratedBlocks.STONE_GRASS.get().defaultBlockState());
            }
        }
    }

    private static boolean isFree(LevelReader level, BlockPos pos) {
        return level.isInsideBuildHeight(pos) && level.getBlockState(pos).isAir();
    }

    @Override
    public BonemealableBlock.Type getType() {
        return BonemealableBlock.Type.NEIGHBOR_SPREADER;
    }
}
