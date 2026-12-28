package io.github.matejkadlec.realmforge.spell;

import io.github.matejkadlec.realmforge.combat.DamageNumbers;
import io.github.matejkadlec.realmforge.combat.SpellSchool;
import io.github.matejkadlec.realmforge.generated.GeneratedStats;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.function.ToDoubleFunction;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.ai.attributes.Attribute;

/**
 * A spell's tooltip in the spellbook (architecture 11.6, 18; C3b, RLM-25), built from data with live numbers: its name,
 * its rank, its cost at that rank (a channel's per second, after its amount up front, RLM-572), its range
 * ({@link #range}), its cast after Cast Time
 * Reduction, its cooldown after Cooldown Reduction, and its description with the placeholders filled
 * ({@link SpellText}): its damage numbers with their school's icon and colour; below its highest rank, "Next rank:" with
 * the description at the next rank, from the same stats (RLM-542). A passive spell (RLM-541) shows its rank's
 * description and the next rank's instead of cost, range and cast; an aura spell (RLM-595) "Aura", "Instant" and the
 * cooldown every aura shares above them. A view model in common code, so the screen only draws it.
 */
public final class SpellTooltip {
    private static final double TICKS_PER_SECOND = 20;

    private SpellTooltip() {
    }

    /**
     * The tooltip's lines for {@code spell} at {@code level} and a caster with {@code stats}, without passive spells.
     * The description is translated here, with the game's current language ({@link Language#getInstance()}), because
     * its placeholders are filled after translation: call it on the client.
     */
    public static List<Component> lines(Spell spell, int level, ToDoubleFunction<Holder<Attribute>> stats,
            Function<ResourceKey<SpellSchool>, Optional<SpellSchool>> schools) {
        return lines(spell, level, stats, schools, 0);
    }

