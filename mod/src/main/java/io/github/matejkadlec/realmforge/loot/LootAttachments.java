package io.github.matejkadlec.realmforge.loot;

import io.github.matejkadlec.realmforge.Realmforge;
import java.util.List;
import net.minecraft.resources.Identifier;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/** The loot feature's data attachments (architecture 7). */
public final class LootAttachments {
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Realmforge.MOD_ID);

    /**
     * {@code realmforge:first_container_items}: the items a loot container already gave the player because it was their
     * first ({@link FirstContainerModifier}). Copied on death; not synced.
     */
    public static final DeferredHolder<AttachmentType<?>, AttachmentType<List<Identifier>>> FIRST_CONTAINER_ITEMS =
            ATTACHMENTS.register("first_container_items", () -> AttachmentType.builder(() -> List.<Identifier>of())
                    .serialize(Identifier.CODEC.listOf().fieldOf("value"))
                    .copyOnDeath()
                    .build());

    private LootAttachments() {
    }

    static void register(IEventBus modBus) {
        ATTACHMENTS.register(modBus);
    }
}
