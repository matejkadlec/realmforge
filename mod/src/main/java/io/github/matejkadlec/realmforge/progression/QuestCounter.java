package io.github.matejkadlec.realmforge.progression;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * What raises the statistic of a quest's counted task (RLM-716, architecture 16): an entry of
 * {@code realmforge:quest_counter}, which the pipeline writes per task and {@link QuestCounters} reads. It names
 * structures, entity types and blocks by id, a tag after {@code #}, and looks none of them up when it loads, so the core
 * mod runs without the pack's mods that bring them.
 *
 * @param event what raises it
 * @param statistic the custom statistic it raises
 * @param structures the structures it happens in, any one of them; anywhere when empty (only {@link Event#BLOCK_BREAK})
 * @param entity the victims of a {@link Event#KILL}: an entity type or a tag
 * @param category the victims of a {@link Event#KILL}: a mob category, instead of {@code entity}
 * @param block the blocks of a {@link Event#BLOCK_BREAK}: a block or a tag
 * @param piece only inside the jigsaw pieces whose template's id contains this text
 * @param height for {@link Event#REACH}: how many blocks above the structure's lowest block
 */
public record QuestCounter(Event event, Identifier statistic, List<ExtraCodecs.TagOrElementLocation> structures,
        Optional<ExtraCodecs.TagOrElementLocation> entity, Optional<MobCategory> category,
        Optional<ExtraCodecs.TagOrElementLocation> block, Optional<String> piece, Optional<Integer> height) {
    /** What a counter waits for. */
    public enum Event implements StringRepresentable {
        /** A player kills a mob. */
        KILL("kill"),
        /** A player breaks a block. */
        BLOCK_BREAK("block_break"),
        /** A player stands in a place of a structure, once. */
        REACH("reach");

        public static final Codec<Event> CODEC = StringRepresentable.fromEnum(Event::values);

        private final String name;

        Event(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    public static final Codec<QuestCounter> CODEC = RecordCodecBuilder.<QuestCounter>create(instance -> instance.group(
                    Event.CODEC.fieldOf("event").forGetter(QuestCounter::event),
                    Identifier.CODEC.fieldOf("statistic").forGetter(QuestCounter::statistic),
                    ExtraCodecs.TAG_OR_ELEMENT_ID.listOf().optionalFieldOf("structures", List.of())
                            .forGetter(QuestCounter::structures),
                    ExtraCodecs.TAG_OR_ELEMENT_ID.optionalFieldOf("entity").forGetter(QuestCounter::entity),
                    MobCategory.CODEC.optionalFieldOf("category").forGetter(QuestCounter::category),
                    ExtraCodecs.TAG_OR_ELEMENT_ID.optionalFieldOf("block").forGetter(QuestCounter::block),
                    Codec.STRING.optionalFieldOf("piece").forGetter(QuestCounter::piece),
                    Codec.INT.optionalFieldOf("height").forGetter(QuestCounter::height))
            .apply(instance, QuestCounter::new)).validate(QuestCounter::checked);

    private static DataResult<QuestCounter> checked(QuestCounter counter) {
        boolean complete = switch (counter.event) {
            case KILL -> !counter.structures.isEmpty() && counter.entity.isPresent() != counter.category.isPresent();
            case BLOCK_BREAK -> counter.block.isPresent();
            case REACH -> !counter.structures.isEmpty() && counter.piece.isPresent() != counter.height.isPresent();
        };
        return complete ? DataResult.success(counter)
                : DataResult.error(() -> "A " + counter.event.name + " counter lacks a filter or has two of a kind: "
                        + counter);
    }

    /** Whether a kill of {@code victim} counts, wherever it happened. */
    boolean matches(Entity victim) {
        EntityType<?> type = victim.getType();
        return category.map(wanted -> type.getCategory() == wanted)
                .orElseGet(() -> entity.isPresent() && matches(entity.get(), type.builtInRegistryHolder()));
    }

    /** Whether breaking {@code state} counts, wherever it stood. */
    boolean matches(BlockState state) {
        Holder<Block> broken = state.typeHolder();
        return block.isPresent() && matches(block.get(), broken);
    }

    /** Whether {@code reference}, an id or a tag, names {@code holder} or one of its tags. */
    static <T> boolean matches(ExtraCodecs.TagOrElementLocation reference, Holder<T> holder) {
        if (!reference.tag()) {
            return holder.is(reference.id());
        }
        Optional<ResourceKey<T>> key = holder.unwrapKey();
        if (key.isEmpty()) {
            return false;
        }
        ResourceKey<? extends Registry<T>> registry = key.get().registryKey();
        return holder.is(TagKey.create(registry, reference.id()));
    }
}
