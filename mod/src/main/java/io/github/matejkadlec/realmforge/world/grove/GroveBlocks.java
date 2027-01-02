package io.github.matejkadlec.realmforge.world.grove;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.world.BlockKinds;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.PushReaction;

/**
 * The block kinds of Undervault's groves (RLM-908, architecture 6.2): their ground, {@code vaultgrass}, and their plants,
 * {@code plant} and {@code double_plant}, which stand only on {@link #SOIL}.
 */
public final class GroveBlocks {
    public static final String VAULTGRASS_KIND = "vaultgrass";
    public static final String PLANT_KIND = "plant";
    public static final String DOUBLE_PLANT_KIND = "double_plant";

    /** {@code #realmforge:grove_soil}: the only blocks a grove's plants stand on, the Vaultgrass Block and Vaultdirt. */
    public static final TagKey<Block> SOIL = TagKey.create(Registries.BLOCK, Realmforge.id("grove_soil"));

    private GroveBlocks() {
    }

    /** Provides the kinds' blocks. Called once, before blocks register. */
    public static void register() {
        BlockKinds.provide(VAULTGRASS_KIND, properties -> new VaultgrassBlock(properties.randomTicks()));
        // Each plant stands a little off its block's middle, as vanilla's short and tall grass do.
        BlockKinds.provide(PLANT_KIND,
                properties -> new GrovePlantBlock(plant(properties).offsetType(BlockBehaviour.OffsetType.XYZ)));
        BlockKinds.provide(DOUBLE_PLANT_KIND,
                properties -> new TallGrovePlantBlock(plant(properties).offsetType(BlockBehaviour.OffsetType.XZ)));
    }

    private static BlockBehaviour.Properties plant(BlockBehaviour.Properties properties) {
        return properties.replaceable().noCollision().pushReaction(PushReaction.DESTROY);
    }
}