    /**
     * The tooltip's lines for {@code spell} at {@code level} and a caster with {@code stats} whose passive spells add
     * {@code passiveDamage} to its hits (RLM-541). Below the highest rank, the description at the next rank follows its
     * own (RLM-542). A passive spell's tooltip has its name, rank, "Passive", its description at the rank and, below the
     * highest rank, the next rank's ({@link #passiveLines}).
     */
    public static List<Component> lines(Spell spell, int level, ToDoubleFunction<Holder<Attribute>> stats,
            Function<ResourceKey<SpellSchool>, Optional<SpellSchool>> schools, double passiveDamage) {
        List<Component> lines = new ArrayList<>();
        lines.add(Component.translatable(spell.name()).withStyle(ChatFormatting.WHITE));
        if (spell.maxLevel() > 1) {
            lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_RANK, level, spell.maxLevel())
                    .withStyle(ChatFormatting.GRAY));
        }
        if (spell.passive().isPresent()) {
            lines.addAll(passiveLines(spell, spell.passive().get(), level));
            return lines;
        }
        if (spell.aura().isPresent()) {
            lines.addAll(auraLines(spell, spell.aura().get(), level));
            return lines;
        }
        spell.cost().ifPresent(cost -> cost.resource().unwrapKey().ifPresent(type -> lines.add(
                costLine(spell, cost, level, CastTexts.resourceName(type)))));
        range(spell, level).ifPresent(lines::add);
        lines.add(cast(spell.cast(), stats.applyAsDouble(GeneratedStats.CAST_TIME_REDUCTION)));
        int cooldown = SpellScaling.cooldownTicks(spell.cooldownTicksAt(level),
                stats.applyAsDouble(GeneratedStats.COOLDOWN_REDUCTION));
        if (cooldown > 0) {
            lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_COOLDOWN, seconds(cooldown)));
        }
        String description = Language.getInstance().getOrDefault(spell.description());
        Map<String, ResourceKey<SpellSchool>> placeholderSchools = SpellText.placeholderSchools(spell);
        lines.add(SpellText.fill(description, SpellText.values(spell, level, stats, schools, passiveDamage),
                placeholderSchools, schools).withStyle(ChatFormatting.YELLOW));
        if (level < spell.maxLevel()) {
            // RLM-542: the next rank's numbers too, from the same stats, so a player sees what a point would give.
            lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_NEXT_RANK).withStyle(ChatFormatting.GRAY));
            lines.add(SpellText.fill(description, SpellText.values(spell, level + 1, stats, schools, passiveDamage),
                    placeholderSchools, schools).withStyle(ChatFormatting.YELLOW));
        }
        return lines;
    }

    /**
     * A spell in brief, for the spellbook's page (RLM-700), where the tooltip's colours have no place.
     *
     * @param description its description at the rank, its numbers filled in plain, without their school's icon and colour
     * @param facts       its cost and its cooldown, what it has of them; "Passive" and "Aura" stand in the cost's place
     */
    public record Brief(Component description, List<Component> facts) {
    }

    /** {@code spell} in brief, with the numbers its tooltip has ({@link #lines}). */
    public static Brief brief(Spell spell, int level, ToDoubleFunction<Holder<Attribute>> stats,
            Function<ResourceKey<SpellSchool>, Optional<SpellSchool>> schools, double passiveDamage) {
        String description = Language.getInstance().getOrDefault(spell.description());
        if (spell.passive().isPresent()) {
            return new Brief(plain(description, SpellText.passiveValues(spell.passive().get(), level)),
                    List.of(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_PASSIVE)));
        }
        if (spell.aura().isPresent()) {
            return new Brief(plain(description, SpellText.passiveValues(spell.aura().get().bonus(), level)),
                    List.of(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_AURA)));
        }
        List<Component> facts = new ArrayList<>();
        spell.cost().ifPresent(cost -> cost.resource().unwrapKey().ifPresent(type -> facts.add(
                costLine(spell, cost, level, CastTexts.resourceName(type)))));
        int cooldown = SpellScaling.cooldownTicks(spell.cooldownTicksAt(level),
                stats.applyAsDouble(GeneratedStats.COOLDOWN_REDUCTION));
        if (cooldown > 0) {
            facts.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_COOLDOWN, seconds(cooldown)));
        }
        return new Brief(plain(description, SpellText.values(spell, level, stats, schools, passiveDamage)),
                List.copyOf(facts));
    }

    private static Component plain(String description, Map<String, String> values) {
        return SpellText.fill(description, values, Map.of(), school -> Optional.empty());
    }

    /**
     * A passive spell's lines below its rank (RLM-541): "Passive", its description at {@code level} and, below its
     * highest rank, "Next rank:" with the description at the next one.
     */
    static List<Component> passiveLines(Spell spell, Passive passive, int level) {
        List<Component> lines = new ArrayList<>();
        String description = Language.getInstance().getOrDefault(spell.description());
        lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_PASSIVE).withStyle(ChatFormatting.GRAY));
        lines.add(SpellText.fill(description, SpellText.passiveValues(passive, level), Map.of(),
                school -> Optional.empty()).withStyle(ChatFormatting.YELLOW));
        if (level < spell.maxLevel()) {
            lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_NEXT_RANK).withStyle(ChatFormatting.GRAY));
            lines.add(SpellText.fill(description, SpellText.passiveValues(passive, level + 1), Map.of(),
                    school -> Optional.empty()).withStyle(ChatFormatting.YELLOW));
        }
        return lines;
    }

    /**
     * An aura spell's lines below its rank (RLM-595): "Aura", "Instant", the cooldown every aura shares, which Cooldown
     * Reduction never shortens, its description at {@code level} and, below its highest rank, the next rank's.
     */
    static List<Component> auraLines(Spell spell, Aura aura, int level) {
        List<Component> lines = new ArrayList<>();
        String description = Language.getInstance().getOrDefault(spell.description());
        lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_AURA).withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_INSTANT));
        lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_AURA_COOLDOWN,
                SpellText.decimal(Aura.COOLDOWN_TICKS / TICKS_PER_SECOND / 60)));
        lines.add(SpellText.fill(description, SpellText.passiveValues(aura.bonus(), level), Map.of(),
                school -> Optional.empty()).withStyle(ChatFormatting.YELLOW));
        if (level < spell.maxLevel()) {
            lines.add(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_NEXT_RANK).withStyle(ChatFormatting.GRAY));
            lines.add(SpellText.fill(description, SpellText.passiveValues(aura.bonus(), level + 1), Map.of(),
                    school -> Optional.empty()).withStyle(ChatFormatting.YELLOW));
        }
        return lines;
    }

    /**
     * The range line: "Melee range" for a melee spell (an enemy in the caster's melee swing, or a hit shape in front of
     * it, RLM-399), "16 block range" for a targeted one, the farthest at rank {@code level} for a spell with a target
     * distance (RLM-543: Charge's 10 blocks, 12 at rank 2), and none for a spell on the caster (Matěj's playtest of
     * 2026-11-01, RLM-542: no "On yourself", Will To Survive reads "Instant", its cooldown and its text).
     */
    static Optional<Component> range(Spell spell, int level) {
        List<SpellEffect> effects = SpellText.allEffects(spell.effects());
        if (spell.targeting() instanceof EnemyTargeting enemy && enemy.melee()
                || effects.stream().anyMatch(MeleeEffect.class::isInstance)) {
            return Optional.of(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_MELEE_RANGE));
        }
        double reach = spell.conditions().targetDistance().map(distance -> distance.maxAt(level))
                .orElse(spell.targeting().reach());
        return reach > 0
                ? Optional.of(Component.translatable(GeneratedTexts.SPELL_TOOLTIP_RANGE, SpellText.decimal(reach)))
                : Optional.empty();
    }

    /**
     * The cost line at {@code level}: "20 Mana" for a cast, "15 Mana per sec" for a channel, and "40 Mana, then 15 per
     * sec" for a channel with an amount up front (RLM-572: Blizzard).
     */
    static Component costLine(Spell spell, SpellCost cost, int level, Component resource) {
        if (spell.cast().type() != SpellCast.Type.CHANNEL) {
            return Component.translatable(GeneratedTexts.SPELL_TOOLTIP_COST, DamageNumbers.format(spell.costAt(level)),
                    resource);
        }
        if (cost.upFront().isPresent()) {
            return Component.translatable(GeneratedTexts.SPELL_TOOLTIP_COST_UP_FRONT,
                    DamageNumbers.format(cost.upFrontAt(level)), DamageNumbers.format(spell.costAt(level)), resource);
        }
        return Component.translatable(GeneratedTexts.SPELL_TOOLTIP_COST_PER_SECOND,
                DamageNumbers.format(spell.costAt(level)), resource);
    }

    /**
     * The cast line: instant, a cast time or a channel, its time after Cast Time Reduction (a channel whose ticks it
     * multiplies keeps its time, RLM-572).
     */
    static Component cast(SpellCast cast, double castTimeReduction) {
        return switch (cast.type()) {
            case INSTANT -> Component.translatable(GeneratedTexts.SPELL_TOOLTIP_INSTANT);
            case CAST_TIME -> Component.translatable(GeneratedTexts.SPELL_TOOLTIP_CAST_TIME,
                    seconds(cast.durationFor(castTimeReduction)));
            case CHANNEL -> Component.translatable(GeneratedTexts.SPELL_TOOLTIP_CHANNEL,
                    seconds(cast.durationFor(castTimeReduction)));
        };
    }

    private static String seconds(int ticks) {
        return SpellText.decimal(ticks / TICKS_PER_SECOND);
    }
}
