package io.github.matejkadlec.realmforge.qa.room;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomContainers;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.JigsawBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.Vec3;

/**
 * A hand-designed room of {@code art/rooms/} (RLM-781): the template a script of the room kit wrote and the views its
 * designer named, read from the repository each time, so a room built anew shows without a restart of the game.
 *
 * @param name     the room's name, its file's
 * @param size     its size in blocks
 * @param template what it is made of
 * @param blocks   every cell's state, by its position in the room
 * @param doors    its doorways, in the order of their cells
 * @param views    the cameras the room's script names
 * @param cut      the height from which on the view from above leaves the room out, when the script names one
 * @param containers what a run draws from its chests and barrels, when the room has chance tables of its own
 * @param digest   the SHA-256 of its template's file, which tells whether the file was built anew since
 */
public record QaRoom(String name, Vec3i size, StructureTemplate template, Map<BlockPos, BlockState> blocks,
        List<Door> doors, List<View> views, OptionalInt cut, RoomContainers containers, String digest) {
    /** The repository's {@code art/rooms}, which {@code qa-mod/build.gradle} hands to every dev run. */
    public static final String FOLDER_PROPERTY = "realmforge_qa.rooms";
    /** A standing player's eyes above their feet. */
    public static final double EYES = 1.62;
    /** Half the height the view from above sees of a block's distance: the tangent of half its field of view, 70. */
    private static final double ABOVE_REACH = Math.tan(Math.toRadians(35));

    /** A camera: from {@code eye} to {@code at}, in the room's coordinates. */
    public record View(String name, Vec3 eye, Vec3 at, int fov) {
        static final int FOV = 70;
    }

    /**
     * A doorway: the cell of its jigsaw in the middle of its bottom row, the side of the room it opens to, and its size,
     * which the kit writes into the jigsaw's name ({@code realmforge:door} for three by three, {@code
     * realmforge:door_5x4} for another; {@code rooms/connectors.py}).
     */
    public record Door(BlockPos pos, Direction side, int width, int height) {
        private static final Pattern SIZED = Pattern.compile("realmforge:door_(\\d+)x(\\d+)");

        static Door of(BlockPos pos, Direction side, String name) {
            Matcher size = SIZED.matcher(name);
            return size.matches()
                    ? new Door(pos, side, Integer.parseInt(size.group(1)), Integer.parseInt(size.group(2)))
                    : new Door(pos, side, 3, 3);
        }

        /** Every cell of the opening, in the room's outermost layer. */
        public List<BlockPos> cells() {
            Direction across = side.getClockWise();
            List<BlockPos> cells = new ArrayList<>();
            for (int along = -(width / 2); along <= width / 2; along++) {
                for (int up = 0; up < height; up++) {
                    cells.add(pos.relative(across, along).above(up));
                }
            }
            return cells;
        }
    }

    private static Optional<Path> folder() {
        return Optional.ofNullable(System.getProperty(FOLDER_PROPERTY)).map(Path::of).filter(Files::isDirectory);
    }

    /** Every room's name by its file, the realms' folders in order, the kit's sample last. */
    public static Map<String, Path> files() {
        Map<String, Path> found = new LinkedHashMap<>();
        folder().ifPresent(folder -> {
            try (Stream<Path> paths = Files.walk(folder, 2)) {
                paths.filter(path -> path.toString().endsWith(".nbt"))
                        .sorted(Comparator.comparing((Path path) -> path.getParent().endsWith("samples"))
                                .thenComparing(Path::toString))
                        .forEach(path -> found.put(nameOf(path), path));
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        });
        return found;
    }

    private static String nameOf(Path path) {
        String file = path.getFileName().toString();
        return file.substring(0, file.length() - ".nbt".length());
    }

    /** What a room's template cannot say, its cameras and its cut among it: the {@code .json} beside it. */
    public static Path viewsOf(Path file) {
        return file.resolveSibling(nameOf(file) + ".json");
    }

    /** Reads a room; an unreadable file is an error, as the pipeline wrote it. */
    public static QaRoom read(Path file) {
        try {
            byte[] bytes = Files.readAllBytes(file);
            CompoundTag tag = NbtIo.readCompressed(new ByteArrayInputStream(bytes), NbtAccounter.unlimitedHeap());
            StructureTemplate template = new StructureTemplate();
            template.load(BuiltInRegistries.BLOCK, tag);
            // The kit writes one palette, no variants.
            List<BlockState> palette = tag.getListOrEmpty("palette").compoundStream()
                    .map(state -> NbtUtils.readBlockState(BuiltInRegistries.BLOCK, state)).toList();
            Map<BlockPos, BlockState> blocks = new HashMap<>();
            List<Door> doors = new ArrayList<>();
            tag.getListOrEmpty("blocks").compoundStream().forEach(block -> {
                ListTag at = block.getListOrEmpty("pos");
                BlockPos pos = new BlockPos(at.getIntOr(0, 0), at.getIntOr(1, 0), at.getIntOr(2, 0));
                BlockState state = palette.get(block.getIntOr("state", 0));
                blocks.put(pos, state);
                if (state.is(Blocks.JIGSAW)) {
                    doors.add(Door.of(pos, JigsawBlock.getFrontFacing(state),
                            block.getCompoundOrEmpty("nbt").getStringOr("name", "")));
                }
            });
            doors.sort(Comparator.comparing(Door::pos));
            List<View> views = new ArrayList<>();
            OptionalInt cut = OptionalInt.empty();
            RoomContainers containers = RoomContainers.NONE;
            Path json = viewsOf(file);
            if (Files.isRegularFile(json)) {
                JsonObject data = JsonParser.parseString(Files.readString(json)).getAsJsonObject();
                for (JsonElement element : data.getAsJsonArray("cameras")) {
                    JsonObject view = element.getAsJsonObject();
                    views.add(new View(view.get("name").getAsString(), vector(view.getAsJsonArray("eye")),
                            vector(view.getAsJsonArray("at")), view.get("fov").getAsInt()));
                }
                if (data.has("cut")) {
                    cut = OptionalInt.of(data.get("cut").getAsInt());
                }
                if (data.has("containers")) {
                    containers = RoomContainers.CODEC.parse(JsonOps.INSTANCE, data.get("containers")).getOrThrow();
                }
            }
            return new QaRoom(nameOf(file), template.getSize(), template, blocks, doors, views, cut, containers,
                    sha256(bytes));
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static String sha256(byte[] bytes) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("every Java has SHA-256", e);
        }
    }

    private static Vec3 vector(JsonArray array) {
        return new Vec3(array.get(0).getAsDouble(), array.get(1).getAsDouble(), array.get(2).getAsDouble());
    }

    /** The room's first doorway, or empty for a room without one. */
    public Optional<Door> door() {
        return doors.stream().findFirst();
    }

    /** From which height on the view from above leaves the room out: the script's, else above the doorway's wall. */
    public int openFrom() {
        return cut.orElseGet(() -> Math.min(size.getY() - 1, door().map(door -> door.pos().getY() + 5).orElse(6)));
    }

    /**
     * The views every room gets: from the doorway, from the middle to the four sides, from the floor nearest each
     * corner to the middle, straight up, the script's own, and last the one from above with the ceiling off.
     */
    public List<View> allViews() {
        List<View> all = new ArrayList<>();
        door().ifPresent(door -> {
            Vec3 eye = eyes(door.pos());
            all.add(new View("door", eye, eye.relative(door.side().getOpposite(), 10), View.FOV));
        });
        double midX = size.getX() / 2.0;
        double midZ = size.getZ() / 2.0;
        Optional<BlockPos> middle = standNear(midX, midZ);
        middle.ifPresent(pos -> {
            Vec3 eye = eyes(pos);
            for (Direction side : Direction.Plane.HORIZONTAL) {
                all.add(new View("middle-" + side.getName(), eye, eye.relative(side, 10), View.FOV));
            }
            for (boolean south : new boolean[] {false, true}) {
                for (boolean east : new boolean[] {false, true}) {
                    standNear(east ? size.getX() : 0, south ? size.getZ() : 0).ifPresent(corner -> all.add(new View(
                            "corner-" + (south ? "south" : "north") + (east ? "east" : "west"), eyes(corner),
                            eye.add(0, 1, 0), View.FOV)));
                }
            }
            all.add(new View("up", eye, eye.add(0, 10, 0), View.FOV));
        });
        all.addAll(views);
        double height = Math.max(size.getZ() + 2, (size.getX() + 2) * 9 / 16.0) / 2 / ABOVE_REACH;
        Vec3 eye = new Vec3(midX, openFrom() + height, midZ);
        all.add(new View(ABOVE, eye, eye.add(0, -10, 0), View.FOV));
        return all;
    }

    /** The view from above, which is taken with the room's ceiling off. */
    public static final String ABOVE = "above";

    private static Vec3 eyes(BlockPos feet) {
        return Vec3.atBottomCenterOf(feet).add(0, EYES, 0);
    }

    /**
     * The cell a player can stand in that lies nearest to a point of the room seen from above, of the floors that lie
     * about as high as the doorway: a ledge far above them is no place to look from.
     */
    private Optional<BlockPos> standNear(double x, double z) {
        int floor = door().map(door -> door.pos().getY()).orElse(1);
        return blocks.keySet().stream().filter(this::stands).min(Comparator
                .comparingDouble((BlockPos pos) -> Math.hypot(pos.getX() + 0.5 - x, pos.getZ() + 0.5 - z)
                        + 2.0 * Math.max(0, Math.abs(pos.getY() - floor) - LEVELS))
                .thenComparingInt(BlockPos::getY).thenComparing(Comparator.naturalOrder()));
    }

    /** How far a room's floors may lie above or below its doorway before a view from them counts as one from a ledge. */
    private static final int LEVELS = 4;

    private boolean stands(BlockPos pos) {
        return clear(pos) && clear(pos.above()) && blocks.containsKey(pos.below()) && !clear(pos.below());
    }

    private boolean clear(BlockPos pos) {
        BlockState state = blocks.get(pos);
        return state != null && (state.is(Blocks.JIGSAW) || state.is(Blocks.STRUCTURE_BLOCK)
                || state.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO).isEmpty());
    }
}
