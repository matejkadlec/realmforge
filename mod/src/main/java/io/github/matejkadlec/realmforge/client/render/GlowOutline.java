package io.github.matejkadlec.realmforge.client.render;

import com.geckolib.renderer.base.RenderPassInfo;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.OrderedSubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;

/**
 * The outline of a glowing mob that GeckoLib draws (RLM-1008). Vanilla hands a model's outline colour over with the model
 * ({@code submitModel}); GeckoLib submits its models as custom geometry, which has none, so a visible mob of ours would
 * not show that it glows. This submits the model once more, into vanilla's outline target, in the state's colour.
 */
final class GlowOutline {
    private GlowOutline() {
    }

    /** Draws the outline of the model that {@code pass} draws, with {@code texture}, if {@code state} glows. */
    static void submit(EntityRenderState state, RenderPassInfo<?> pass, OrderedSubmitNodeCollector collector,
            Identifier texture) {
        // An invisible one's only model is GeckoLib's own outline.
        if (!state.appearsGlowing() || state.isInvisible || pass.model().isMissingno()) {
            return;
        }
        int color = state.outlineColor;
        PoseStack poses = pass.poseStack();
        // As GeckoLib's own pass: the bones take the pose of this frame when the geometry is drawn.
        collector.submitCustomGeometry(poses, RenderTypes.outline(texture), (pose, buffer) -> {
            poses.pushPose();
            poses.last().set(pose);
            pass.renderPosed(() -> pass.model().render(pass, buffer, pass.packedLight(), pass.packedOverlay(), color));
            poses.popPose();
        });
    }
}
