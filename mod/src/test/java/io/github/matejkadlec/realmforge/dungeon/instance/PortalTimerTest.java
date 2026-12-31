package io.github.matejkadlec.realmforge.dungeon.instance;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import java.util.Optional;
import net.minecraft.network.chat.Component;
import org.junit.jupiter.api.Test;

class PortalTimerTest {
    @Test
    void warningsComeFiveThreeAndOneMinutesAndThirtySecondsBeforeTheInstanceCloses() {
        assertEquals(warning(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_MINUTES, 5L), PortalTimer.warning(6000));
        assertEquals(warning(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_MINUTES, 3L), PortalTimer.warning(3600));
        assertEquals(warning(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_1_MINUTE), PortalTimer.warning(1200));
        assertEquals(warning(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_SECONDS, 30L), PortalTimer.warning(600));
    }

    @Test
    void theLastTenSecondsAreCountedDown() {
        for (long seconds = 10; seconds >= 2; seconds--) {
            assertEquals(warning(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_SECONDS, seconds),
                    PortalTimer.warning(seconds * 20), seconds + " seconds left");
        }
        assertEquals(warning(GeneratedTexts.MESSAGE_INSTANCE_CLOSES_IN_1_SECOND), PortalTimer.warning(20));
    }

    @Test
    void noWarningComesAtAnyOtherTime() {
        for (long left : new long[] {12_000, 6001, 5999, 3601, 2400, 1201, 1199, 601, 400, 220, 201, 199, 21, 19, 1, 0,
                -20, 36_000}) {
            assertEquals(Optional.empty(), PortalTimer.warning(left), left + " ticks left");
        }
    }

    @Test
    void aCompletedRunHasTenMinutesLeft() {
        assertEquals(12_000L, PortalTimer.COMPLETED_TICKS);
    }

    private static Optional<Component> warning(String key, Object... args) {
        return Optional.of(Component.translatable(key, args));
    }
}
