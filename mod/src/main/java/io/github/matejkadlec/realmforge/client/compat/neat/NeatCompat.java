package io.github.matejkadlec.realmforge.client.compat.neat;

import com.google.common.reflect.TypeToken;
import io.github.matejkadlec.realmforge.client.compat.MobLevelLabel;
import io.github.matejkadlec.realmforge.spell.Decoys;
import java.util.Optional;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.client.renderstate.RegisterRenderStateModifiersEvent;
import vazkii.neat.HealthBarRenderer;
import vazkii.neat.NeatConfig;
import vazkii.neat.NeatRenderState;
import vazkii.neat.NeatRenderStateHandler;

/**
 * Neat's card above a mob shows the mob's level before its name (RLM-338, {@link MobLevelLabel}). Neat has no API for
 * it, but a usable hook: its mixin on {@code LivingEntityRenderer#extractRenderState} stores the card's name line in
 * the render state ({@code NeatRenderState}, which it mixes into {@code LivingEntityRenderState}), and NeoForge runs
 * the render state modifiers after {@code extractRenderState} ({@code EntityRenderer#createRenderState}), so ours
 * replaces that line. A card without a name line (Neat's {@code show_entity_name} off) and an entity without a level
 * keep Neat's own. Runs only while Neat is loaded (architecture 19.4); the core mod compiles against the pack's Neat
 * build ({@code mod/build.gradle}), so a Neat update that changes the hook fails the build, not the game.
 *
 * <p>The card of a decoy is its owner's (RLM-822): Neat gives a boss ({@code #c:bosses}) a purple bar and a nether star,
 * any other hostile mob a red bar without one, which would tell a boss from its mirror images at a glance.
 */
public final class NeatCompat {
    private static final String MOD_ID = "neat";

    private NeatCompat() {
    }

    public static void register(IEventBus modBus) {
        if (ModList.get().isLoaded(MOD_ID)) {
            modBus.addListener(RegisterRenderStateModifiersEvent.class, NeatCompat::onRegisterModifiers);
        }
    }

    /**
     * Neat's card for a renderer that is not a {@code LivingEntityRenderer} (our custom mobs, {@link NeatCard}), while
     * Neat is loaded.
     */
    public static Optional<NeatCard> card(EntityRendererProvider.Context context) {
        return ModList.get().isLoaded(MOD_ID) ? Optional.of(new NeatCard(context)) : Optional.empty();
    }

    private static void onRegisterModifiers(RegisterRenderStateModifiersEvent event) {
        event.registerEntityModifier(new TypeToken<LivingEntityRenderer<LivingEntity, LivingEntityRenderState, ?>>() {
        }, NeatCompat::modify);
    }

    /** What we change of the card Neat filled in {@code state} for {@code entity}. */
    static void modify(LivingEntity entity, LivingEntityRenderState state) {
        showLevel(entity, state);
        LivingEntity owner = Decoys.stoodFor(entity);
        if (owner != entity && state instanceof NeatRenderState neat) {
            showOwner(entity, owner, neat);
        }
    }

    /**
     * Draws the card of {@code decoy} as its owner's, where Neat decides by the kind of mob: the bar's colour, the icon
     * and whether the card shows at all. What it shows of the mob's state (name, level, health, armor) is the owner's
     * already ({@code spell/Decoys}).
     */
    private static void showOwner(LivingEntity decoy, LivingEntity owner, NeatRenderState neat) {
        Minecraft minecraft = Minecraft.getInstance();
        boolean boss = HealthBarRenderer.isBoss(owner);
        boolean friendly = owner.getType().getCategory().isFriendly();
        boolean hidden = NeatConfig.instance.blacklist()
                .contains(BuiltInRegistries.ENTITY_TYPE.getKey(owner.getType()).toString());
        neat.neat$setBoss(boss);
        neat.neat$setFriendly(friendly);
        neat.neat$setIdBlacklisted(hidden);
        if (minecraft.getCameraEntity() != null) {
            neat.neat$setShowPlate(NeatRenderStateHandler.shouldShowPlate(decoy, minecraft.getCameraEntity(), boss,
                    friendly, hidden, decoy.getHealth() >= decoy.getMaxHealth()));
        }
        if (NeatConfig.instance.showAttributes()) {
            ItemStackRenderState icon = new ItemStackRenderState();
            minecraft.getItemModelResolver().updateForTopItem(icon,
                    NeatRenderStateHandler.getIcon(owner, boss).getIcon(), ItemDisplayContext.NONE, decoy.level(),
                    null, 0);
            neat.neat$setTypeIconState(icon);
        }
    }

    static void showLevel(LivingEntity entity, LivingEntityRenderState state) {
        if (state instanceof NeatRenderState neat && neat.neat$nameToRender() != null) {
            MobLevelLabel.forMob(entity, Minecraft.getInstance().player)
                    .ifPresent(line -> neat.neat$setNameToRender(line.getVisualOrderText()));
        }
    }
}
