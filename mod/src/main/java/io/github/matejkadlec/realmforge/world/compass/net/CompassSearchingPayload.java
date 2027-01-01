package io.github.matejkadlec.realmforge.world.compass.net;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import io.netty.buffer.ByteBuf;
import java.util.Optional;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/**
 * Server to client: the player's Wayfarer's Compass started a search, or ended it (architecture 15.7, 17.3), for the line
 * under the crosshair. What a search found arrives with the compass itself.
 *
 * @param goal what it searches for; empty once no search runs
 */
public record CompassSearchingPayload(Optional<CompassGoal> goal) implements CustomPacketPayload {
    public static final Type<CompassSearchingPayload> TYPE = new Type<>(Realmforge.id("compass_searching"));
    public static final StreamCodec<ByteBuf, CompassSearchingPayload> STREAM_CODEC =
            CompassGoal.STREAM_CODEC.apply(ByteBufCodecs::optional)
                    .map(CompassSearchingPayload::new, CompassSearchingPayload::goal);

    @Override
    public Type<CompassSearchingPayload> type() {
        return TYPE;
    }
}
