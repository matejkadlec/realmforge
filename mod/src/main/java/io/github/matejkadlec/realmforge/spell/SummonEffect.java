package io.github.matejkadlec.realmforge.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import java.util.stream.IntStream;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.util.Util;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.monster.zombie.Zombie;
import net.minecraft.world.level.NaturalSpawner;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;

/**
 * {@code realmforge:summon} (RLM-818): brings mobs that belong to the caster ({@link Summons}) onto free spots round the
 * target's position (the caster's feet, an enemy's, a ground point). A spot is a block's middle with a solid floor under
 * it and room for the mob's own size, touching no other creature, at most {@value #MAX_HEIGHT_OFFSET} blocks above or
 * below the caster's feet; the caster need not see it, but a caster with bounds ({@link Summons.Bounds}: a boss's arena)
 * summons only inside them. A mob without a spot is left out, and so is one beyond {@link #cap}.
 *
 * @param entity the entity type of the mob
 * @param count how many a cast brings
 * @param radius how far from the target's position, in blocks across the ground
 * @param maxAlive how many summons of the spell one caster may have alive; as many as {@code count} without it
 * @param lifetimeTicks how long each stays; without it, until its owner is gone
 */
public record SummonEffect(EntityType<?> entity, int count, double radius, Optional<Integer> maxAlive,
        Optional<Integer> lifetimeTicks) implements SpellEffect {
    public static final int MAX_COUNT = 8;
    public static final double MIN_RADIUS = 1;
    public static final double MAX_RADIUS = 16;
    public static final int MAX_ALIVE = 16;
    public static final int MAX_LIFETIME_TICKS = 12000;
    /** How far above or below the caster's feet a summon may stand, in blocks. */
    public static final int MAX_HEIGHT_OFFSET = 3;

    public static final MapCodec<SummonEffect> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                    BuiltInRegistries.ENTITY_TYPE.byNameCodec().fieldOf("entity").forGetter(SummonEffect::entity),
                    Codec.intRange(1, MAX_COUNT).optionalFieldOf("count", 1).forGetter(SummonEffect::count),
                    Codec.doubleRange(MIN_RADIUS, MAX_RADIUS).fieldOf("radius").forGetter(SummonEffect::radius),
                    Codec.intRange(1, MAX_ALIVE).optionalFieldOf("max_alive").forGetter(SummonEffect::maxAlive),
                    Codec.intRange(1, MAX_LIFETIME_TICKS).optionalFieldOf("lifetime_ticks")
                            .forGetter(SummonEffect::lifetimeTicks))
            .apply(instance, SummonEffect::new));

    /** How many summons of the spell one caster may have alive. */
    public int cap() {
        return maxAlive.orElse(count);
    }

    @Override
    public MapCodec<SummonEffect> codec() {
        return MAP_CODEC;
    }

    @Override
    public void apply(EffectContext context, SpellTarget target) {
        ResourceKey<Spell> spell = context.spell().unwrapKey().orElseThrow();
        // Counted again here: a cast time ends later than its check, and a proc's spell has none.
        int brings = Math.min(count, cap() - Summons.of(context.caster(), spell).size());
        if (brings <= 0) {
            return;
        }
        List<Vec3> floors = floors(context, target.position());
        for (int n = 0; n < brings; n++) {
            summon(context, spell, target.position(), floors);
        }
    }

    private void summon(EffectContext context, ResourceKey<Spell> spell, Vec3 around, List<Vec3> floors) {
        ServerLevel level = context.level();
        LivingEntity caster = context.caster();
        if (!(entity.create(level, EntitySpawnReason.MOB_SUMMONED) instanceof Mob mob)) {
            return;
        }
        mob.snapTo(around.x, around.y, around.z, context.random().nextFloat() * 360, 0);
        // Before its spawn is finalized, which gives it its level: its owner's.
        mob.setData(SpellAttachments.SUMMONED, Summoned.by(caster.getUUID(), spell, lifetimeTicks));
        EventHooks.finalizeMobSpawn(mob, level, level.getCurrentDifficultyAt(mob.blockPosition()),
                EntitySpawnReason.MOB_SUMMONED, groupData(mob, context.random()));
        dismount(mob);
        mob.setPersistenceRequired();
        // What it picked up would be lost with it.
        mob.setCanPickUpLoot(false);
        // Its size is known only now (a slime's, a baby's).
        spot(level, mob, floors).ifPresent(spot -> {
            mob.snapTo(spot.x, spot.y, spot.z, mob.getYRot(), 0);
            level.addFreshEntity(mob);
        });
    }

    /**
     * What a mob's spawn is finalized with: a zombie, a baby as often as vanilla's, may not become a chicken jockey, since
     * a baby mounts any free chicken near it, a player's own too, which {@link #dismount} would discard.
     */
    @Nullable
    private static SpawnGroupData groupData(Mob mob, RandomSource random) {
        return mob instanceof Zombie ? new Zombie.ZombieGroupData(Zombie.getSpawnAsBabyOdds(random), false) : null;
    }

    /** A cast brings its mobs alone: no rider or mount its spawn created, which would belong to nobody. */
    private static void dismount(Mob mob) {
        Entity vehicle = mob.getVehicle();
        if (vehicle != null) {
            mob.stopRiding();
            vehicle.discard();
        }
        for (Entity passenger : List.copyOf(mob.getPassengers())) {
            passenger.stopRiding();
            passenger.discard();
        }
    }

    /** The first of {@code floors} with room for {@code mob} and no other creature in it. */
    private static Optional<Vec3> spot(ServerLevel level, Mob mob, List<Vec3> floors) {
        return floors.stream().filter(floor -> {
            AABB box = mob.getDimensions(mob.getPose()).makeBoundingBox(floor);
            return level.noCollision(mob, box) && !level.containsAnyLiquid(box)
                    && level.getEntitiesOfClass(LivingEntity.class, box, LivingEntity::isAlive).isEmpty();
        }).findFirst();
    }

    /**
     * The middles of the blocks within the radius of {@code around} that a mob can stand on, inside the caster's bounds:
     * the columns in random order, and in each the heights nearest the caster's feet first.
     */
    private List<Vec3> floors(EffectContext context, Vec3 around) {
        ServerLevel level = context.level();
        double feet = context.caster().getY();
        List<Integer> heights = IntStream.rangeClosed(Mth.ceil(feet - MAX_HEIGHT_OFFSET),
                Mth.floor(feet + MAX_HEIGHT_OFFSET)).boxed()
                .sorted(Comparator.comparingDouble(y -> Math.abs(y - feet))).toList();
        List<BlockPos> columns = new ArrayList<>();
        for (int x = Mth.floor(around.x - radius); x <= Mth.floor(around.x + radius); x++) {
            for (int z = Mth.floor(around.z - radius); z <= Mth.floor(around.z + radius); z++) {
                if (Mth.lengthSquared(x + 0.5 - around.x, z + 0.5 - around.z) <= radius * radius) {
                    columns.add(new BlockPos(x, 0, z));
                }
            }
        }
        Util.shuffle(columns, context.random());
        List<Vec3> floors = new ArrayList<>();
        for (BlockPos column : columns) {
            for (int y : heights) {
                BlockPos pos = column.atY(y);
                Vec3 spot = Vec3.atBottomCenterOf(pos);
                if (level.isLoaded(pos) && isFloor(level, pos)
                        && (!(context.caster() instanceof Summons.Bounds bounds) || bounds.allowsSummonAt(spot))) {
                    floors.add(spot);
                }
            }
        }
        return floors;
    }

    /** Whether the mob can stand in {@code pos}: a solid floor below, and nothing in it that blocks or hurts it. */
    private boolean isFloor(ServerLevel level, BlockPos pos) {
        BlockPos below = pos.below();
        return level.getBlockState(below).isFaceSturdy(level, below, Direction.UP)
                && NaturalSpawner.isValidEmptySpawnBlock(level, pos, level.getBlockState(pos),
                        level.getFluidState(pos), entity);
    }
}
