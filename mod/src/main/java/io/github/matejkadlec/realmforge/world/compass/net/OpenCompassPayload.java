package io.github.matejkadlec.realmforge.world.compass.net;

import io.github.matejkadlec.realmforge.Realmforge;
import io.netty.buffer.ByteBuf;
import java.util.List;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/**
 * Server to client: the player used their Wayfarer's Compass, so its window opens (architecture 15.7, 17.3). Only the
 * server knows what its world generator places.
 *
 * @param places the {@code realmforge:world_structure} entries the player's dimension can hold
 */
public record OpenCompassPayload(List<Identifier> places) implements CustomPacketPayload {
    public static final Type<OpenCompassPayload> TYPE = new Type<>(Realmforge.id("open_compass"));
    public static final StreamCodec<ByteBuf, OpenCompassPayload> STREAM_CODEC =
            Identifier.STREAM_CODEC.<List<Identifier>>apply(ByteBufCodecs.list())
                    .map(OpenCompassPayload::new, OpenCompassPayload::places);

    @Override
    public Type<OpenCompassPayload> type() {
        return TYPE;
    }
}
