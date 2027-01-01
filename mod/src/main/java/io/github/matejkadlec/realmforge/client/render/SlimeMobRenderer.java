package io.github.matejkadlec.realmforge.client.render;

import com.geckolib.model.DefaultedEntityGeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.RenderPassInfo;
import io.github.matejkadlec.realmforge.client.compat.neat.NeatCard;
import io.github.matejkadlec.realmforge.client.compat.neat.NeatCompat;
import io.github.matejkadlec.realmforge.mob.custom.SlimeMob;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.client.renderer.OrderedSubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.EntityType;

/**
 * Draws a slime of ours (RLM-350): GeckoLib's renderer with the model, animations and texture of its id, as
 * {@link CustomMobRenderers} draws the other custom mobs, in the size the slime has, with a slime's shadow and Neat's
 * card above it.
 */
final class SlimeMobRenderer extends GeoEntityRenderer<SlimeMob, LivingEntityRenderState> {
    /** The size whose slime the model is drawn for: one a block across, 16 of its pixels. */
    private static final float MODEL_SIZE = 2;
    /** A shadow's radius for each size, in blocks: vanilla's slime's. */
    private static final float SHADOW = 0.25F;

    private final Optional<NeatCard> neat;

    SlimeMobRenderer(EntityRendererProvider.Context context, EntityType<SlimeMob> type) {
        super(context, new DefaultedEntityGeoModel<>(BuiltInRegistries.ENTITY_TYPE.getKey(type)));
        neat = NeatCompat.card(context);
    }

    @Override
    public void extractRenderState(SlimeMob slime, LivingEntityRenderState state, float partialTick) {
        // Neat's card first, as for every custom mob.
        neat.ifPresent(card -> card.extract(slime, state, partialTick));
        super.extractRenderState(slime, state, partialTick);
        // GeckoLib scales the model by the state's scale.
        state.scale = slime.getScale() * slime.getSize() / MODEL_SIZE;
    }

    /**
     * The model, and its outline while the mob glows ({@link GlowOutline}). Raw, as GeckoLib's type parameter wants a
     * {@code GeoRenderState}, which vanilla's render state is only at runtime.
     */
    @Override
    @SuppressWarnings({"rawtypes", "unchecked"})
    public void submitRenderTasks(RenderPassInfo pass, OrderedSubmitNodeCollector collector,
            @Nullable RenderType renderType) {
        super.submitRenderTasks(pass, collector, renderType);
        GeoRenderState state = pass.renderState();
        GlowOutline.submit((EntityRenderState) (Object) state, pass, collector, getGeoModel().getTextureResource(state));
    }

    @Override
    protected float getShadowRadius(LivingEntityRenderState state) {
        return state.scale * MODEL_SIZE * SHADOW;
    }
}
