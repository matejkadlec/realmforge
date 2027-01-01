package io.github.matejkadlec.realmforge.client.screen;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.client.screen.CompassList.Group;
import io.github.matejkadlec.realmforge.client.screen.CompassList.Place;
import io.github.matejkadlec.realmforge.client.screen.CompassList.Row;
import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import java.util.List;
import net.minecraft.resources.Identifier;
import org.junit.jupiter.api.Test;

/** RLM-319: what the Wayfarer's Compass's window lists. */
class CompassListTest {
    private static final Identifier DUNGEONS = Realmforge.id("dungeons");
    private static final Identifier TOWERS = Realmforge.id("towers");
    private static final Identifier ICON = Identifier.withDefaultNamespace("bone");
    private static final CompassList LIST = new CompassList(
            List.of(new Group(TOWERS, "Towers", 2, ICON), new Group(Realmforge.id("villages"), "Villages", 3, ICON),
                    new Group(DUNGEONS, "Dungeons", 1, ICON)),
            List.of(place("tome_tower", "Tome Tower", TOWERS), place("spider_cave", "Spider Cave", DUNGEONS),
                    place("catacombs", "Catacombs", DUNGEONS)));

    private static Place place(String id, String title, Identifier group) {
        return new Place(Realmforge.id(id), title, group);
    }

    private static List<String> titles(Identifier group, String typed) {
        return LIST.rows(group, typed, title -> "Nearest of " + title).stream().map(Row::title).toList();
    }

    @Test
    void onlyGroupsWithAPlaceHereAreListedInTheirOrder() {
        assertEquals(List.of("Dungeons", "Towers"), LIST.groups().stream().map(Group::title).toList());
        assertEquals(2, LIST.count(DUNGEONS));
        assertEquals(3, LIST.count(null));
    }

    @Test
    void aGroupOpensWithTheLineForAllOfIt() {
        assertEquals(List.of("Nearest of Dungeons", "Catacombs", "Spider Cave"), titles(DUNGEONS, ""));
        assertEquals(CompassGoal.group(DUNGEONS), LIST.rows(DUNGEONS, "", title -> title).getFirst().goal());
        assertEquals(List.of("Tome Tower"), titles(TOWERS, ""), "a single place needs no such line");
        assertEquals(List.of("Catacombs", "Spider Cave", "Tome Tower"), titles(null, ""), "nor do all of them");
    }

    @Test
    void whatIsTypedFitsWordsOfThePlaceOrItsGroup() {
        assertEquals(List.of("Spider Cave"), titles(null, "CAVE"));
        assertEquals(List.of("Spider Cave"), titles(null, " cave  sp"));
        assertEquals(List.of("Catacombs", "Spider Cave"), titles(null, "dungeon"));
        assertEquals(List.of("Catacombs"), titles(DUNGEONS, "cata"));
        assertEquals(List.of(), titles(TOWERS, "cata"));
    }
}
