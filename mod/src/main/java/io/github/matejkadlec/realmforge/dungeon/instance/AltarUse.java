package io.github.matejkadlec.realmforge.dungeon.instance;

import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import java.util.Optional;
import net.minecraft.network.chat.Component;

/**
 * What using a boss's altar did ({@link InstanceManager#useAltar}).
 *
 * @param outcome what happened
 * @param message what the player reads; empty when the boss came, which needs no words
 */
public record AltarUse(Outcome outcome, Optional<Component> message) {
    static final AltarUse CALLED = new AltarUse(Outcome.CALLED, Optional.empty());
    static final AltarUse SPENT = new AltarUse(Outcome.SPENT,
            Optional.of(Component.translatable(GeneratedTexts.MESSAGE_ALTAR_SPENT)));
    static final AltarUse SILENT = new AltarUse(Outcome.SILENT,
            Optional.of(Component.translatable(GeneratedTexts.MESSAGE_ALTAR_SILENT)));

    static AltarUse needs(Component item) {
        return new AltarUse(Outcome.NEEDS_ITEM,
                Optional.of(Component.translatable(GeneratedTexts.MESSAGE_ALTAR_NEEDS_ITEM, item)));
    }

    public enum Outcome {
        /** The boss came. */
        CALLED,
        /** It called the run's boss before: an altar works once a run. */
        SPENT,
        /** The player does not hold the item that calls the boss. */
        NEEDS_ITEM,
        /** It calls nothing here: no altar of an active run, or not this player's run. */
        SILENT
    }
}
