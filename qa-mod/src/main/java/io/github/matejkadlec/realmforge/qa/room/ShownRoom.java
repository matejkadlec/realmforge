package io.github.matejkadlec.realmforge.qa.room;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.github.matejkadlec.realmforge.dungeon.instance.RoomPlacement;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import java.util.List;
import java.util.Optional;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/**
 * Which room stands at {@link QaRooms#ORIGIN}, and how, saved with the instance level: what Matěj changed in it is
 * saved there too, so {@code /qa room save} and {@code enter} still find it after a restart. The digest of its template's file
 * says whether that is still the one that was placed (RLM-785).
 */
public final class ShownRoom extends SavedData {
    public static final Codec<ShownRoom> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("room").forGetter(shown -> shown.name),
            Codec.stringResolver(QaRooms.Mode::name, QaRooms.Mode::valueOf).fieldOf("mode")
                    .forGetter(shown -> shown.mode),
            // A world from before RLM-785 has none, and its room is taken for the one in the file, as it was then.
            Codec.STRING.optionalFieldOf("digest").forGetter(shown -> shown.digest),
            RoomPlacement.Swap.CODEC.listOf().optionalFieldOf("dropped", List.of()).forGetter(shown -> shown.dropped)
    ).apply(instance, ShownRoom::new));
    public static final SavedDataType<ShownRoom> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(RealmforgeQa.MOD_ID, "shown_room"),
            () -> new ShownRoom("", QaRooms.Mode.PLAYED, Optional.empty(), List.of()), CODEC);

    private final String name;
    private final QaRooms.Mode mode;
    private final Optional<String> digest;
    private final List<RoomPlacement.Swap> dropped;
    /** The room as it was placed; after a restart it is read again from its file, which may have been built anew. */
    private Optional<QaRoom> room = Optional.empty();

    private ShownRoom(String name, QaRooms.Mode mode, Optional<String> digest,
            List<RoomPlacement.Swap> dropped) {
        this.name = name;
        this.mode = mode;
        this.digest = digest;
        this.dropped = List.copyOf(dropped);
    }

    ShownRoom(QaRooms.Shown shown) {
        this(shown.room().name(), shown.mode(), Optional.of(shown.room().digest()), shown.dropped());
        room = Optional.of(shown.room());
    }

    /** The room that stands there, or empty when its file is gone. */
    public Optional<QaRooms.Shown> shown() {
        if (room.isPresent()) {
            return Optional.of(new QaRooms.Shown(room.get(), mode, false, dropped));
        }
        Optional<QaRoom> read = Optional.ofNullable(QaRoom.files().get(name)).map(QaRoom::read);
        // Kept only when it is the one that was placed: the right file may still come back.
        room = read.filter(this::isPlaced);
        return read.map(found -> new QaRooms.Shown(found, mode, !isPlaced(found), dropped));
    }

    private boolean isPlaced(QaRoom found) {
        return digest.isEmpty() || digest.get().equals(found.digest());
    }
}
