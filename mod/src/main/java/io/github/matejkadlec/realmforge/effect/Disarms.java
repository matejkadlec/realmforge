package io.github.matejkadlec.realmforge.effect;

import io.github.matejkadlec.realmforge.combat.DamagePipeline;
import io.github.matejkadlec.realmforge.combat.SpellSchools;
import io.github.matejkadlec.realmforge.combat.WeaponBlocks;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.arrow.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ProjectileWeaponItem;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.living.MobEffectEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * Disarms (RLM-754, architecture 11.4; Matěj, 2026-12-31: "melee and ranged weapons become unusable for that period"):
 * a status effect of ours marked {@code disarm} takes its holder's weapons away while it lasts, though they stay in the
 * hand. Players, mobs and bosses alike:
 *
 * <ul>
 *   <li>its melee attacks land nothing, whatever it holds, bare hands and a mob's own arms included, and a player cannot
 *   start one ({@code spell/Casting} stops Better Combat's swings, {@code client/spell/ClientCasts} the attack key);
 *   breaking blocks still works;</li>
 *   <li>it cannot use a weapon ({@link #isUsedAsWeapon}): draw a bow, load or fire a crossbow, throw a trident, charge
 *   with a spear, or raise a two-handed weapon to block. One it was using goes down without a shot. A mob that shoots
 *   without drawing (a loaded crossbow, a Drowned's trident) looses nothing.</li>
 * </ul>
 *
 * Spells still work, a Warrior's swings too: their hits are school damage. So do shields, food, potions and what is
 * thrown by hand, and an arrow already in flight lands.
 */
public final class Disarms {
    private Disarms() {
    }

    static void register() {
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, LivingIncomingDamageEvent.class, Disarms::onIncomingDamage);
        NeoForge.EVENT_BUS.addListener(AttackEntityEvent.class, Disarms::onAttack);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, PlayerInteractEvent.RightClickItem.class,
                Disarms::onRightClickItem);
        NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, LivingEntityUseItemEvent.Start.class,
                Disarms::onUseStart);
        NeoForge.EVENT_BUS.addListener(EntityJoinLevelEvent.class, Disarms::onEntityJoin);
        NeoForge.EVENT_BUS.addListener(MobEffectEvent.Added.class, Disarms::onEffectAdded);
    }

    /** Whether {@code effect} is a disarm. */
    static boolean isDisarm(Holder<MobEffect> effect) {
        return effect.value() instanceof StatusEffect status && status.isDisarm();
    }

    /**
     * Whether right click makes a weapon of {@code stack}: a bow, a crossbow, a trident or a spear, other mods' too (by
     * their use animation), or a two-handed weapon raised to block. A sword's or an axe's right click is none.
     */
    public static boolean isUsedAsWeapon(ItemStack stack) {
        return stack.getItem() instanceof ProjectileWeaponItem || stack.is(WeaponBlocks.RAISABLE)
                || switch (stack.getUseAnimation()) {
                    case BOW, CROSSBOW, TRIDENT, SPEAR -> true;
                    default -> false;
                };
    }

    /** A disarmed attacker's own hit lands nothing: never a school hit, nor a projectile it loosed before. */
    private static void onIncomingDamage(LivingIncomingDamageEvent event) {
        DamageSource source = event.getSource();
        if (source.getEntity() instanceof LivingEntity attacker && source.getDirectEntity() == attacker
                && event.getEntity().level() instanceof ServerLevel level && Hindrances.isDisarmed(attacker)
                && DamagePipeline.meleeOrRanged(source) && SpellSchools.of(level.registryAccess(), source).isEmpty()) {
            event.setCanceled(true);
        }
    }

    private static void onAttack(AttackEntityEvent event) {
        if (Hindrances.isDisarmed(event.getEntity())) {
            event.setCanceled(true);
        }
    }

    /** On both sides; a loaded crossbow fires from here, before any use starts. The other hand's item still works. */
    private static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        if (isUsedAsWeapon(event.getItemStack()) && Hindrances.isDisarmed(event.getEntity())) {
            event.setCancellationResult(InteractionResult.FAIL);
            event.setCanceled(true);
        }
    }

    /** What a mob draws, and any use of a weapon that starts another way. */
    private static void onUseStart(LivingEntityUseItemEvent.Start event) {
        if (isUsedAsWeapon(event.getItem()) && Hindrances.isDisarmed(event.getEntity())) {
            event.setCanceled(true);
        }
    }

    /** Mobs that shoot without using their weapon first: a pillager's loaded crossbow, a Drowned's trident. */
    private static void onEntityJoin(EntityJoinLevelEvent event) {
        if (!event.getLevel().isClientSide() && !event.loadedFromDisk() && event.getEntity() instanceof AbstractArrow arrow
                && arrow.getOwner() instanceof LivingEntity shooter && Hindrances.isDisarmed(shooter)) {
            event.setCanceled(true);
        }
    }

    /** A weapon in use when the disarm comes goes down: {@code stopUsingItem} looses no shot, unlike a release. */
    private static void onEffectAdded(MobEffectEvent.Added event) {
        LivingEntity entity = event.getEntity();
        if (!entity.level().isClientSide() && isDisarm(event.getEffectInstance().getEffect()) && entity.isUsingItem()
                && isUsedAsWeapon(entity.getUseItem())) {
            entity.stopUsingItem();
        }
    }
}
