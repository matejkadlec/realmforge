package io.github.matejkadlec.realmforge.qa.command;

import com.mojang.brigadier.arguments.LongArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.DynamicCommandExceptionType;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;
import io.github.matejkadlec.realmforge.qa.room.QaRoom;
import io.github.matejkadlec.realmforge.qa.room.QaRooms;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;

/**
 * {@code /qa room}: the hand-designed rooms of {@code art/rooms/} from inside (RLM-781).
 *
 * <ul>
 *   <li>{@code /qa room show <name>}: builds the room and puts you into its doorway in creative mode; with
 *       {@code markers} its structure blocks and jigsaw stay visible, with {@code open} its ceiling is off;
 *   <li>{@code /qa room next}: the same with the next room;
 *   <li>{@code /qa room list}: their names;
 *   <li>{@code /qa room enter}: back into the room as you left it, also after a restart; {@code show} builds it anew;
 *   <li>{@code /qa room save}: saves the room as you changed it, for {@code rf rooms adopt}; refused after
 *       a restart when the room's file was built anew since it was shown;
 *   <li>{@code /qa room leave}: back to where you were.
 * </ul>
 */
final class RoomCommands {
    private static final DynamicCommandExceptionType UNKNOWN = new DynamicCommandExceptionType(name ->
            Component.literal("Unknown room " + name + "; the rooms are " + String.join(", ",
                    QaRoom.files().keySet())));
    private static final SimpleCommandExceptionType NONE = new SimpleCommandExceptionType(Component.literal(
            "No rooms found: this game was not started by Gradle from a checkout with art/rooms"));
    private static final SimpleCommandExceptionType NOT_SHOWN = new SimpleCommandExceptionType(Component.literal(
            "No room stands there; /qa room show <name> builds one"));
    private static final SimpleCommandExceptionType NO_CEILING = new SimpleCommandExceptionType(Component.literal(
            "This room stands without its ceiling, so it cannot be saved; /qa room show <name> builds it anew"));
    private static final DynamicCommandExceptionType REBUILT = new DynamicCommandExceptionType(name ->
            Component.literal("Not saved: " + name + ".nbt in art/rooms was built anew since this room was shown, so its"
                    + " markers may lie elsewhere now. Bring back the file it was shown from to save it, or build the new"
                    + " room with /qa room show " + name + ", which drops your changes"));
    private static final SimpleCommandExceptionType NOT_SAVED = new SimpleCommandExceptionType(Component.literal(
            "The room could not be saved; the log says why"));

    private RoomCommands() {
    }

    static LiteralArgumentBuilder<CommandSourceStack> build() {
        return Commands.literal("room")
                .then(Commands.literal("list").executes(RoomCommands::list))
                .then(Commands.literal("next").executes(RoomCommands::next))
                .then(Commands.literal("enter").executes(RoomCommands::enter))
                .then(Commands.literal("save").executes(RoomCommands::save))
                .then(Commands.literal("leave").executes(context -> {
                    QaRooms.leave(context.getSource().getPlayerOrException());
                    return 1;
                }))
                .then(Commands.literal("show").then(Commands.argument("name", StringArgumentType.word())
                        .suggests((context, builder) -> SharedSuggestionProvider.suggest(QaRoom.files().keySet(),
                                builder))
                        .executes(context -> show(context, QaRooms.Mode.PLAYED))
                        .then(Commands.literal("markers").executes(context -> show(context, QaRooms.Mode.MARKERS)))
                        .then(Commands.literal("open").executes(context -> show(context, QaRooms.Mode.OPEN)))
                        // The same seed draws the same chests and barrels, for the screenshots.
                        .then(Commands.literal("seed").then(Commands.argument("seed", LongArgumentType.longArg())
                                .executes(context -> showSeed(context, QaRooms.Mode.PLAYED))
                                .then(Commands.literal("open")
                                        .executes(context -> showSeed(context, QaRooms.Mode.OPEN)))))));
    }

    private static int list(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        List<String> names = List.copyOf(files().keySet());
        context.getSource().sendSuccess(() -> Component.literal("Rooms: " + String.join(", ", names)), false);
        return names.size();
    }

    private static int show(CommandContext<CommandSourceStack> context, QaRooms.Mode mode)
            throws CommandSyntaxException {
        return show(context, StringArgumentType.getString(context, "name"), mode, level(context).getRandom());
    }

    private static int showSeed(CommandContext<CommandSourceStack> context, QaRooms.Mode mode)
            throws CommandSyntaxException {
        return show(context, StringArgumentType.getString(context, "name"), mode,
                RandomSource.create(LongArgumentType.getLong(context, "seed")));
    }

    private static int next(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        List<String> names = List.copyOf(files().keySet());
        int last = QaRooms.shown(level(context)).map(shown -> names.indexOf(shown.room().name())).orElse(-1);
        return show(context, names.get((last + 1) % names.size()), QaRooms.Mode.PLAYED,
                level(context).getRandom());
    }

    private static int show(CommandContext<CommandSourceStack> context, String name, QaRooms.Mode mode,
            RandomSource random) throws CommandSyntaxException {
        Path file = files().get(name);
        if (file == null) {
            throw UNKNOWN.create(name);
        }
        CommandSourceStack source = context.getSource();
        ServerLevel level = level(context);
        QaRoom room = QaRoom.read(file);
        QaRooms.show(level, room, mode, random);
        if (source.getPlayer() != null) {
            QaRooms.enter(source.getPlayer(), level, room);
        }
        source.sendSuccess(() -> Component.literal(name + ", " + room.size().getX() + " x " + room.size().getY()
                + " x " + room.size().getZ() + ". /qa room next shows the next one, /qa room leave takes you back;"
                + " change what you like and /qa room save keeps it."), false);
        return 1;
    }

    private static int enter(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerLevel level = level(context);
        QaRooms.enter(context.getSource().getPlayerOrException(), level,
                QaRooms.shown(level).orElseThrow(NOT_SHOWN::create).room());
        return 1;
    }

    private static int save(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        CommandSourceStack source = context.getSource();
        ServerLevel level = level(context);
        QaRooms.Shown shown = QaRooms.shown(level).orElseThrow(NOT_SHOWN::create);
        if (shown.mode() == QaRooms.Mode.OPEN) {
            throw NO_CEILING.create();
        }
        if (shown.rebuilt()) {
            throw REBUILT.create(shown.room().name());
        }
        if (!QaRooms.save(level, shown)) {
            throw NOT_SAVED.create();
        }
        String name = shown.room().name();
        source.sendSuccess(() -> Component.literal("Saved " + name + ". An agent takes it in with: uv run rf rooms"
                + " adopt " + name + " --from-world <world>"), false);
        return 1;
    }

    private static ServerLevel level(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        return QaRooms.level(context.getSource().getLevel()).orElseThrow(NONE::create);
    }

    private static Map<String, Path> files() throws CommandSyntaxException {
        Map<String, Path> files = QaRoom.files();
        if (files.isEmpty()) {
            throw NONE.create();
        }
        return files;
    }
}
