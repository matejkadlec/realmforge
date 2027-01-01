package io.github.matejkadlec.realmforge.spell;

import io.github.matejkadlec.realmforge.combat.SchoolDamageSource;
import io.github.matejkadlec.realmforge.mixin.LivingEntityDeathSoundInvoker;
import io.github.matejkadlec.realmforge.stats.StatsAttachments;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

/**
 * Decoys (RLM-822, architecture 11.3): the summons of a {@code realmforge:summon} with {@code decoy: true}, mirror
 * images a player tells from their owner only by hitting them. A decoy keeps every rule of a summon ({@link Summons}),
 * and:
 * <ul>
 *   <li>has its owner's name, level, maximum health, armor and share of health as long as it lives, so whatever shows a
 *   mob's state shows its owner's. Its look is its mob's ({@code model.like}), its variant its owner's
 *   ({@link Lookalike});</li>
 *   <li>takes no damage. The first hit of a player, of their spell or of their summon, whatever it does, bursts it, in
 *   its spell's look and with its mob's death sound, and does nothing else; every other hit, the world's too, does
 *   nothing at all;</li>
 *   <li>deals only a share of its damage ({@link SummonEffect#decoyDamage}), none by default.</li>
 * </ul>
 * It is no boss, whatever its owner is: no boss bar, no arena, no fixed level. What ranks or draws a boss apart asks
 * {@link #stoodFor}.
 */
public final class Decoys {
    private Decoys() {
    }

    static void register() {
        // First, as Summons' own rules: what it does not deal, nothing else should see.
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, LivingIncomingDamageEvent.class, Decoys::onDealing);
        // After a disarmed or stunned attacker's hit missed (effect/Disarms, effect/Stuns: the same priority, registered
        // before), and before the damage pipeline, which would let the decoy dodge.
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, LivingIncomingDamageEvent.class, Decoys::onTaking);
    }

    /** Whether {@code entity} is a decoy. On both sides. */
    public static boolean isDecoy(Entity entity) {
        return Summons.effect(entity).filter(SummonEffect::decoy).isPresent();
    }

    /**
     * Whom {@code entity} passes for: a decoy for its owner, while that is in its level, and anyone else for itself.
     * What treats a boss differently (Neat's card, aim assistance) asks it, or it would tell the two apart. On both
     * sides.
     */
    public static LivingEntity stoodFor(LivingEntity entity) {
        return isDecoy(entity) ? Summons.owner(entity).orElse(entity) : entity;
    }

    /** The share of its damage {@code entity} deals: a decoy's, and all of it for anyone else. */
    static double damageShare(Entity entity) {
        return Summons.effect(entity).filter(SummonEffect::decoy).map(SummonEffect::decoyDamage).orElse(1.0);
    }

    /** Makes the new summon {@code mob} an image of {@code owner}. */
    static void begin(Mob mob, LivingEntity owner) {
        if (mob instanceof Lookalike lookalike) {
            lookalike.lookLike(owner);
        }
        mirror(mob, owner);
    }

    /** Gives {@code decoy} its owner's name, level, maximum health, armor and share of health, where they differ. */
    static void mirror(Mob decoy, LivingEntity owner) {
        Component name = owner.getName();
        if (!name.equals(decoy.getCustomName())) {
            decoy.setCustomName(name);
        }
        owner.getExistingData(StatsAttachments.LEVEL).ifPresent(level -> {
            if (!decoy.getExistingData(StatsAttachments.LEVEL).equals(Optional.of(level))) {
                decoy.setData(StatsAttachments.LEVEL, level);
            }
        });
        mirror(decoy, owner, Attributes.MAX_HEALTH);
        mirror(decoy, owner, Attributes.ARMOR);
        float health = owner.getHealth() / owner.getMaxHealth() * decoy.getMaxHealth();
        if (owner.isAlive() && decoy.getHealth() != health) {
            decoy.setHealth(health);
        }
    }

    /** Makes an attribute of {@code decoy} its owner's value, its modifiers included (its level's scaling). */
    private static void mirror(Mob decoy, LivingEntity owner, Holder<Attribute> attribute) {
        AttributeInstance own = decoy.getAttribute(attribute);
        double value = owner.getAttributeValue(attribute);
        if (own != null && own.getValue() != value) {
            own.removeModifiers();
            own.setBaseValue(value);
        }
    }

    /**
     * Bursts {@code entity} when it is a decoy that {@code attacker} reaches with a hit or a spell, and a player's (or a
     * player's summon's) and no ally. Returns whether it did, or had already: then the hit, and whatever else the spell
     * does to it, is over.
     */
    static boolean burst(LivingEntity entity, @Nullable Entity attacker) {
        if (!(entity instanceof Mob decoy) || !isPlayers(attacker) || !isDecoy(decoy)
                || Targets.allied((LivingEntity) attacker, decoy)) {
            return false;
        }
        if (!decoy.isRemoved()) {
            decoy.makeSound(((LivingEntityDeathSoundInvoker) decoy).realmforge$getDeathSound());
            Summons.remove(decoy);
        }
        return true;
    }

    private static boolean isPlayers(@Nullable Entity attacker) {
        return attacker instanceof Player || attacker instanceof LivingEntity
                && Summons.owner(attacker).filter(Player.class::isInstance).isPresent();
    }

    /**
     * A decoy's hits deal their share, or nothing at all. The ticks of a stack (Rend) are left alone: the stack was made
     * with its share already ({@link DamageOverTimeEffect}), as it may outlive the decoy.
     */
    private static void onDealing(LivingIncomingDamageEvent event) {
        if (!(event.getSource().getEntity() instanceof Mob attacker)
                || SchoolDamageSource.tickOf(event.getSource()).isPresent()) {
            return;
        }
        double share = damageShare(attacker);
        if (share <= 0) {
            event.setCanceled(true);
        } else if (share < 1) {
            event.setAmount((float) (event.getAmount() * share));
        }
    }

    /**
     * No hit hurts a decoy. What ignores invulnerability (the void, {@code /kill}) ends it at once instead: the void's 4
     * damage a tick would never add up, as its health is its owner's again on the next.
     */
    private static void onTaking(LivingIncomingDamageEvent event) {
        if (!(event.getEntity() instanceof Mob decoy) || !isDecoy(decoy)) {
            return;
        }
        event.setCanceled(true);
        if (event.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            Summons.remove(decoy);
        } else {
            burst(decoy, event.getSource().getEntity());
        }
    }
}
