package io.github.matejkadlec.realmforge.dungeon.plan;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * What a room holds that the planner goes by (RLM-364), counted by {@code rf gen} in its template.
 *
 * @param spawners its mob spawners, which make a combat room a fight ({@link DungeonRoom#pace})
 * @param chests its chests, trapped ones included, and its {@code chest} markers (RLM-736): the planner ends the main
 *     path in the room with the most, and a branch in a room with at least {@link DungeonRoom#TREASURE_CHESTS} where no
 *     treasure room fits
 * @param hazard whether it holds lava a player reaches, TNT or a dispenser: the planner keeps it from the start of the
 *     main path, from right before a fight and from other hazards
 */
public record RoomContents(int spawners, int chests, boolean hazard) {
    /** A room without spawners, chests and hazards. */
    public static final RoomContents NONE = new RoomContents(0, 0, false);

    public static final Codec<RoomContents> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(0, 256).optionalFieldOf("spawners", 0).forGetter(RoomContents::spawners),
            Codec.intRange(0, 256).optionalFieldOf("chests", 0).forGetter(RoomContents::chests),
            Codec.BOOL.optionalFieldOf("hazard", false).forGetter(RoomContents::hazard)
    ).apply(instance, RoomContents::new));
}
