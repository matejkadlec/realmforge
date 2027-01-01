package io.github.matejkadlec.realmforge.world.compass;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.GlobalPos;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.ChunkPos;

/**
 * What a Wayfarer's Compass points at, its data component {@code realmforge:compass_target} (architecture 15.7). The
 * needle itself follows vanilla's {@code minecraft:lodestone_tracker}, set with it ({@link WayfarersCompass}).
 *
 * @param goal what the player asked for
 * @param place the place found, a {@link WorldStructure}'s id: the goal itself, or one of the goal's group
 * @param position where it is
 * @param found the chunks ({@link ChunkPos#pack()}) of every one found for this goal so far, the current one last, which
 *     "Find Another" passes over; at most {@value #MAX_FOUND}
 */
public record CompassTarget(CompassGoal goal, Identifier place, GlobalPos position, List<Long> found) {
    /** How many finds are remembered: past that, the oldest may be found again. */
    public static final int MAX_FOUND = 64;

    public static final Codec<CompassTarget> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                    CompassGoal.MAP_CODEC.forGetter(CompassTarget::goal),
                    Identifier.CODEC.fieldOf("place").forGetter(CompassTarget::place),
                    GlobalPos.CODEC.fieldOf("position").forGetter(CompassTarget::position),
                    Codec.LONG.sizeLimitedListOf(MAX_FOUND).fieldOf("found").forGetter(CompassTarget::found))
            .apply(instance, CompassTarget::new));
    public static final StreamCodec<ByteBuf, CompassTarget> STREAM_CODEC = StreamCodec.composite(
            CompassGoal.STREAM_CODEC, CompassTarget::goal,
            Identifier.STREAM_CODEC, CompassTarget::place,
            GlobalPos.STREAM_CODEC, CompassTarget::position,
            ByteBufCodecs.LONG.apply(ByteBufCodecs.list(MAX_FOUND)), CompassTarget::found,
            CompassTarget::new);

    public CompassTarget {
        found = List.copyOf(found);
    }

    /** {@code before} with {@code chunk} added at the end, without the oldest where that is one too many. */
    static List<Long> remembering(List<Long> before, ChunkPos chunk) {
        List<Long> found = new ArrayList<>(before);
        found.add(chunk.pack());
        return found.subList(Math.max(0, found.size() - MAX_FOUND), found.size());
    }
}
