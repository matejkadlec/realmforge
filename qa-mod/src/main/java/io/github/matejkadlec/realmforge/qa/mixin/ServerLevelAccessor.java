package io.github.matejkadlec.realmforge.qa.mixin;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.entity.PersistentEntitySectionManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/**
 * Hands the QA mod a level's entity manager, so the GameTest server can take in the chunk entities an IO thread has
 * read and see whether a chunk's have really loaded, whatever a test holds back ({@code GameTestChunkLoads},
 * RLM-677). Vanilla's own way in, {@code ServerLevel#waitForEntities}, waits without an end and reads the held-back
 * answer; no event or API covers it, hence a mixin (architecture 19.3).
 */
@Mixin(ServerLevel.class)
public interface ServerLevelAccessor {
    @Accessor("entityManager")
    PersistentEntitySectionManager<Entity> realmforgeQa$entityManager();
}
