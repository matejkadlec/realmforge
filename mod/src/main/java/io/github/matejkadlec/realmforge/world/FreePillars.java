package io.github.matejkadlec.realmforge.world;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.concurrent.atomic.AtomicReferenceArray;
import net.minecraft.util.InclusiveRange;
import net.minecraft.util.KeyDispatchDataCodec;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.levelgen.DensityFunction;
import net.minecraft.world.level.levelgen.PositionalRandomFactory;
import net.minecraft.world.level.levelgen.XoroshiroRandomSource;

/**
 * {@code realmforge:free_pillars} (RLM-899; Matěj, 2026-10-19: "a big pillar wall, that is like open space from each
 * sides"): a density function of round pillars that stand alone, the same at every height, above 0 where their rock is.
 * Some are hollow rings, closed all round (Matěj, 2026-12-31: three solid ones for each hollow one).
 *
 * <p>The world is cut into square cells of {@code spacing} blocks, and each holds at most one pillar, away from the
 * cell's border, so a block only ever asks its own cell. What a noise above a threshold gives is not enough here: its
 * blobs have every size down to one block, and no ring cut out of them keeps the same wall all round.
 *
 * <p>It is exact per block, so it belongs outside {@code minecraft:interpolated}, whose cells are 4 blocks wide.
 */
final class FreePillars implements DensityFunction {
    static final MapCodec<FreePillars> MAP_CODEC = Settings.CODEC.xmap(FreePillars::new, pillars -> pillars.settings);
    private static final KeyDispatchDataCodec<FreePillars> CODEC = KeyDispatchDataCodec.of(MAP_CODEC);
    /** The narrowest inside of a hollow pillar, as a radius: 4 blocks across. */
    private static final double INSIDE = 2;
    /** How many blocks inside the rock the density reaches 1. */
    private static final double SLOPE = 4;
    /** Cells remembered at once, a power of two; a chunk asks at most four. */
    private static final int REMEMBERED = 64;

    /**
     * What the JSON gives.
     *
     * @param noise moves the outline in and out; the realm's seed reaches the pillars through it too
     * @param spacing the width of a cell, in blocks; each has a pillar, unless {@code clearOf} keeps it away
     * @param radius a pillar's radius, every value in the range as likely
     * @param roughness how far the noise moves the outline at most, in blocks
     * @param hollowChance how likely a pillar is hollow
     * @param wall how thick a hollow pillar's wall is, in blocks
     * @param clearance the open floor round every pillar, in blocks
     * @param clearOf no pillar stands where this function, read at y 0, is above 0 at its middle or within the clearance
     */
    record Settings(NoiseHolder noise, int spacing, InclusiveRange<Double> radius, double roughness, double hollowChance,
            double wall, double clearance, DensityFunction clearOf) {
        private static final MapCodec<Settings> CODEC = RecordCodecBuilder.<Settings>mapCodec(instance -> instance.group(
                NoiseHolder.CODEC.fieldOf("noise").forGetter(Settings::noise),
                Codec.intRange(8, 1024).fieldOf("spacing").forGetter(Settings::spacing),
                InclusiveRange.codec(Codec.DOUBLE, 1.0, 64.0).fieldOf("radius").forGetter(Settings::radius),
                Codec.doubleRange(0, 8).fieldOf("roughness").forGetter(Settings::roughness),
                Codec.doubleRange(0, 1).fieldOf("hollow_chance").forGetter(Settings::hollowChance),
                Codec.doubleRange(1, 16).fieldOf("wall").forGetter(Settings::wall),
                Codec.doubleRange(0, 64).fieldOf("clearance").forGetter(Settings::clearance),
                DensityFunction.HOLDER_HELPER_CODEC.fieldOf("clear_of").forGetter(Settings::clearOf))
                .apply(instance, Settings::new)).validate(Settings::validate);

        private static DataResult<Settings> validate(Settings settings) {
            if (settings.border() * 2 >= settings.spacing) {
                return DataResult.error(() -> "spacing " + settings.spacing + " has no room for the widest pillar and its "
                        + "clearance; it must be more than " + settings.border() * 2);
            }
            if (settings.hollowChance > 0 && settings.narrowestHollow() > settings.radius.maxInclusive()) {
                return DataResult.error(() -> "no pillar is wide enough to be hollow: that takes a radius of "
                        + settings.narrowestHollow());
            }
            return DataResult.success(settings);
        }

        /** How near a pillar's middle comes to its cell's border: two pillars keep the clearance between them. */
        private double border() {
            return radius.maxInclusive() + roughness + clearance / 2;
        }

        /** The smallest radius that leaves room for the wall and the inside wherever the noise moves the outline. */
        private double narrowestHollow() {
            return wall + INSIDE + roughness;
        }
    }

