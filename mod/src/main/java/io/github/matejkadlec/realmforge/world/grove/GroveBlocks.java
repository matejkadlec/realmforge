package io.github.matejkadlec.realmforge.world.grove;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.world.BlockKinds;
import java.util.Optional;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.grower.TreeGrower;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.PushReaction;

/**
 * The block kinds of Undervault's groves (RLM-908, RLM-909, architecture 6.2): their ground, {@code vaultgrass}, their
 * plants, {@code plant} and {@code double_plant}, and their trees' {@code leaves} and {@code sapling}. Plants and saplings
 * stand only on {@link #SOIL}.
 */
public final class GroveBlocks {
    public static final String VAULTGRASS_KIND = "vaultgrass";
    public static final String PLANT_KIND = "plant";
    public static final String DOUBLE_PLANT_KIND = "double_plant";
    public static final String LEAVES_KIND = "leaves";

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
        BlockKinds.provide(LEAVES_KIND, properties -> new GroveLeavesBlock(leaves(properties)));
    }

    /**
     * The block of a {@code sapling}, which {@code GeneratedBlocks} makes here instead of through {@link BlockKinds}
     * because it has a tree of its own.
     *
     * @param id the sapling's id, which its {@link TreeGrower} is named after
     * @param tree the configured feature it grows
     */
    public static Block sapling(String id, String tree, BlockBehaviour.Properties properties) {
        TreeGrower grower = new TreeGrower(id, Optional.empty(),
                Optional.of(ResourceKey.create(Registries.CONFIGURED_FEATURE, Identifier.parse(tree))), Optional.empty());
        return new GroveSaplingBlock(grower,
                properties.noCollision().randomTicks().pushReaction(PushReaction.DESTROY));
    }

    private static BlockBehaviour.Properties plant(BlockBehaviour.Properties properties) {
        return properties.replaceable().noCollision().pushReaction(PushReaction.DESTROY);
    }

    /** What vanilla says of its leaves ({@code Blocks#leavesProperties}), but that lava lights them. */
    private static BlockBehaviour.Properties leaves(BlockBehaviour.Properties properties) {
        return properties.randomTicks()
                .noOcclusion()
                .isValidSpawn(Blocks::ocelotOrParrot)
                .isSuffocating((state, level, pos) -> false)
                .isViewBlocking((state, level, pos) -> false)
                .isRedstoneConductor((state, level, pos) -> false)
                .pushReaction(PushReaction.DESTROY);
    }
}
