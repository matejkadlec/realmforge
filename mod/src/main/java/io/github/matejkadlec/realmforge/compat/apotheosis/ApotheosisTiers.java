package io.github.matejkadlec.realmforge.compat.apotheosis;

import dev.shadowsoffire.apotheosis.loot.entry.AffixLootPoolEntry;
import dev.shadowsoffire.apotheosis.loot.entry.GemLootPoolEntry;
import dev.shadowsoffire.apotheosis.socket.gem.GemItem;
import dev.shadowsoffire.apotheosis.tiers.WorldTier;
import io.github.matejkadlec.realmforge.loot.WorldTiers;
import io.github.matejkadlec.realmforge.world.realm.Realms;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.function.Consumer;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.entries.LootPoolEntryContainer;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * Apotheosis as the owner of the world tiers for container loot (RLM-289, architecture 13 and 19.4): the opener's
 * tier is Apotheosis's own ({@code WorldTier#getTier}; Haven to Pinnacle, in our order), and a gem or an affix item is
 * rolled by Apotheosis's own loot entries without a filter, so its purities, rarities and loot pools follow the
 * tier and the luck of the loot context's player ({@code GenContext#forLoot}) as in its chest loot. A gem of several
 * rolls is the purest of them ({@code GemItem#getPurity}), which is how a treasure room's gems are better for the
 * same tier.
 *
 * <p>The realms set the tier (RLM-1011; the Apotheosis design, "World tiers"): Haven on a player's first join, and the
 * tier a realm's entry names ({@code Realm#worldTier}) on a visit, never down. Apotheosis's own unlock advancements play
 * no part, and the pack's config turns changes by hand off.
 */
public final class ApotheosisTiers implements WorldTiers.Provider {
    // Built at the first roll, not at mod construction, when Apotheosis's own classes are not ready to be used.
    private LootPoolEntryContainer gems;
    private LootPoolEntryContainer affixItems;

    private ApotheosisTiers() {
    }

    /**
     * Names Apotheosis as the provider and lets the realms raise the tier. Called once from {@code CompatFeature} when
     * Apotheosis is loaded.
     */
    public static void register() {
        WorldTiers.provide(new ApotheosisTiers());
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerLoggedInEvent.class, ApotheosisTiers::onLoggedIn);
        NeoForge.EVENT_BUS.addListener(PlayerEvent.PlayerChangedDimensionEvent.class,
                ApotheosisTiers::onChangedDimension);
    }

    /**
     * A player who never activated a tier activates Haven, which ends Apotheosis's "Unidentified" affix items
     * (their client asks for the statistic that says so right after this login); one who logs in inside a realm (a world
     * from before RLM-1011) has visited it.
     */
    private static void onLoggedIn(PlayerEvent.PlayerLoggedInEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        if (WorldTier.isTutorialActive(player)) {
            WorldTier.setTier(player, WorldTier.HAVEN);
        }
        raise(player, player.level().dimension());
    }

    private static void onChangedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            raise(player, event.getTo());
        }
    }

    /** Raises the player to the tier of the realm {@code dimension} is, when it has one above theirs. */
    private static void raise(ServerPlayer player, ResourceKey<Level> dimension) {
        Realms.of(player.level().registryAccess(), dimension)
                .flatMap(realm -> realm.value().worldTier())
                .flatMap(ApotheosisTiers::named)
                .filter(tier -> index(tier) > index(WorldTier.getTier(player)))
                .ifPresent(tier -> WorldTier.setTier(player, tier));
    }

    private static Optional<WorldTier> named(String name) {
        return Arrays.stream(WorldTier.values()).filter(tier -> tier.getSerializedName().equals(name)).findFirst();
    }

    /** The tier's place in our order: by name, not by the enum's order, and an unknown one counts as the first. */
    private static int index(WorldTier tier) {
        return Math.max(0, WorldTiers.NAMES.indexOf(tier.getSerializedName()));
    }

    @Override
    public int tier(Player player) {
        return index(WorldTier.getTier(player));
    }

    @Override
    public void gem(LootContext context, int rolls, Consumer<ItemStack> output) {
        if (gems == null) {
            gems = GemLootPoolEntry.builder(Set.of(), Set.of()).build();
        }
        List<ItemStack> rolled = new ArrayList<>();
        for (int roll = 0; roll < Math.max(1, rolls); roll++) {
            gems.expand(context, entry -> entry.createItemStack(rolled::add, context));
        }
        rolled.stream().max(Comparator.comparing(GemItem::getPurity)).ifPresent(output);
    }

    @Override
    public void affixItem(LootContext context, Consumer<ItemStack> output) {
        if (affixItems == null) {
            affixItems = AffixLootPoolEntry.builder(Set.of(), Set.of()).build();
        }
        affixItems.expand(context, entry -> entry.createItemStack(output, context));
    }
}
