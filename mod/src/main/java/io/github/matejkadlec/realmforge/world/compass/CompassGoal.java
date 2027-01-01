package io.github.matejkadlec.realmforge.world.compass;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;

/**
 * What a player asks the Wayfarer's Compass for: one place ({@link WorldStructure}), or the nearest place of a whole
 * group ({@link StructureGroup}).
 *
 * @param wholeGroup whether {@code id} is a group's
 * @param id the place's or the group's id
 */
public record CompassGoal(boolean wholeGroup, Identifier id) {
    public static final MapCodec<CompassGoal> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                    Codec.BOOL.optionalFieldOf("whole_group", false).forGetter(CompassGoal::wholeGroup),
                    Identifier.CODEC.fieldOf("goal").forGetter(CompassGoal::id))
            .apply(instance, CompassGoal::new));
    public static final StreamCodec<ByteBuf, CompassGoal> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.BOOL, CompassGoal::wholeGroup,
            Identifier.STREAM_CODEC, CompassGoal::id,
            CompassGoal::new);

    public static CompassGoal place(Identifier place) {
        return new CompassGoal(false, place);
    }

    public static CompassGoal group(Identifier group) {
        return new CompassGoal(true, group);
    }
}
