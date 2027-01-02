package io.github.matejkadlec.realmforge.mob.custom;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * A lurker's sleep and waking on the server ({@link CustomMobSpec.Idle#LURK}, RLM-934): it lies still like a rock until
 * a player comes near or something hurts it, takes its time to wake, fights, and lies down again where it stands once it
 * has had no target for a while.
 *
 * <p>Asleep and while it wakes, its whole AI step waits ({@link CustomMob#isImmobile}), so it neither moves, turns, looks
 * nor picks a target, and nothing pushes it. Vanilla ages a mob towards despawning in that step, so this class does it
 * instead: a sleeping mob far from every player would otherwise keep its place under the monster cap for good.
 */
final class Lurking {
    private static final AttributeModifier PLANTED =
            new AttributeModifier(Realmforge.id("lurking"), 1, AttributeModifier.Operation.ADD_VALUE);
    private static final List<Holder<Attribute>> RESISTANCES =
            List.of(Attributes.KNOCKBACK_RESISTANCE, Attributes.EXPLOSION_KNOCKBACK_RESISTANCE);

    private final CustomMob mob;
    private final CustomMobSpec.Lurk rule;
    /** Ticks until it is awake, while it wakes; otherwise 0. */
    private int waking;
    /** Ticks it has been awake with nobody to fight. */
    private int idle;

    Lurking(CustomMob mob, CustomMobSpec.Lurk rule) {
        this.mob = mob;
        this.rule = rule;
    }

    boolean isWaking() {
        return waking > 0;
    }

    /** One tick, after the mob's own AI step. */
    void tick(ServerLevel level) {
        if (mob.isAsleep() || isWaking()) {
            mob.setNoActionTime(mob.getNoActionTime() + 1);
        }
        if (mob.isAsleep()) {
            if (isPlayerNear(level)) {
                wake(level);
            }
        } else if (isWaking()) {
            if (--waking == 0) {
                plant(false);
            }
        } else if (isBusy() || isPlayerNear(level)) {
            // A player behind a wall is no target, but would wake it again at once.
            idle = 0;
        } else if (++idle >= rule.sleepAfterTicks()) {
            set(true);
        }
    }

    private boolean isBusy() {
        return mob.getTarget() != null || mob.isLunging() || Spells.currentCast(mob).isPresent();
    }

    /** Whether a player it may fight, in survival or adventure mode, is in its wake range, seen or not. */
    private boolean isPlayerNear(ServerLevel level) {
        for (ServerPlayer player : level.players()) {
            if (player.isAlive() && EntitySelector.NO_CREATIVE_OR_SPECTATOR.test(player)
                    && player.distanceToSqr(mob) <= rule.wakeRange() * rule.wakeRange()) {
                return true;
            }
        }
        return false;
    }

    /** It starts to wake, with its sound and its block's chips at its feet; nothing when it does not sleep. */
    void wake(ServerLevel level) {
        if (!mob.isAsleep()) {
            return;
        }
        mob.showAsleep(false);
        waking = rule.wakeTicks();
        idle = 0;
        SoundEvent sound = StoneBody.sound(rule.wakeSound(), null);
        if (sound != null) {
            mob.playSound(sound, 1.0F, mob.getVoicePitch());
        }
        mob.deathParticles().ifPresent(block -> StoneBody.crumble(level, mob, block.defaultBlockState()));
    }

    /** Asleep, or fully awake, at once. */
    void set(boolean asleep) {
        waking = 0;
        idle = 0;
        mob.showAsleep(asleep);
        plant(asleep);
        if (asleep) {
            mob.setTarget(null);
            mob.getNavigation().stop();
            // The step its navigation ordered last, which it would take as it wakes.
            mob.getMoveControl().setWait();
            mob.setYRot(mob.yBodyRot);
        }
    }

    private void plant(boolean planted) {
        for (Holder<Attribute> resistance : RESISTANCES) {
            AttributeInstance instance = mob.getAttribute(resistance);
            if (instance == null) {
                continue;
            }
            if (planted) {
                instance.addOrUpdateTransientModifier(PLANTED);
            } else {
                instance.removeModifier(PLANTED.id());
            }
        }
    }
}
