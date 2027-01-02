package io.github.matejkadlec.realmforge.world;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderSet;
import net.minecraft.core.RegistryCodecs;
import net.minecraft.core.registries.Registries;
import net.minecraft.util.InclusiveRange;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.FeatureConfiguration;

/**
 * {@code realmforge:floor_outcrop} (RLM-899): a low platform of rock on a cave's floor, built of the stone it stands on
 * (Matěj, 2026-10-19: "3 blocks tall platform of random horizontal shape, 7x8 in the longest axes; could be a bit
 * bigger, a bit smaller, a bit taller, Y can be higher towards the center of that structure, and 2 blocks minimum on
 * the edges").
 *
 * <p>The feature's position is the floor's own block under the middle. Each column follows its own floor, and one whose
 * floor lies more than {@link #FLOOR_STEP} blocks off the middle's, is no such stone, or has no room above is left out:
 * so none hangs over a cave entrance or closes a low passage.
 */
final class FloorOutcropFeature extends Feature<FloorOutcropFeature.Config> {
    /** How far a column's floor may lie above or below the middle's. */
    private static final int FLOOR_STEP = 2;
    /** The free blocks a column keeps above it: room to stand on it. */
    private static final int ROOM_ABOVE = 2;
    /** Directions whose outline is drawn by itself; between two of them it runs straight. */
    private static final int DIRECTIONS = 8;
    /** How far the outline moves inwards and outwards at most, in blocks. */
    private static final double INWARDS = 0.4;
    private static final double OUTWARDS = 1;

    /**
     * @param diameter the width along x and along z, each drawn by itself; the outline adds at most one block to it
     * @param edgeHeight the height of the outer half
     * @param peakHeight the height of the middle
     * @param stones the blocks it stands on and is made of
     */
    record Config(InclusiveRange<Integer> diameter, int edgeHeight, InclusiveRange<Integer> peakHeight,
            HolderSet<Block> stones) implements FeatureConfiguration {
        static final Codec<Config> CODEC = RecordCodecBuilder.<Config>create(instance -> instance.group(
                // At most 14: a feature may write 16 blocks away from its chunk.
                InclusiveRange.codec(Codec.INT, 3, 14).fieldOf("diameter").forGetter(Config::diameter),
                Codec.intRange(1, 8).fieldOf("edge_height").forGetter(Config::edgeHeight),
                InclusiveRange.codec(Codec.INT, 1, 8).fieldOf("peak_height").forGetter(Config::peakHeight),
                RegistryCodecs.homogeneousList(Registries.BLOCK).fieldOf("stones").forGetter(Config::stones))
                .apply(instance, Config::new)).validate(config -> config.peakHeight.minInclusive() < config.edgeHeight
                        ? DataResult.error(() -> "peak_height lies below edge_height")
                        : DataResult.success(config));
    }

    FloorOutcropFeature() {
        super(Config.CODEC);
    }

    @Override
    public boolean place(FeaturePlaceContext<Config> context) {
        Config config = context.config();
        WorldGenLevel level = context.level();
        RandomSource random = context.random();
        BlockPos middle = context.origin();
        BlockState stone = level.getBlockState(middle);
        if (!stone.is(config.stones)) {
            return false;
        }
        int sizeX = between(random, config.diameter);
        int sizeZ = between(random, config.diameter);
        int peak = between(random, config.peakHeight);
        // An even width has its middle between two blocks.
        double middleX = sizeX % 2 == 0 ? 0.5 : 0;
        double middleZ = sizeZ % 2 == 0 ? 0.5 : 0;
        // The outline may grow by a block on one side along each axis, so the width never grows by two.
        int growX = random.nextBoolean() ? 1 : -1;
        int growZ = random.nextBoolean() ? 1 : -1;
        double[] outline = new double[DIRECTIONS];
        for (int i = 0; i < DIRECTIONS; i++) {
            outline[i] = Mth.lerp(random.nextDouble(), -INWARDS, OUTWARDS);
        }
        boolean placed = false;
        int reach = config.diameter.maxInclusive() / 2 + 1;
        for (int x = -reach; x <= reach; x++) {
            for (int z = -reach; z <= reach; z++) {
                double dx = x - middleX;
                double dz = z - middleZ;
                if (dx * -growX > sizeX / 2.0 || dz * -growZ > sizeZ / 2.0) {
                    continue;
                }
                double fromMiddle = fromMiddle(dx, dz, sizeX / 2.0, sizeZ / 2.0, outline);
                if (fromMiddle <= 1) {
                    placed |= placeColumn(level, config, stone, middle.offset(x, 0, z),
                            height(fromMiddle, config.edgeHeight, peak));
                }
            }
        }
        return placed;
    }

    /** How far from the middle a column lies: 0 is the middle, 1 the outline. */
    private static double fromMiddle(double dx, double dz, double radiusX, double radiusZ, double[] outline) {
        double distance = Math.sqrt(dx * dx + dz * dz);
        if (distance == 0) {
            return 0;
        }
        double ellipse = distance / Math.sqrt(Mth.square(dx / radiusX) + Mth.square(dz / radiusZ));
        double direction = (Math.atan2(dz, dx) / (2 * Math.PI) + 1) * DIRECTIONS;
        int from = Mth.floor(direction);
        double moved = Mth.lerp(direction - from, outline[from % DIRECTIONS], outline[(from + 1) % DIRECTIONS]);
        return distance / (ellipse + moved);
    }

    /** The edge's height in the outer half; from there it rises to the peak in the middle. */
    private static int height(double fromMiddle, int edge, int peak) {
        return fromMiddle > 0.5 ? edge : Math.min(peak, edge + Math.max(1, Mth.ceil((peak - edge) * (1 - 2 * fromMiddle))));
    }

    private static boolean placeColumn(WorldGenLevel level, Config config, BlockState stone, BlockPos at, int height) {
        BlockPos.MutableBlockPos pos = at.mutable().setY(at.getY() + FLOOR_STEP);
        while (isFree(level, pos) && pos.getY() > at.getY() - FLOOR_STEP) {
            pos.move(0, -1, 0);
        }
        if (!level.getBlockState(pos).is(config.stones)) {
            return false;
        }
        int floor = pos.getY();
        for (int up = 1; up <= height + ROOM_ABOVE; up++) {
            if (!isFree(level, pos.setY(floor + up))) {
                return false;
            }
        }
        for (int up = 1; up <= height; up++) {
            level.setBlock(pos.setY(floor + up), stone, Block.UPDATE_CLIENTS);
        }
        return true;
    }

    /** Air, or the pebbles a neighbouring chunk has already laid on its floor: the outcrop takes their place. */
    private static boolean isFree(WorldGenLevel level, BlockPos pos) {
        BlockState state = level.getBlockState(pos);
        return state.isAir() || state.getBlock() instanceof PebblesBlock;
    }

    private static int between(RandomSource random, InclusiveRange<Integer> range) {
        return Mth.nextInt(random, range.minInclusive(), range.maxInclusive());
    }
}