    /** A cell's pillar; a radius of 0 is none. */
    private record Pillar(int cellX, int cellZ, double x, double z, double radius, boolean hollow) {
    }

    private final Settings settings;
    private final PositionalRandomFactory random;
    /** By the cell's hash, whatever thread asked; each is the same whoever computes it. */
    private final AtomicReferenceArray<Pillar> pillars = new AtomicReferenceArray<>(REMEMBERED);

    FreePillars(Settings settings) {
        this.settings = settings;
        // The noise is the one thing here that the world's seed reaches (RandomState), so its values seed the cells.
        this.random = new XoroshiroRandomSource.XoroshiroPositionalRandomFactory(
                Double.doubleToLongBits(settings.noise.getValue(0.25, 0.5, 0.75)),
                Double.doubleToLongBits(settings.noise.getValue(100.75, 0.25, -50.5)));
    }

    @Override
    public double compute(FunctionContext context) {
        int x = context.blockX();
        int z = context.blockZ();
        Pillar pillar = pillar(Math.floorDiv(x, settings.spacing), Math.floorDiv(z, settings.spacing));
        double dx = x - pillar.x;
        double dz = z - pillar.z;
        double reach = pillar.radius + settings.roughness;
        double distanceSqr = dx * dx + dz * dz;
        if (pillar.radius == 0 || distanceSqr >= reach * reach) {
            return -1;
        }
        double outline = pillar.radius + settings.roughness * Mth.clamp(settings.noise.getValue(x, 0, z), -1, 1);
        double depth = outline - Math.sqrt(distanceSqr);
        return Mth.clamp((pillar.hollow ? Math.min(depth, settings.wall - depth) : depth) / SLOPE, -1, 1);
    }

    private Pillar pillar(int cellX, int cellZ) {
        int index = (int) Mth.getSeed(cellX, 0, cellZ) & REMEMBERED - 1;
        Pillar pillar = pillars.get(index);
        if (pillar == null || pillar.cellX != cellX || pillar.cellZ != cellZ) {
            pillar = create(cellX, cellZ);
            pillars.set(index, pillar);
        }
        return pillar;
    }

    private Pillar create(int cellX, int cellZ) {
        RandomSource cell = random.at(cellX, 0, cellZ);
        double free = settings.spacing - 2 * settings.border();
        double x = cellX * settings.spacing + settings.border() + free * cell.nextDouble();
        double z = cellZ * settings.spacing + settings.border() + free * cell.nextDouble();
        boolean hollow = cell.nextDouble() < settings.hollowChance;
        double min = hollow ? Math.max(settings.radius.minInclusive(), settings.narrowestHollow())
                : settings.radius.minInclusive();
        double radius = min + (settings.radius.maxInclusive() - min) * cell.nextDouble();
        return new Pillar(cellX, cellZ, x, z, isClear(x, z, radius) ? radius : 0, hollow);
    }

    private boolean isClear(double x, double z, double radius) {
        double reach = radius + settings.roughness + settings.clearance;
        for (double distance : new double[] {0, reach / 2, reach}) {
            for (int eighth = 0; eighth < (distance == 0 ? 1 : 8); eighth++) {
                double angle = eighth * Math.PI / 4;
                if (settings.clearOf.compute(new SinglePointContext(Mth.floor(x + distance * Math.cos(angle)), 0,
                        Mth.floor(z + distance * Math.sin(angle)))) > 0) {
                    return false;
                }
            }
        }
        return true;
    }

    @Override
    public void fillArray(double[] output, ContextProvider contextProvider) {
        contextProvider.fillAllDirectly(output, this);
    }

    @Override
    public DensityFunction mapAll(Visitor visitor) {
        return visitor.apply(new FreePillars(new Settings(visitor.visitNoise(settings.noise), settings.spacing,
                settings.radius, settings.roughness, settings.hollowChance, settings.wall, settings.clearance,
                settings.clearOf.mapAll(visitor))));
    }

    @Override
    public double minValue() {
        return -1;
    }

    @Override
    public double maxValue() {
        return 1;
    }

    @Override
    public KeyDispatchDataCodec<? extends DensityFunction> codec() {
        return CODEC;
    }
}
