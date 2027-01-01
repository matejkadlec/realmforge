package io.github.matejkadlec.realmforge.world.compass.net;

import io.github.matejkadlec.realmforge.Realmforge;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Client to server: the player's Wayfarer's Compass shall point nowhere (architecture 15.7, 17.3). */
public record ClearCompassPayload() implements CustomPacketPayload {
    public static final ClearCompassPayload INSTANCE = new ClearCompassPayload();
    public static final Type<ClearCompassPayload> TYPE = new Type<>(Realmforge.id("clear_compass"));
    public static final StreamCodec<ByteBuf, ClearCompassPayload> STREAM_CODEC = StreamCodec.unit(INSTANCE);

    @Override
    public Type<ClearCompassPayload> type() {
        return TYPE;
    }
}
