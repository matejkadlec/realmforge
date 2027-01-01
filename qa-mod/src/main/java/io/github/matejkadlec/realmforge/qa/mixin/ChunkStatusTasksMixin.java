package io.github.matejkadlec.realmforge.qa.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.sugar.Local;
import io.github.matejkadlec.realmforge.qa.gametest.WildsDimension;
import io.github.matejkadlec.realmforge.world.realm.Realms;
import net.minecraft.gametest.framework.GameTestServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.chunk.status.ChunkStatusTasks;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Works out where structures start in the GameTest server's wilds and realms (RLM-319), which vanilla switches off with
 * the whole world's structures ({@code GameTestServer}: the flat Overworld the tests stand in shall stay empty). Only the
 * starts: no structure's blocks are placed, which asks the same option elsewhere. The starts are what a locator finds.
 */
@Mixin(ChunkStatusTasks.class)
abstract class ChunkStatusTasksMixin {
    @ModifyExpressionValue(
            method = "generateStructureStarts",
            at = @At(
                    value = "INVOKE",
                    target = "Lnet/minecraft/world/level/levelgen/WorldOptions;generateStructures()Z"))
    private static boolean realmforgeQa$startsInGameTests(boolean generate, @Local ServerLevel level) {
        return generate || level.getServer() instanceof GameTestServer
                && (level.dimension() == WildsDimension.LEVEL
                        || Realms.isRealm(level.registryAccess(), level.dimension()));
    }
}
