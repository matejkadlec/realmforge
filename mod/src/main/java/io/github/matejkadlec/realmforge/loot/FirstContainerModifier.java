package io.github.matejkadlec.realmforge.loot;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import it.unimi.dsi.fastutil.objects.ObjectArrayList;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.world.Container;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.storage.loot.predicates.LootItemCondition;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.loot.IGlobalLootModifier;
import net.neoforged.neoforge.common.loot.LootModifier;
import net.neoforged.neoforge.common.util.FakePlayer;

/**
 * The loot modifier {@code realmforge:first_container}, from an item's {@code first_container} in YAML (RLM-319;
 * architecture 13.5; Matěj, 2026-10-24): the first loot container a player opens holds the item too, whatever its loot
 * table, and each player gets it once. Lootr fills a container for each player, so those who open the same chest together
 * all find their own. A container counts as the player's first as its loot is made, also when they leave the item in it.
 *
 * <p>Some containers are never the first: those with a loot table whose id starts with one of {@code exceptTables}, and
 * those inside one of {@code exceptStructures} (a structure, or {@code #} and a structure tag).
 */
public final class FirstContainerModifier extends LootModifier {
    public static final MapCodec<FirstContainerModifier> CODEC = RecordCodecBuilder.mapCodec(instance ->
            codecStart(instance)
                    .and(instance.group(
                            BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(modifier -> modifier.item),
                            Codec.STRING.listOf().fieldOf("except_tables").forGetter(modifier -> modifier.exceptTables),
                            ExtraCodecs.TAG_OR_ELEMENT_ID.listOf().fieldOf("except_structures")
                                    .forGetter(modifier -> modifier.exceptStructures)))
                    .apply(instance, FirstContainerModifier::new));
    /** A chest's slots, which a chest minecart has too. */
    private static final int CHEST_SLOTS = 27;

    private final Item item;
    private final List<String> exceptTables;
    private final List<ExtraCodecs.TagOrElementLocation> exceptStructures;

    public FirstContainerModifier(LootItemCondition[] conditions, int priority, Item item, List<String> exceptTables,
            List<ExtraCodecs.TagOrElementLocation> exceptStructures) {
        super(conditions, priority);
        this.item = item;
        this.exceptTables = List.copyOf(exceptTables);
        this.exceptStructures = List.copyOf(exceptStructures);
    }

    @Override
    protected ObjectArrayList<ItemStack> doApply(ObjectArrayList<ItemStack> loot, LootContext context) {
        if (!(context.getOptionalParameter(LootContextParams.THIS_ENTITY) instanceof ServerPlayer player)
                || player instanceof FakePlayer || !isContainer(context) || loot.size() >= slots(context)
                || isExcepted(context)) {
            return loot;
        }
        Identifier id = BuiltInRegistries.ITEM.getKey(item);
        List<Identifier> given = player.getData(LootAttachments.FIRST_CONTAINER_ITEMS);
        if (!given.contains(id)) {
            List<Identifier> now = new ArrayList<>(given);
            now.add(id);
            player.setData(LootAttachments.FIRST_CONTAINER_ITEMS, List.copyOf(now));
            loot.add(new ItemStack(item));
        }
        return loot;
    }

    /** Whether the loot is a container's: its table is of the kind that fills chests, barrels and chest minecarts. */
    private static boolean isContainer(LootContext context) {
        return context.getLevel().getServer().reloadableRegistries()
                .getLootTable(ResourceKey.create(Registries.LOOT_TABLE, context.getQueriedLootTableId()))
                .getParamSet() == LootContextParamSets.CHEST;
    }

    /**
     * How many stacks the container holds: loot that fills it has no room left for the item, and the next container is the
     * first instead. So is the one after a decorated pot, whose only slot its own loot takes.
     */
    private static int slots(LootContext context) {
        Vec3 origin = context.getOptionalParameter(LootContextParams.ORIGIN);
        if (origin != null) {
            BlockPos pos = BlockPos.containing(origin);
            if (context.getLevel().isLoaded(pos) && context.getLevel().getBlockEntity(pos) instanceof Container container) {
                return container.getContainerSize();
            }
        }
        return CHEST_SLOTS;
    }

    private boolean isExcepted(LootContext context) {
        String table = context.getQueriedLootTableId().toString();
        if (exceptTables.stream().anyMatch(table::startsWith)) {
            return true;
        }
        Vec3 origin = context.getOptionalParameter(LootContextParams.ORIGIN);
        return origin != null && !exceptStructures.isEmpty() && context.getLevel().structureManager()
                .getStructureWithPieceAt(BlockPos.containing(origin), this::isExcepted).isValid();
    }

    private boolean isExcepted(Holder<Structure> structure) {
        return exceptStructures.stream().anyMatch(excepted -> excepted.tag()
                ? structure.tags().anyMatch(tag -> tag.location().equals(excepted.id()))
                : structure.is(excepted.id()));
    }

    @Override
    public MapCodec<? extends IGlobalLootModifier> codec() {
        return CODEC;
    }
}
