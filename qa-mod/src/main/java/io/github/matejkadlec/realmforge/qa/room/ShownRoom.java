package io.github.matejkadlec.realmforge.qa.room;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import java.nio.file.Path;
import java.util.Optional;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/**
 * Which room stands at {@link QaRooms#ORIGIN}, and how, saved with the instance level: what Matěj changed in it is
 * saved there too, so {@code /qa room save} and {@code enter} still find it after a restart.
 */
public final class ShownRoom extends SavedData {
    public static final Codec<ShownRoom> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("room").forGetter(shown -> shown.name),
            Codec.stringResolver(QaRooms.Mode::name, QaRooms.Mode::valueOf).fieldOf("mode")
                    .forGetter(shown -> shown.mode)
    ).apply(instance, ShownRoom::new));
    public static final SavedDataType<ShownRoom> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(RealmforgeQa.MOD_ID, "shown_room"),
            () -> new ShownRoom("", QaRooms.Mode.PLAYED), CODEC);

    private final String name;
    private final QaRooms.Mode mode;
    /** The room as it was placed; after a restart it is read again from its file, which may have been built anew. */
    private Optional<QaRoom> room = Optional.empty();

    private ShownRoom(String name, QaRooms.Mode mode) {
        this.name = name;
        this.mode = mode;
    }

    ShownRoom(QaRooms.Shown shown) {
        this(shown.room().name(), shown.mode());
        room = Optional.of(shown.room());
    }

    /** The room that stands there, or empty when its file is gone. */
    public Optional<QaRooms.Shown> shown() {
        if (room.isEmpty()) {
            Path file = QaRoom.files().get(name);
            room = Optional.ofNullable(file).map(QaRoom::read);
        }
        return room.map(found -> new QaRooms.Shown(found, mode));
    }
}
