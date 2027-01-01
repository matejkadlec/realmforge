package io.github.matejkadlec.realmforge.dungeon.portal;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.world.BlockKinds;
import java.util.Set;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The dungeon feature's block kinds (architecture 6.2, 15.5): the dungeon portal, the dungeon exit and the
 * altar of a boss's lair. Their blocks come from {@code content/blocks/} ({@code GeneratedBlocks}); this provides their
 * classes and the portal's block entity.
 */
public final class DungeonBlocks {
    /** {@code kind: dungeon_portal} in {@code content/blocks/}. */
    public static final String PORTAL_KIND = "dungeon_portal";
    /** {@code kind: dungeon_exit} in {@code content/blocks/}; one block at most. */
    public static final String EXIT_KIND = "dungeon_exit";
    /** {@code kind: boss_altar} in {@code content/blocks/}; one block at most. */
    public static final String ALTAR_KIND = "boss_altar";

    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, Realmforge.MOD_ID);
    /** {@code realmforge:dungeon_portal}: which run an open portal leads to. */
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<DungeonPortalBlockEntity>> PORTAL_ENTITY =
            BLOCK_ENTITIES.register("dungeon_portal", () -> new BlockEntityType<>(DungeonPortalBlockEntity::new,
                    Set.copyOf(BlockKinds.blocks(PORTAL_KIND))));

    private DungeonBlocks() {
    }

    /** Provides the kinds' blocks and registers the portal's block entity. Called once from the dungeon feature. */
    public static void register(IEventBus modBus) {
        // The portal glows while open, the altar until it has called its boss; the exit is a plate you walk over.
        BlockKinds.provide(PORTAL_KIND, properties -> new DungeonPortalBlock(properties
                .lightLevel(state -> state.getValue(DungeonPortalBlock.OPEN) ? 10 : 0)));
        BlockKinds.provide(EXIT_KIND, properties -> new DungeonExitBlock(properties.noCollision()));
        BlockKinds.provide(ALTAR_KIND, properties -> new BossAltarBlock(properties
                .lightLevel(state -> state.getValue(BossAltarBlock.LIT) ? 10 : 0)));
        BLOCK_ENTITIES.register(modBus);
        DungeonPortals.register();
    }
}
