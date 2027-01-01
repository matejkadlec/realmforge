package io.github.matejkadlec.realmforge.world.compass;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.resources.Identifier;

/**
 * A group of places in the Wayfarer's Compass's window, an entry of the datapack registry
 * {@code realmforge:structure_group} from {@code content/structure_groups/} (architecture 15.7): "Dungeons". Synced to
 * clients, which draw the window.
 *
 * @param name the group's name, a translation key
 * @param order its place in the window's list, from the top
 * @param icon the item drawn beside its name
 */
public record StructureGroup(String name, int order, Identifier icon) {
    public static final Codec<StructureGroup> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                    Codec.STRING.fieldOf("name").forGetter(StructureGroup::name),
                    Codec.INT.fieldOf("order").forGetter(StructureGroup::order),
                    Identifier.CODEC.fieldOf("icon").forGetter(StructureGroup::icon))
            .apply(instance, StructureGroup::new));
}
