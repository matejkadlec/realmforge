package io.github.matejkadlec.realmforge.dungeon.portal;

import com.mojang.serialization.MapCodec;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceManager;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.BlockHitResult;

/**
 * The altar of a boss's lair (RLM-741, architecture 15.5), which the builder puts at the lair's altar marker. Used with
 * the item of its dungeon type, it calls the run's boss, once; it is {@code lit} until then and dark for the rest of
 * the run. Anywhere else it calls nothing.
 */
public final class BossAltarBlock extends Block {
    public static final MapCodec<BossAltarBlock> CODEC = simpleCodec(BossAltarBlock::new);
    /** Whether it can still call its boss. */
    public static final BooleanProperty LIT = BlockStateProperties.LIT;

    public BossAltarBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(LIT, true));
    }

    @Override
    protected MapCodec<BossAltarBlock> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(LIT);
    }

    /** Runs for an item in either hand too, as an item that does nothing with a block falls through to this. */
    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hitResult) {
        if (player instanceof ServerPlayer serverPlayer) {
            InstanceManager manager = InstanceManager.get(serverPlayer.level().getServer());
            if (manager == null) {
                serverPlayer.sendOverlayMessage(Component.translatable(GeneratedTexts.MESSAGE_ALTAR_SILENT));
            } else {
                manager.useAltar(serverPlayer, pos).message().ifPresent(serverPlayer::sendOverlayMessage);
            }
            return InteractionResult.SUCCESS_SERVER;
        }
        return InteractionResult.SUCCESS;
    }
}
