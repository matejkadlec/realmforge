package io.github.matejkadlec.realmforge.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.monster.zombie.Zombie;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;

/**
 * {@code realmforge:summon} (RLM-818): brings mobs that belong to the caster ({@link Summons}) onto free spots round the
 * target's position (the caster's feet, an enemy's, a ground point). A spot is a block's middle with a solid floor under
 * it and room for the mob's own size, touching no other creature, at most {@value StandingSpots#MAX_HEIGHT_OFFSET} blocks above or
 * below the caster's feet; the caster need not see it, but a caster with bounds ({@link CasterBounds}: a boss's arena)
 * summons only inside them. A mob without a spot is left out, and so is one beyond {@link #cap}.
 *
 * @param entity the entity type of the mob
 * @param count how many a cast brings
 * @param radius how far from the target's position, in blocks across the ground
 * @param maxAlive how many summons of the spell one caster may have alive; as many as {@code count} without it
 * @param lifetimeTicks how long each stays; without it, until its owner is gone
 * @param decoy whether each is an image of the caster that a player's first hit bursts ({@link Decoys}, RLM-822)
 * @param decoyDamage the share of its damage a decoy deals, 0 to 1
 */
public record SummonEffect(EntityType<?> entity, int count, double radius, Optional<Integer> maxAlive,
        Optional<Integer> lifetimeTicks, boolean decoy, double decoyDamage) implements SpellEffect {
    public static final int MAX_COUNT = 8;
    public static final double MIN_RADIUS = 1;
    public static final double MAX_RADIUS = 16;
    public static final int MAX_ALIVE = 16;
    public static final int MAX_LIFETIME_TICKS = 12000;

    public static final MapCodec<SummonEffect> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                    BuiltInRegistries.ENTITY_TYPE.byNameCodec().fieldOf("entity").forGetter(SummonEffect::entity),
                    Codec.intRange(1, MAX_COUNT).optionalFieldOf("count", 1).forGetter(SummonEffect::count),
                    Codec.doubleRange(MIN_RADIUS, MAX_RADIUS).fieldOf("radius").forGetter(SummonEffect::radius),
                    Codec.intRange(1, MAX_ALIVE).optionalFieldOf("max_alive").forGetter(SummonEffect::maxAlive),
                    Codec.intRange(1, MAX_LIFETIME_TICKS).optionalFieldOf("lifetime_ticks")
                            .forGetter(SummonEffect::lifetimeTicks),
                    Codec.BOOL.optionalFieldOf("decoy", false).forGetter(SummonEffect::decoy),
                    Codec.doubleRange(0, 1).optionalFieldOf("decoy_damage", 0.0).forGetter(SummonEffect::decoyDamage))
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
        List<Vec3> eyes = StandingSpots.eyes(context.caster());
        for (int n = 0; n < brings; n++) {
            summon(context, spell, target.position(), floors, eyes);
        }
    }

    private void summon(EffectContext context, ResourceKey<Spell> spell, Vec3 around, List<Vec3> floors,
            List<Vec3> eyes) {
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
        spot(level, mob, floors, eyes).ifPresent(spot -> {
            mob.snapTo(spot.x, spot.y, spot.z, mob.getYRot(), 0);
            level.addFreshEntity(mob);
            if (decoy) {
                // After it joined, which refills its health.
                Decoys.begin(mob, caster);
            }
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

    /**
     * The first of {@code floors} with room for {@code mob} and no other creature in it. A decoy also needs one in sight
     * of {@code eyes}: an image behind a wall would fool nobody, and its owner's blink would leave it there (RLM-827).
     */
    private Optional<Vec3> spot(ServerLevel level, Mob mob, List<Vec3> floors, List<Vec3> eyes) {
        return floors.stream().filter(floor -> StandingSpots.hasRoom(level, mob, floor))
                .filter(floor -> !decoy || StandingSpots.isSeen(level, eyes, mob, floor)).findFirst();
    }

    /** The floors within the radius of {@code around} that lie inside the caster's bounds, in random order. */
    private List<Vec3> floors(EffectContext context, Vec3 around) {
        return StandingSpots.floors(context.level(), entity, around, radius, context.caster().getY(),
                        context.random())
                .filter(spot -> !(context.caster() instanceof CasterBounds bounds) || bounds.holds(spot)).toList();
    }
}
