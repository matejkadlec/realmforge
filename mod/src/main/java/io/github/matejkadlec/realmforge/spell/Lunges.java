package io.github.matejkadlec.realmforge.spell;

import io.github.matejkadlec.realmforge.effect.Effects;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.SharedConstants;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The lunges in progress ({@link LungeEffect}, RLM-932), moved by {@link LungeMotion} on the server, where a mob is
 * simulated. Each tick it acts on every enemy the caster came near since the last one, each once per lunge: measured
 * along the way it went, so a fast one skips nobody. At the end of its line, or where a wall stopped it, it runs the
 * landing's effects on every enemy round the caster and then the caster's own ({@code end_effects} or
 * {@code blocked_effects}); after {@value #MAX_TICKS} ticks it ends where it is, with the landing's effects alone. The
 * caster takes no fall damage meanwhile. One that dies, is removed or changes dimension drops its lunge, and a stun stops
 * it: neither runs anything. A new lunge replaces the one in progress. Server thread only.
 *
 * <p>The caster takes no other action meanwhile: a custom mob's AI step waits ({@code mob/custom/CustomMob}).
 */
public final class Lunges {
    /** The longest a lunge lasts, in ticks: three seconds. */
    static final int MAX_TICKS = 60;

    /** Every lunge in progress, by caster. */
    private static final Map<LivingEntity, Running> RUNNING = new HashMap<>();

    private Lunges() {
    }

    static void register() {
        NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class, Lunges::onServerTick);
        NeoForge.EVENT_BUS.addListener(ServerStoppedEvent.class, event -> RUNNING.clear());
    }

    /**
     * Where {@code caster}'s {@code lunge} goes when it begins now, aimed at {@code aim}: what its mob marks while it
     * casts.
     */
    public static LungeLine line(LivingEntity caster, Vec3 aim, LungeEffect lunge) {
        return LungeLine.of(caster.position(), aim, lunge.overshootBlocks(),
                Vec3.directionFromRotation(0, caster.getYRot()));
    }

    /** Starts {@code caster}'s lunge at {@code aim}; it moves from the end of this server tick on. */
    static void start(EffectContext context, Mob caster, Vec3 aim, LungeEffect lunge) {
        LungeLine line = line(caster, aim, lunge);
        caster.stopRiding();
        caster.getNavigation().stop();
        // The step its navigation ordered earlier in this tick, which it would still take.
        caster.getMoveControl().setWait();
        float yaw = (float) Math.toDegrees(Math.atan2(-line.direction().x, line.direction().z));
        caster.setYRot(yaw);
        caster.setYBodyRot(yaw);
        caster.setYHeadRot(yaw);
        LungeMotion motion = new LungeMotion(line, lunge.speed() / SharedConstants.TICKS_PER_SECOND,
                lunge.liftBlocks());
        RUNNING.put(caster, new Running(context, lunge, line, motion, context.level().getGameTime() + MAX_TICKS));
    }

    /** Whether {@code caster} is lunging now. On the server only. */
    public static boolean isLunging(LivingEntity caster) {
        return RUNNING.containsKey(caster);
    }

    /** Stops {@code caster}'s lunge where it is, if it is in one: no landing, and nothing for the caster. */
    public static void cancel(LivingEntity caster) {
        if (RUNNING.remove(caster) != null) {
            LungeMotion.stop(caster);
        }
    }

    private static void onServerTick(ServerTickEvent.Post event) {
        if (RUNNING.isEmpty()) {
            return;
        }
        for (Running running : List.copyOf(RUNNING.values())) {
            // An earlier one's effects can end another lunge, so only those still running go on.
            if (isCurrent(running)) {
                tick(running);
            }
        }
    }

    private static boolean isCurrent(Running running) {
        return RUNNING.get(running.caster()) == running;
    }

    private static void tick(Running running) {
        LivingEntity caster = running.caster();
        if (!caster.isAlive() || caster.isRemoved() || caster.level() != running.context.level()) {
            RUNNING.remove(caster);
            return;
        }
        if (Effects.isStunned(caster)) {
            cancel(caster);
            return;
        }
        caster.resetFallDistance();
        touch(running);
        if (!isCurrent(running)) {
            return;
        }
        LungeMotion.State state = running.motion.tick(caster);
        if (state != LungeMotion.State.MOVING) {
            finish(running, state == LungeMotion.State.ARRIVED ? running.lunge.endEffects()
                    : running.lunge.effectsWhenBlocked());
        } else if (caster.level().getGameTime() >= running.endTime) {
            LungeMotion.stop(caster);
            finish(running, List.of());
        }
    }

    /** Runs the contact's effects on every enemy the caster came near since the last tick and had not touched yet. */
    private static void touch(Running running) {
        LivingEntity caster = running.caster();
        Vec3 from = running.position;
        Vec3 to = caster.position();
        running.position = to;
        running.lunge.contact().ifPresent(contact -> {
            for (LivingEntity entity : running.enemies(from, to, contact.radius())) {
                if (isCurrent(running) && entity.isAlive() && running.touched.add(entity)) {
                    hit(running, entity, nearest(from, to, entity.position()), contact.effects());
                }
            }
        });
    }

    /** Ends the lunge: the landing's effects on every enemy round the caster, then {@code own} on the caster itself. */
    private static void finish(Running running, List<SpellEffect> own) {
        LivingEntity caster = running.caster();
        RUNNING.remove(caster);
        Vec3 landed = caster.position();
        running.lunge.landing().ifPresent(landing -> {
            for (LivingEntity entity : running.enemies(landed, landed, landing.radius())) {
                hit(running, entity, landed, landing.effects());
            }
        });
        if (caster.isAlive()) {
            SpellTarget self = SpellTarget.of(caster, caster);
            own.forEach(effect -> effect.apply(running.context, self));
        }
    }

    /** Runs {@code effects} on {@code entity}, which a push throws away from {@code middle}, or along the line. */
    private static void hit(Running running, LivingEntity entity, Vec3 middle, List<SpellEffect> effects) {
        Vec3 out = new Vec3(entity.getX() - middle.x, 0, entity.getZ() - middle.z);
        SpellTarget target = SpellTarget.hit(entity,
                out.lengthSqr() < 1e-4 ? running.line.direction() : out.normalize());
        effects.forEach(effect -> effect.apply(running.context, target));
    }

    /** The point of the way from {@code from} to {@code to} that lies nearest {@code point} across the ground. */
    static Vec3 nearest(Vec3 from, Vec3 to, Vec3 point) {
        double x = to.x - from.x;
        double z = to.z - from.z;
        double lengthSqr = x * x + z * z;
        if (lengthSqr < 1e-8) {
            return to;
        }
        double share = ((point.x - from.x) * x + (point.z - from.z) * z) / lengthSqr;
        return from.lerp(to, Math.clamp(share, 0, 1));
    }

    /** A lunge in progress: its cast, its data, its line, what moves its caster and when it ends at the latest. */
    private static final class Running {
        private final EffectContext context;
        private final LungeEffect lunge;
        private final LungeLine line;
        private final LungeMotion motion;
        private final long endTime;
        /** Whom its contact acted on. */
        private final Set<LivingEntity> touched = new HashSet<>();
        /** Where the caster was at the last tick. */
        private Vec3 position;

        private Running(EffectContext context, LungeEffect lunge, LungeLine line, LungeMotion motion, long endTime) {
            this.context = context;
            this.lunge = lunge;
            this.line = line;
            this.motion = motion;
            this.endTime = endTime;
            this.position = line.start();
        }

        private LivingEntity caster() {
            return context.caster();
        }

        /**
         * The caster's enemies within {@code radius} of the way from {@code from} to {@code to}, as an area measures,
         * without those the lunge spares.
         */
        private List<LivingEntity> enemies(Vec3 from, Vec3 to, double radius) {
            LivingEntity caster = caster();
            ServerLevel level = (ServerLevel) caster.level();
            AABB way = new AABB(from, to);
            AABB around = new AABB(way.minX - radius, way.minY - SpellArea.BELOW, way.minZ - radius,
                    way.maxX + radius, way.maxY + SpellArea.ABOVE, way.maxZ + radius);
            return level.getEntitiesOfClass(LivingEntity.class, around, entity -> entity != caster && entity.isAlive()
                    && !entity.isSpectator() && SpellArea.affects(caster, entity, AreaEffect.Affects.ENEMIES)
                    && lunge.spares().filter(entity::is).isEmpty()
                    && SpellArea.reaches(nearest(from, to, entity.position()), radius, entity));
        }
    }
}
