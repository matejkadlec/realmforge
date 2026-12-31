package io.github.matejkadlec.realmforge.dungeon.instance;

import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import java.util.Optional;
import net.minecraft.network.chat.Component;

/**
 * The timer of a run opened through a dungeon portal (W4d, architecture 15.5): the warnings before it runs out and the
 * time a completed run has left.
 */
public final class PortalTimer {
    private static final long SECOND = 20L;
    private static final long MINUTE = 60L * SECOND;

    /**
     * A completed run closes this long after its goal is done, however much time it had left: 10 minutes, since its
     * players can leave at any time with {@code /instance leave} (Matěj, 2026-12-31; 5 minutes before).
     */
    public static final long COMPLETED_TICKS = 10L * MINUTE;

    private PortalTimer() {
    }

    /**
     * The warning to send when a run has {@code ticksLeft} ticks before it closes: 5, 3 and 1 minutes and 30 seconds
     * before, then every second from 10 seconds down to 1 (Matěj, 2026-12-31); none at any other time.
     */
    public static Optional<Component> warning(long ticksLeft) {
        if (ticksLeft == 5L * MINUTE || ticksLeft == 3L * MINUTE) {
            return Optional.of(Component.translatable(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_MINUTES,
                    ticksLeft / MINUTE));
        }
        if (ticksLeft == MINUTE) {
            return Optional.of(Component.translatable(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_1_MINUTE));
        }
        if (ticksLeft == SECOND) {
            return Optional.of(Component.translatable(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_1_SECOND));
        }
        boolean countdown = ticksLeft > 0 && ticksLeft <= 10L * SECOND && ticksLeft % SECOND == 0;
        if (countdown || ticksLeft == 30L * SECOND) {
            return Optional.of(Component.translatable(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_SECONDS,
                    ticksLeft / SECOND));
        }
        return Optional.empty();
    }
}
