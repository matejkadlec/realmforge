package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.function.UnaryOperator;
import javax.annotation.Nullable;
import net.minecraft.resources.Identifier;

/**
 * What the Wayfarer's Compass's window lists (RLM-319, architecture 15.7): the groups that have a place in the player's
 * dimension, and the places of the group picked whose name fits what is typed. Pure logic: JUnit covers it.
 *
 * @param groups the groups, in their order
 * @param places the places, by title
 */
public record CompassList(List<Group> groups, List<Place> places) {
    /** A group with the places it has here; {@code icon} is an item's id. */
    public record Group(Identifier id, String title, int order, Identifier icon) {
    }

    /** A place, its title in the player's language. */
    public record Place(Identifier id, String title, Identifier group) {
    }

    /** A line of the list. */
    public record Row(CompassGoal goal, String title) {
    }

    public CompassList {
        places = places.stream().sorted(Comparator.comparing(Place::title, String.CASE_INSENSITIVE_ORDER)).toList();
        List<Identifier> used = places.stream().map(Place::group).distinct().toList();
        groups = groups.stream().filter(group -> used.contains(group.id()))
                .sorted(Comparator.comparingInt(Group::order)).toList();
    }

    /** How many places {@code group} has here; null counts all. */
    public int count(@Nullable Identifier group) {
        return (int) places.stream().filter(place -> group == null || place.group().equals(group)).count();
    }

    /**
     * The places of {@code group} (null for every group) that fit {@code typed}: each word typed is in the place's or its
     * group's title, in any order and case. A group without anything typed opens with the line that stands for all of it.
     *
     * @param nearestOfAll the text of that line, from the group's title
     */
    public List<Row> rows(@Nullable Identifier group, String typed, UnaryOperator<String> nearestOfAll) {
        String[] words = typed.toLowerCase(Locale.ROOT).trim().split("\\s+");
        List<Row> rows = new ArrayList<>();
        if (group != null && typed.isBlank()) {
            groups.stream().filter(each -> each.id().equals(group) && count(group) > 1).forEach(each ->
                    rows.add(new Row(CompassGoal.group(group), nearestOfAll.apply(each.title()))));
        }
        for (Place place : places) {
            if ((group == null || place.group().equals(group)) && fits(place, words)) {
                rows.add(new Row(CompassGoal.place(place.id()), place.title()));
            }
        }
        return rows;
    }

    private boolean fits(Place place, String[] words) {
        String groupTitle = groups.stream().filter(group -> group.id().equals(place.group())).map(Group::title)
                .findFirst().orElse("");
        String text = (place.title() + " " + groupTitle).toLowerCase(Locale.ROOT);
        for (String word : words) {
            if (!text.contains(word)) {
                return false;
            }
        }
        return true;
    }
}
