package io.github.matejkadlec.realmforge.world;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class MonsterCapTest {
    @Test
    void onePlayerHasTheWholeCap() {
        assertEquals(50, MonsterCap.limit(50, 289));
        assertEquals(70, MonsterCap.limit(MonsterCap.VANILLA, 289), "vanilla's number gives vanilla's limit");
    }

    @Test
    void playersApartHaveTheCapEachAndPlayersTogetherShareIt() {
        assertEquals(100, MonsterCap.limit(50, 2 * 289), "two players far apart");
        assertEquals(75, MonsterCap.limit(50, 289 + 145), "half of the second player's chunks are the first one's");
    }

    @Test
    void fewChunksRoundDown() {
        assertEquals(0, MonsterCap.limit(50, 0), "a level without players");
        assertEquals(0, MonsterCap.limit(50, 5));
        assertEquals(1, MonsterCap.limit(50, 6));
        assertEquals(49, MonsterCap.limit(50, 288));
    }
}
