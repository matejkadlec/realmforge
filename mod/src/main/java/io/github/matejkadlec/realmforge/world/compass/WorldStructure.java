package io.github.matejkadlec.realmforge.world.compass;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.github.matejkadlec.realmforge.Realmforge;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.levelgen.structure.Structure;

/**
 * A place of the world under our own name, an entry of the datapack registry {@code realmforge:world_structure} from
 * {@code content/structures/} (architecture 15.6): what the Wayfarer's Compass lists and finds. Which structures stand
 * for it is the structure tag of the same id ({@link #structures}), so this entry names none. Synced to clients, for the
 * compass's window. The texts are translation keys.
 *
 * @param name how a sentence names the place ("the Catacombs")
 * @param title the name on its own ("Catacombs")
 * @param group the id of its {@link StructureGroup}
 */
public record WorldStructure(String name, String title, Identifier group) {
    /** A group is written by its bare id ({@code dungeons}), which is ours. */
    private static final Codec<Identifier> OUR_ID = Codec.STRING.xmap(Realmforge::id, Identifier::getPath);
    public static final Codec<WorldStructure> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                    Codec.STRING.fieldOf("name").forGetter(WorldStructure::name),
                    Codec.STRING.fieldOf("title").forGetter(WorldStructure::title),
                    OUR_ID.fieldOf("group").forGetter(WorldStructure::group))
            .apply(instance, WorldStructure::new));

    /** The tag of the structures that stand for the place {@code key}: {@code #realmforge:<id>}. */
    public static TagKey<Structure> structures(ResourceKey<WorldStructure> key) {
        return TagKey.create(Registries.STRUCTURE, key.identifier());
    }
}
