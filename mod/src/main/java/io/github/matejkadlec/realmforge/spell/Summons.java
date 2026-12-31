package io.github.matejkadlec.realmforge.spell;

import com.google.common.collect.MapMaker;
import io.github.matejkadlec.realmforge.combat.CombatConfig;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.ColorParticleOption;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.memory.MemoryStatus;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.living.LivingExperienceDropEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.living.MobSplitEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/**
 * The mobs that {@code realmforge:summon} brought ({@link SummonEffect}, RLM-818, architecture 11.3) and whom each
 * belongs to ({@link Summoned}). A summon:
 * <ul>
 *   <li>has its owner's level ({@code mob/MobLevels} asks {@link #owner});</li>
 *   <li>fights what its owner fights ({@link #enemyOf}), and picks its own enemies only while its owner fights nobody;
 *   it, its owner and its owner's other summons are allies ({@link Targets#allied}), as are its owner's allies: none
 *   targets or hurts another;</li>
 *   <li>pays nothing for its death: no character XP ({@code character/Leveling}), experience, coins or loot;</li>
 *   <li>never despawns by itself, and goes, in a burst of its spell's look, when its lifetime ends, when its owner dies,
 *   when its owner has been out of its level for {@value #OWNERLESS_TICKS} ticks, and at once when it loads from a save
 *   without its owner. A boss that resets removes its own ({@link #removeAll}).</li>
 * </ul>
 */
public final class Summons {
    /** A summon goes once its owner has been out of its level for this long: 5 seconds. */
    static final int OWNERLESS_TICKS = 100;
    /** How fast the burst of a summon that goes flies out, in blocks per tick, as a projectile's impact does. */
    private static final double BURST_SPEED = 0.12;
    /** The summons in the server's levels, by identity: none outlives its level. */
    private static final Set<Mob> LIVE = Collections.newSetFromMap(new MapMaker().weakKeys().makeMap());

    /** A caster whose summons appear only within bounds: a boss's arena (architecture 4.4: lower asks higher). */
    public interface Bounds {
        /** Whether a summon of this caster may appear at {@code spot}. */
        boolean allowsSummonAt(Vec3 spot);
    }

    private Summons() {
    }

