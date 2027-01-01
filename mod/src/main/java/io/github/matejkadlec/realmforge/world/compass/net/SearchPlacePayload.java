package io.github.matejkadlec.realmforge.world.compass.net;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/**
 * Client to server: the player picked what their Wayfarer's Compass searches for (architecture 15.7, 17.3). An intent:
 * {@code WayfarersCompass} checks it on the server.
 *
 * @param goal the place, or the group of places
 * @param another whether the ones the compass found before for the same goal are passed over
 */
public record SearchPlacePayload(CompassGoal goal, boolean another) implements CustomPacketPayload {
    public static final Type<SearchPlacePayload> TYPE = new Type<>(Realmforge.id("search_place"));
    public static final StreamCodec<ByteBuf, SearchPlacePayload> STREAM_CODEC = StreamCodec.composite(
            CompassGoal.STREAM_CODEC, SearchPlacePayload::goal,
            ByteBufCodecs.BOOL, SearchPlacePayload::another,
            SearchPlacePayload::new);

    @Override
    public Type<SearchPlacePayload> type() {
        return TYPE;
    }
}
