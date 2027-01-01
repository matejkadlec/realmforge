package io.github.matejkadlec.realmforge.dungeon.instance;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomRole;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.util.Mth;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.Vec3;

/**
 * What to build in a plot: the rooms in placement order, the entrance first, and the block an arriving player looks
 * at (the way on), relative to the plot's origin. Where players arrive comes from the entrance room's entrance marker,
 * or the builder finds a spot there ({@link SpawnFinder}). A layout planned from a dungeon type also knows the room
 * that ends it; a test layout has none.
 */
public record InstanceLayout(List<RoomPlacement> rooms, Optional<BlockPos> lookAt, Optional<Ending> ending) {
    public static final Codec<InstanceLayout> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            RoomPlacement.CODEC.listOf().fieldOf("rooms").forGetter(InstanceLayout::rooms),
            BlockPos.CODEC.optionalFieldOf("look_at").forGetter(InstanceLayout::lookAt),
            Ending.CODEC.optionalFieldOf("ending").forGetter(InstanceLayout::ending)
    ).apply(instance, InstanceLayout::new));

    public InstanceLayout {
        if (rooms.isEmpty()) {
            throw new IllegalArgumentException("an instance layout needs at least one room");
        }
        rooms = List.copyOf(rooms);
        int count = rooms.size();
        if (ending.isPresent() && ending.get().room() >= count) {
            throw new IllegalArgumentException("room " + ending.get().room() + " ends a layout of " + count);
        }
    }

    /** A layout that no room ends. */
    public InstanceLayout(List<RoomPlacement> rooms, Optional<BlockPos> lookAt) {
        this(rooms, lookAt, Optional.empty());
    }

    /**
     * The room that ends the main path (RLM-744). In a treasury, opening a container completes the run
     * ({@link InstanceManager#useContainer}).
     *
     * @param room its index in {@link InstanceLayout#rooms}
     * @param role what it is: a treasury or the boss's lair
     * @param reward the loot table of the reward chest, the one at its {@code reward} marker; empty for a dungeon type
     *               without a reward, whose chest there is one like the room's others
     * @param boss the boss of a lair, whose death completes the run ({@link InstanceManager#bossDied}, RLM-741); empty
     *             for a treasury
     */
    public record Ending(int room, RoomRole role, Optional<ResourceKey<LootTable>> reward, Optional<LairBoss> boss) {
        public static final Codec<Ending> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ExtraCodecs.NON_NEGATIVE_INT.fieldOf("room").forGetter(Ending::room),
                RoomRole.CODEC.fieldOf("role").forGetter(Ending::role),
                LootTable.KEY_CODEC.optionalFieldOf("reward").forGetter(Ending::reward),
                LairBoss.CODEC.optionalFieldOf("boss").forGetter(Ending::boss)
        ).apply(instance, Ending::new));
    }

    /**
     * The yaw of a player standing at {@code spawn} (relative to the plot's origin) who looks at the middle of
     * {@link #lookAt}; 0 (south) without one, or when it is straight above or below.
     */
    public float yawFrom(Vec3 spawn) {
        return lookAt.map(target -> {
            double dx = target.getX() + 0.5 - spawn.x;
            double dz = target.getZ() + 0.5 - spawn.z;
            if (Math.abs(dx) < 1.0E-6 && Math.abs(dz) < 1.0E-6) {
                return 0.0F;
            }
            // Minecraft's yaw is 0 facing south (+z) and grows clockwise seen from above: west is 90, east -90.
            return (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90.0F;
        }).orElse(0.0F);
    }
}
