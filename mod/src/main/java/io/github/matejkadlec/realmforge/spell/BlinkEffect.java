package io.github.matejkadlec.realmforge.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * {@code realmforge:blink} (RLM-821): the caster jumps at once to a random free spot round itself or, for a caster with
 * bounds ({@link CasterBounds}: a boss in its arena), round their middle and inside them. Whatever the spell targets, it
 * moves the caster.
 *
 * <ul>
 *   <li><b>A free spot</b> is a block's middle with a solid floor under it and room for the caster's size
 *   ({@link StandingSpots}), another block than its own, and in sight of the middle or of the caster, so a blink never
 *   leaves a room through its walls, floor or roof.</li>
 *   <li><b>Which one:</b> the first of up to {@value #MAX_TRIES} random free spots that keeps {@code min_distance}, from
 *   whatever the caster fights and, for a caster with bounds, from every player inside them; when none does, the one
 *   farthest from the caster's target. With no free spot it stays where it is.</li>
 *   <li><b>Its show:</b> the spell's look bursts where it left and where it lands, and the spell's sound plays at
 *   both ends.</li>
 * </ul>
 *
 * @param radius how far from the middle (or the caster) a spot may lie, in blocks across the ground
 * @param minDistance how far from its target, and from the players in its arena, the caster lands at least
 * @param withSummons whether every living summon of the caster ({@link Summons}) jumps too, each to a spot of its own
 */
public record BlinkEffect(double radius, double minDistance, boolean withSummons) implements SpellEffect {
    public static final double MIN_RADIUS = 2;
    public static final double MAX_RADIUS = 32;
    public static final double MAX_MIN_DISTANCE = 16;
    public static final double DEFAULT_MIN_DISTANCE = 4;
    /** How many free spots a jump looks at before it takes the farthest of them. */
    public static final int MAX_TRIES = 32;

    public static final MapCodec<BlinkEffect> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                    Codec.doubleRange(MIN_RADIUS, MAX_RADIUS).fieldOf("radius").forGetter(BlinkEffect::radius),
                    Codec.doubleRange(0, MAX_MIN_DISTANCE).optionalFieldOf("min_distance", DEFAULT_MIN_DISTANCE)
                            .forGetter(BlinkEffect::minDistance),
                    Codec.BOOL.optionalFieldOf("with_summons", false).forGetter(BlinkEffect::withSummons))
            .apply(instance, BlinkEffect::new));

    /** Whether {@code spell} blinks, and so plays its own sound at both ends instead of once at its caster. */
    static boolean playsSoundOf(Spell spell) {
        return spell.effects().stream().anyMatch(BlinkEffect.class::isInstance);
    }

    @Override
    public MapCodec<BlinkEffect> codec() {
        return MAP_CODEC;
    }

    @Override
    public void apply(EffectContext context, SpellTarget target) {
        LivingEntity caster = context.caster();
        Search search = Search.of(context);
        playSound(context, caster.position());
        if (blink(context, search, caster)) {
            playSound(context, caster.position());
        }
        if (withSummons) {
            Summons.of(caster).stream().filter(summon -> summon.level() == context.level())
                    .forEach(summon -> blink(context, search, summon));
        }
    }

    /**
     * What every jump of one cast shares, as things stand when it begins.
     *
     * @param around the middle of the caster's bounds, or its own feet
     * @param eyes where a spot must be seen from: one of these is enough
     * @param target what the caster fights, if anything
     * @param players the players inside the caster's bounds
     */
    private record Search(Vec3 around, List<Vec3> eyes, Optional<Vec3> target, List<Vec3> players) {
        static Search of(EffectContext context) {
            LivingEntity caster = context.caster();
            Optional<CasterBounds> bounds = bounds(caster);
            Optional<Vec3> middle = bounds.flatMap(CasterBounds::middle);
            List<Vec3> eyes = new ArrayList<>();
            middle.ifPresent(spot -> eyes.add(spot.add(0, caster.getEyeHeight(), 0)));
            eyes.add(caster.getEyePosition());
            Optional<Vec3> target = Optional.ofNullable(Summons.enemyOf(caster))
                    .filter(enemy -> enemy.isAlive() && enemy.level() == context.level()).map(LivingEntity::position);
            List<Vec3> players = bounds.map(inside -> context.level().players().stream()
                    .filter(player -> player != caster && player.isAlive() && !player.isSpectator())
                    .map(ServerPlayer::position).filter(inside::holds).toList()).orElse(List.of());
            return new Search(middle.orElse(caster.position()), eyes, target, players);
        }

        boolean keeps(Vec3 spot, double distance) {
            return target.stream().allMatch(at -> at.distanceTo(spot) >= distance)
                    && players.stream().allMatch(at -> at.distanceTo(spot) >= distance);
        }

        /** How far {@code spot} is from the caster's target or, when it fights nothing, from the nearest player. */
        double distance(Vec3 spot) {
            return target.map(spot::distanceTo).orElseGet(() -> players.stream().mapToDouble(spot::distanceTo).min()
                    .orElse(Double.MAX_VALUE));
        }
    }

    private static Optional<CasterBounds> bounds(LivingEntity caster) {
        return caster instanceof CasterBounds bounds ? Optional.of(bounds) : Optional.empty();
    }

    /** {@code body}, the caster or a summon of its, jumps; whether it found a spot. */
    private boolean blink(EffectContext context, Search search, LivingEntity body) {
        Optional<Vec3> found = spot(context, search, body);
        found.ifPresent(spot -> {
            Vec3 from = body.position();
            body.stopRiding();
            if (body instanceof Mob mob) {
                mob.getNavigation().stop();
                mob.setDeltaMovement(Vec3.ZERO);
            }
            body.teleportTo(spot.x, spot.y, spot.z);
            body.resetFallDistance();
            context.spell().value().visuals().map(visuals -> visuals.look().value()).ifPresent(look -> {
                LookBurst.send(context.level(), body, from, look);
                LookBurst.send(context.level(), body, spot, look);
            });
        });
        return found.isPresent();
    }

    private Optional<Vec3> spot(EffectContext context, Search search, LivingEntity body) {
        ServerLevel level = context.level();
        Optional<CasterBounds> bounds = bounds(context.caster());
        Iterator<Vec3> free = StandingSpots.floors(level, body.getType(), search.around(), radius,
                        search.around().y, context.random())
                .filter(spot -> bounds.isEmpty() || bounds.get().holds(spot))
                .filter(spot -> spot.distanceToSqr(body.position()) >= 1)
                .filter(spot -> StandingSpots.hasRoom(level, body, spot))
                .filter(spot -> isSeen(level, search.eyes(), spot.add(0, body.getEyeHeight(), 0), body))
                .iterator();
        Vec3 farthest = null;
        for (int tried = 0; tried < MAX_TRIES && free.hasNext(); tried++) {
            Vec3 spot = free.next();
            if (search.keeps(spot, minDistance)) {
                return Optional.of(spot);
            }
            if (farthest == null || search.distance(spot) > search.distance(farthest)) {
                farthest = spot;
            }
        }
        return Optional.ofNullable(farthest);
    }

    /** Whether no block lies between one of {@code eyes} and {@code point}. */
    private static boolean isSeen(ServerLevel level, List<Vec3> eyes, Vec3 point, LivingEntity body) {
        return eyes.stream().anyMatch(from -> level.clip(new ClipContext(from, point, ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, body)).getType() == HitResult.Type.MISS);
    }

    /** Plays the spell's sound at {@code at}: one that followed the caster would leave with it. */
    private static void playSound(EffectContext context, Vec3 at) {
        Optional<SoundEvent> sound = context.spell().value().cast().sound()
                .map(BuiltInRegistries.SOUND_EVENT::getValue);
        sound.ifPresent(event -> context.level().playSound(null, at.x, at.y, at.z, event,
                context.caster().getSoundSource(), 1.0F, 1.0F));
    }
}
