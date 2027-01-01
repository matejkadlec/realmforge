package io.github.matejkadlec.realmforge.client.render;

import com.geckolib.model.DefaultedEntityGeoModel;
import com.geckolib.renderer.GeoEntityRenderer;
import com.geckolib.renderer.base.GeoRenderState;
import com.geckolib.renderer.base.RenderPassInfo;
import io.github.matejkadlec.realmforge.client.compat.neat.NeatCard;
import io.github.matejkadlec.realmforge.client.compat.neat.NeatCompat;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.mob.custom.CustomMob;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.client.renderer.OrderedSubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

/**
 * The renderers of the custom mobs (architecture 14.2, 18): GeckoLib's, with the model, animations and texture of the
 * mob's id ({@code assets/realmforge/geckolib/models/entity/<id>.geo.json}, {@code .../animations/entity/},
 * {@code textures/entity/<id>.png}, a variant's {@code <id>_<variant>.png}), and Neat's card above it as above every
 * vanilla mob ({@link NeatCard}). A mob that looks like another ({@code model.like}, RLM-822) has that mob's model,
 * animations and textures ({@link GeneratedMobs#LOOKS}). The animations turn the model's head to where the mob looks.
 * A slime has a renderer of its own ({@link SlimeMobRenderer}).
 * What forms in a casting mob's raised hands is drawn by {@link SpellForming}, as every caster's is.
 */
public final class CustomMobRenderers {
    private CustomMobRenderers() {
    }

    public static void register(IEventBus modBus) {
        modBus.addListener(EntityRenderersEvent.RegisterRenderers.class, event -> {
            for (var mob : GeneratedMobs.ALL) {
                register(event, mob.get());
            }
            for (var slime : GeneratedMobs.SLIMES) {
                event.registerEntityRenderer(slime.get(), context -> new SlimeMobRenderer(context, slime.get()));
            }
        });
    }

    private static <T extends CustomMob> void register(EntityRenderersEvent.RegisterRenderers event, EntityType<T> type) {
        event.registerEntityRenderer(type, context -> new Renderer<>(context, type));
    }

    /** The mob whose model, animations and textures {@code type} has: its own id, or the one it looks like. */
    private static Identifier look(EntityType<?> type) {
        Identifier own = BuiltInRegistries.ENTITY_TYPE.getKey(type);
        return GeneratedMobs.LOOKS.getOrDefault(own, own);
    }

    private static final class Renderer<T extends CustomMob> extends GeoEntityRenderer<T, LivingEntityRenderState> {
        private final Optional<NeatCard> neat;
        private final Identifier look;

        Renderer(EntityRendererProvider.Context context, EntityType<? extends T> type) {
            this(context, look(type));
        }

        private Renderer(EntityRendererProvider.Context context, Identifier look) {
            super(context, new Model<>(look));
            this.look = look;
            neat = NeatCompat.card(context);
        }

        @Override
        public LivingEntityRenderState createRenderState(T animatable, @Nullable Void relatedObject) {
            return new State();
        }

        @Override
        public void extractRenderState(T entity, LivingEntityRenderState state, float partialTick) {
            // Neat's card first: GeckoLib's extraction then writes the state the model renders from.
            neat.ifPresent(card -> card.extract(entity, state, partialTick));
            super.extractRenderState(entity, state, partialTick);
            if (state instanceof State custom) {
                custom.texture = entity.variant()
                        .map(variant -> look.withPath("textures/entity/" + look.getPath() + "_" + variant.id() + ".png"))
                        .orElse(null);
            }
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
    }

    /** The model of a custom mob, its texture the variant's when it has one. */
    private static final class Model<T extends CustomMob> extends DefaultedEntityGeoModel<T> {
        Model(Identifier type) {
            super(type);
        }

        @Override
        public Identifier getTextureResource(GeoRenderState renderState) {
            return renderState instanceof State state && state.texture != null ? state.texture
                    : super.getTextureResource(renderState);
        }
    }

    /**
     * What a frame draws of a custom mob beyond vanilla's living entity: its variant's texture. Not final: GeckoLib
     * makes every living entity's render state a {@code GeoRenderState} at runtime, which its model receives this as.
     */
    private static class State extends LivingEntityRenderState {
        @Nullable Identifier texture;
    }
}
