package io.github.matejkadlec.realmforge.mob.custom;

import io.github.matejkadlec.realmforge.spell.AreaEffect;
import io.github.matejkadlec.realmforge.spell.FarthestPlayerTargeting;
import io.github.matejkadlec.realmforge.spell.LungeEffect;
import io.github.matejkadlec.realmforge.spell.RandomPlayerTargeting;
import io.github.matejkadlec.realmforge.spell.SelfTargeting;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellArea;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.SpellEffect;
import io.github.matejkadlec.realmforge.spell.SpellTargeting;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.LivingEntity;

/**
 * How a mob that fights between its casts casts an ability (architecture 14.2, 14.3): what it aims at and when a spell
 * is worth casting. A melee mob with abilities ({@link MeleeMob}) and a boss ({@code boss/BossMob}) share it; which
 * ability is next, and when, is each one's own.
 */
public final class MobAbilities {
    /** How often, in ticks, a mob that is not casting tries its abilities. */
    public static final int CAST_INTERVAL = 5;

    private MobAbilities() {
    }

    /**
     * Has {@code mob} cast {@code key} at {@code target} through {@link SpellCaster}, when it is {@link #worthCasting
     * worth it}; whether the cast began.
     */
    public static boolean cast(CustomMob mob, ResourceKey<Spell> key, LivingEntity target) {
        Optional<Holder.Reference<Spell>> spell = Spells.get(mob.registryAccess(), key);
        return spell.isPresent() && worthCasting(mob, spell.get().value(), target)
                && SpellCaster.cast(mob, key, aim(spell.get().value().targeting(), target)).success();
    }

    /**
     * Whether {@code spell} is worth casting at {@code target} now: an area round {@code mob} itself (a quake) only
     * while the target stands inside it, measured as the area measures ({@link SpellArea#reaches}: within its radius
     * and its height, so a target on a ledge or in a pit is outside, RLM-506); an area that helps its kin only while
     * one near it lacks the help (RLM-754); an area for its allies (a Rallying Call) only while one that is neither
     * itself nor its own summon stands inside, wherever its target is (RLM-827); every other spell whenever the engine
     * allows it.
     */
    private static boolean worthCasting(CustomMob mob, Spell spell, LivingEntity target) {
        if (!(spell.targeting() instanceof SelfTargeting)) {
            return true;
        }
        if (SpellArea.helpsKin(spell)) {
            return SpellArea.hasKinToHelp(mob, spell);
        }
        return landingArea(spell).map(area -> area.affects() == AreaEffect.Affects.ALLIES
                ? SpellArea.hasAllyInside(mob, area)
                : SpellArea.reaches(mob.position(), area.radius(), target)).orElse(true);
    }

    /** What a cast aims at: its target, unless the spell picks its own target or acts on the caster. */
    public static SpellAim aim(SpellTargeting targeting, @Nullable LivingEntity target) {
        boolean picksItself = targeting instanceof RandomPlayerTargeting || targeting instanceof FarthestPlayerTargeting
                || targeting instanceof SelfTargeting;
        return picksItself ? SpellAim.NONE : SpellAim.at(target);
    }

    /** The area {@code spell} lands, its first effect, if that is one. */
    public static Optional<AreaEffect> landingArea(Spell spell) {
        if (spell.effects().isEmpty()) {
            return Optional.empty();
        }
        SpellEffect first = spell.effects().getFirst();
        return first instanceof AreaEffect area ? Optional.of(area) : Optional.empty();
    }

    /** The lunge {@code spell} begins with, its first effect, if that is one (RLM-932). */
    public static Optional<LungeEffect> lunge(Spell spell) {
        return !spell.effects().isEmpty() && spell.effects().getFirst() instanceof LungeEffect lunge
                ? Optional.of(lunge) : Optional.empty();
    }
}
