package io.github.matejkadlec.realmforge.client.render;

import io.github.matejkadlec.realmforge.spell.Decoys;
import io.github.matejkadlec.realmforge.spell.Summons;
import net.minecraft.util.TriState;
import net.minecraft.world.entity.Entity;
import net.neoforged.neoforge.client.event.RenderNameTagEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * A decoy's name is a custom name (RLM-822, {@code spell/Decoys}), which vanilla writes over a mob under the crosshair.
 * Its owner mostly has none, so the name tag would tell the two apart wherever Neat's card does not replace it: a decoy
 * shows one only when its owner has a custom name too.
 */
public final class DecoyNameTags {
    private DecoyNameTags() {
    }

    public static void register() {
        NeoForge.EVENT_BUS.addListener(RenderNameTagEvent.CanRender.class, event -> {
            Entity entity = event.getEntity();
            if (Decoys.isDecoy(entity) && Summons.owner(entity).filter(Entity::hasCustomName).isEmpty()) {
                event.setCanRender(TriState.FALSE);
            }
        });
    }
}