    static void register() {
        NeoForge.EVENT_BUS.addListener(EntityJoinLevelEvent.class, Summons::onJoinLevel);
        NeoForge.EVENT_BUS.addListener(EntityLeaveLevelEvent.class, Summons::onLeaveLevel);
        NeoForge.EVENT_BUS.addListener(LevelTickEvent.Post.class, Summons::onLevelTick);
        NeoForge.EVENT_BUS.addListener(MobSplitEvent.class, Summons::onSplit);
        NeoForge.EVENT_BUS.addListener(LivingChangeTargetEvent.class, Summons::onChangeTarget);
        // First, so no other listener acts on a hit, or adds to drops, that are not to be.
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, LivingIncomingDamageEvent.class, Summons::onIncomingDamage);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, LivingDropsEvent.class, event -> {
            if (isSummon(event.getEntity())) {
                event.setCanceled(true);
            }
        });
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, LivingExperienceDropEvent.class, event -> {
            if (isSummon(event.getEntity())) {
                event.setCanceled(true);
            }
        });
        // Last, and only when nothing cancelled the death (a totem).
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, LivingDeathEvent.class,
                event -> removeAll(event.getEntity()));
    }

    /** Whether {@code entity} is a summon. On both sides. */
    public static boolean isSummon(Entity entity) {
        return summoned(entity).isPresent();
    }

    /** Whom {@code entity} belongs to, if it is a summon and its owner is in its level. On both sides. */
    public static Optional<LivingEntity> owner(Entity entity) {
        return summoned(entity).map(summoned -> entity.level().getEntity(summoned.owner()))
                .filter(LivingEntity.class::isInstance).map(LivingEntity.class::cast);
    }

    /** The living summons of {@code owner} in the loaded parts of the server's levels. On the server only. */
    public static List<Mob> of(LivingEntity owner) {
        return LIVE.stream().filter(mob -> mob.isAlive()
                && summoned(mob).filter(summoned -> summoned.owner().equals(owner.getUUID())).isPresent()).toList();
    }

    /** Those of them that {@code spell} brought. */
    public static List<Mob> of(LivingEntity owner, ResourceKey<Spell> spell) {
        return of(owner).stream()
                .filter(mob -> summoned(mob).filter(summoned -> summoned.spell().equals(spell)).isPresent()).toList();
    }

    /**
     * Removes every summon of {@code owner}, each in a burst of its spell's look. Does nothing for a client's copy of the
     * owner, whose death is posted too, on the client's thread of a singleplayer game.
     */
    public static void removeAll(LivingEntity owner) {
        if (owner.level() instanceof ServerLevel && !LIVE.isEmpty()) {
            of(owner).forEach(Summons::remove);
        }
    }

    /** Whether {@code spell} summons and {@code caster} has as many of its summons alive as it may: it is not ready. */
    static boolean isFull(LivingEntity caster, Holder.Reference<Spell> spell) {
        return effect(spell.value()).filter(summon -> of(caster, spell.key()).size() >= summon.cap()).isPresent();
    }

    /** Whether the two are a summon and its owner, or summons of one owner. On both sides. */
    static boolean ofOneOwner(Entity one, Entity other) {
        Optional<Summoned> first = summoned(one);
        Optional<Summoned> second = summoned(other);
        return (first.isPresent() || second.isPresent())
                && first.map(Summoned::owner).orElse(one.getUUID())
                        .equals(second.map(Summoned::owner).orElse(other.getUUID()));
    }

    private static Optional<Summoned> summoned(Entity entity) {
        return entity.getExistingData(SpellAttachments.SUMMONED);
    }

    /** The spell's summon effect: it has at most one (the pipeline checks it), as they would share its cap. */
    private static Optional<SummonEffect> effect(Spell spell) {
        return spell.effects().stream().filter(SummonEffect.class::isInstance).map(SummonEffect.class::cast)
                .findFirst();
    }

    private static void onJoinLevel(EntityJoinLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel && event.getEntity() instanceof Mob mob && isSummon(mob)) {
            LIVE.add(mob);
        }
    }

    private static void onLeaveLevel(EntityLeaveLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel && event.getEntity() instanceof Mob mob) {
            LIVE.remove(mob);
        }
    }

    /** What a summoned slime splits into belongs to its owner too, for the time it had left. */
    private static void onSplit(MobSplitEvent event) {
        summoned(event.getParent()).ifPresent(summoned -> event.getChildren().forEach(child -> {
            child.setData(SpellAttachments.SUMMONED, summoned.copy());
            child.setPersistenceRequired();
            child.setCanPickUpLoot(false);
        }));
    }

    private static void onLevelTick(LevelTickEvent.Post event) {
        if (LIVE.isEmpty() || !(event.getLevel() instanceof ServerLevel level)
                || !level.tickRateManager().runsNormally()) {
            return;
        }
        for (Mob mob : List.copyOf(LIVE)) {
            // A mob whose chunk is still loading is not in the level yet, and neither is an owner beside it.
            if (mob.level() == level && mob.isAddedToLevel() && mob.isAlive()) {
                follow(level, mob, summoned(mob).orElseThrow());
            }
        }
    }

    private static void follow(ServerLevel level, Mob mob, Summoned summoned) {
        Optional<LivingEntity> owner = owner(mob);
        boolean loaded = summoned.takeLoaded();
        int ownerless = summoned.ownerless(owner.isEmpty());
        if (summoned.age() || ownerless >= OWNERLESS_TICKS || loaded && (owner.isEmpty()
                || overCap(level, owner.get(), summoned.spell()))) {
            remove(mob);
            return;
        }
        LivingEntity enemy = owner.map(Summons::enemyOf).orElse(null);
        if (enemy != null && mayFight(mob, enemy)) {
            if (mob.getTarget() != enemy) {
                target(mob, enemy);
            }
            summoned.setLed(true);
        } else if (summoned.isLed()) {
            // Its owner's fight is over: it lets go, and is free to defend itself.
            target(mob, null);
            summoned.setLed(false);
        }
    }

    /** Whether more of {@code spell}'s summons are alive than it allows: some were cast while others were unloaded. */
    private static boolean overCap(ServerLevel level, LivingEntity owner, ResourceKey<Spell> spell) {
        return Spells.get(level.registryAccess(), spell).flatMap(holder -> effect(holder.value()))
                .filter(summon -> of(owner, spell).size() > summon.cap()).isPresent();
    }

    /**
     * What {@code owner} fights: a mob its target; a player the enemy they last hit or aimed a spell at while the combat
     * window lasts (architecture 9.4), or else whoever hurt them last.
     */
    @Nullable
    private static LivingEntity enemyOf(LivingEntity owner) {
        if (owner instanceof Mob mob) {
            return mob.getTarget();
        }
        Entity aimedAt = owner.getExistingData(SpellAttachments.COMBAT)
                .flatMap(state -> state.currentTarget(owner.level().getGameTime(), CombatConfig.inCombatTicks()))
                .map(owner.level()::getEntity).orElse(null);
        return aimedAt instanceof LivingEntity living && living.isAlive() && !Targets.allied(owner, living)
                ? living : owner.getLastHurtByMob();
    }

    private static boolean mayFight(Mob mob, LivingEntity enemy) {
        return enemy.isAlive() && enemy.level() == mob.level() && !Targets.allied(mob, enemy) && mob.canAttack(enemy);
    }

    private static void target(Mob mob, @Nullable LivingEntity enemy) {
        mob.setTarget(enemy);
        // A mob with a brain (a piglin, a hoglin) reads its target there.
        if (mob.getBrain().checkMemory(MemoryModuleType.ATTACK_TARGET, MemoryStatus.REGISTERED)) {
            mob.getBrain().setMemory(MemoryModuleType.ATTACK_TARGET, Optional.ofNullable(enemy));
        }
    }

    /** A summon and its side never pick each other, and a summon's own pick gives way to its owner's enemy. */
    private static void onChangeTarget(LivingChangeTargetEvent event) {
        LivingEntity picked = event.getNewAboutToBeSetTarget();
        if (picked == null || !(event.getEntity() instanceof Mob mob) || !(mob.level() instanceof ServerLevel)) {
            return;
        }
        if (areAlliesWithSummon(mob, picked)) {
            event.setCanceled(true);
            return;
        }
        owner(mob).map(Summons::enemyOf).filter(enemy -> enemy != picked && mayFight(mob, enemy))
                .ifPresent(event::setNewAboutToBeSetTarget);
    }

    private static void onIncomingDamage(LivingIncomingDamageEvent event) {
        if (event.getSource().getEntity() instanceof LivingEntity attacker && attacker != event.getEntity()
                && areAlliesWithSummon(attacker, event.getEntity())) {
            event.setCanceled(true);
        }
    }

    private static boolean areAlliesWithSummon(LivingEntity one, LivingEntity other) {
        return (isSummon(one) || isSummon(other)) && Targets.allied(one, other);
    }

    /** Removes a summon in a burst of its spell's look where it stood. */
    private static void remove(Mob mob) {
        if (mob.level() instanceof ServerLevel level) {
            summoned(mob).flatMap(summoned -> Spells.get(level.registryAccess(), summoned.spell()))
                    .flatMap(spell -> spell.value().visuals())
                    .ifPresent(visuals -> burst(level, mob, visuals.look().value()));
        }
        mob.discard();
    }

    /**
     * Sends the look's burst over the mob's body. The server sends these particles, unlike a projectile's: a summon may be
     * any entity type, whose client knows nothing of its spell. One packet per emitter and colour.
     */
    private static void burst(ServerLevel level, Mob mob, SpellLook look) {
        for (SpellLook.Burst burst : look.burst()) {
            Map<Integer, Integer> colors = new HashMap<>();
            for (int n = 0; n < burst.count(); n++) {
                colors.merge(look.color(mob.getRandom(), burst.colors()), 1, Integer::sum);
            }
            double across = mob.getBbWidth() / 2 * burst.spread();
            double up = mob.getBbHeight() / 4 * burst.spread();
            colors.forEach((color, count) -> {
                Optional<ColorParticleOption> particle = TintedParticles.of(burst.particle(), color);
                particle.ifPresent(option -> level.sendParticles(option, mob.getX(),
                        mob.getY() + mob.getBbHeight() / 2, mob.getZ(), count, across, up, across,
                        BURST_SPEED * burst.spread()));
            });
        }
    }
}
