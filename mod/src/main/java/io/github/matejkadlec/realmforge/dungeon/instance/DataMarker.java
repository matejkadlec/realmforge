package io.github.matejkadlec.realmforge.dungeon.instance;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Locale;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;

/**
 * A data marker of a built room (architecture 15.3, step 3): a structure block in data mode whose metadata names what
 * stands there, the way vanilla's structures mark spots. The builder never places it ({@link InstanceBuilder}); the
 * plot keeps its kind and where it was, but for a chest marker the run drops.
 *
 * @param kind what stands there
 * @param room its room, an index into the layout's rooms
 * @param pos where it is, relative to the plot's origin
 */
public record DataMarker(Kind kind, int room, BlockPos pos) {
    public static final Codec<DataMarker> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Kind.CODEC.fieldOf("kind").forGetter(DataMarker::kind),
            Codec.INT.fieldOf("room").forGetter(DataMarker::room),
            BlockPos.CODEC.fieldOf("pos").forGetter(DataMarker::pos)
    ).apply(instance, DataMarker::new));

    /** The names a marker may have; content validation knows the same ones ({@code rooms/check.py}). */
    public enum Kind implements StringRepresentable {
        /** Where players arrive, in the entrance room; without one the builder finds a spot there. */
        ENTRANCE,
        /** Where the way out stands (W4d). */
        EXIT,
        /** A spot where the dungeon's encounters put a mob (W6). */
        MOB,
        /**
         * A chest spot: a chest like one the room's template holds (RLM-736). Its dungeon's chance tables decide
         * whether a run keeps it, and a kept one becomes a loot container that faces the room's middle
         * ({@link InstanceBuilder#placeChests}).
         */
        CHEST,
        /**
         * The reward chest's spot (RLM-744): in the room that ends the run, the chest that holds its dungeon type's
         * reward and that every run keeps; in any other room a {@link #CHEST}.
         */
        REWARD,
        /**
         * Where the boss of a lair stands, its feet in this cell (RLM-741): from the start, or once a player calls it
         * at the {@link #ALTAR}. The cell stays air.
         */
        BOSS,
        /** The altar that calls the lair's boss (RLM-741); air in a dungeon whose boss nobody calls. */
        ALTAR;

        public static final Codec<Kind> CODEC = StringRepresentable.fromEnum(Kind::values);

        /** Whether a run puts a chest there. */
        public boolean isChest() {
            return this == CHEST || this == REWARD;
        }

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }

        /** The kind a marker's metadata names, if it names one. */
        public static Optional<Kind> byName(String name) {
            for (Kind kind : values()) {
                if (kind.getSerializedName().equals(name)) {
                    return Optional.of(kind);
                }
            }
            return Optional.empty();
        }
    }
}
