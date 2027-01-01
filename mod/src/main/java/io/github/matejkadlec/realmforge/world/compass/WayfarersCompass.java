package io.github.matejkadlec.realmforge.world.compass;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.world.WorldRegistries;
import io.github.matejkadlec.realmforge.world.compass.net.CompassSearchingPayload;
import io.github.matejkadlec.realmforge.world.compass.net.OpenCompassPayload;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.Holder;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.LodestoneTracker;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * The Wayfarer's Compass (RLM-319; architecture 15.7): right-clicking it opens its window with the places the player's
 * dimension can hold ({@link CompassPlaces}); picking one there, or a whole group, starts a search for the nearest
 * ({@link CompassSearches}), and the needle points at it. The compass is every item of the tag
 * {@code #realmforge:use/find_places}.
 *
 * <p>The needle is vanilla's: the item model turns it towards {@code minecraft:lodestone_tracker}, which this class sets
 * untracked, so no lodestone needs to stand there, and it turns aimlessly in another dimension. An old target stays
 * until the next is found. Everything a client asks for is checked here: what it names must exist, the dimension must be
 * able to hold it, and the player must have a compass.
 */
public final class WayfarersCompass {
    public static final TagKey<Item> COMPASSES =
            TagKey.create(Registries.ITEM, Realmforge.id("use/find_places"));

    private WayfarersCompass() {
    }

    /** The compass {@code player} uses: the one in the main hand, else the off hand, else the inventory; or empty. */
    public static ItemStack heldBy(Player player) {
        ItemStack held = inHand(player);
        if (!held.isEmpty()) {
            return held;
        }
        Inventory inventory = player.getInventory();
        for (int slot = 0; slot < inventory.getContainerSize(); slot++) {
            if (inventory.getItem(slot).is(COMPASSES)) {
                return inventory.getItem(slot);
            }
        }
        return ItemStack.EMPTY;
    }

    /** The compass in {@code player}'s hands, the main one first; or empty. */
    public static ItemStack inHand(Player player) {
        return player.getMainHandItem().is(COMPASSES) ? player.getMainHandItem()
                : player.getOffhandItem().is(COMPASSES) ? player.getOffhandItem() : ItemStack.EMPTY;
    }

    /** The title of what {@code goal} names, a translation key; empty when no data pack has it. */
    public static Optional<String> title(RegistryAccess registries, CompassGoal goal) {
        return goal.wholeGroup()
                ? registries.lookupOrThrow(WorldRegistries.STRUCTURE_GROUP).getOptional(goal.id())
                        .map(StructureGroup::name)
                : registries.lookupOrThrow(WorldRegistries.WORLD_STRUCTURE).getOptional(goal.id())
                        .map(WorldStructure::title);
    }

    /** On both sides, so the arm swings at once. */
    public static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        if (!event.getItemStack().is(COMPASSES)) {
            return;
        }
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);
        if (event.getEntity() instanceof ServerPlayer player) {
            open(player);
        }
    }

    /** Opens the window of {@code player}'s compass, or says that nothing here can be found. */
    private static void open(ServerPlayer player) {
        List<Identifier> places = List.copyOf(CompassPlaces.in(player.level()).keySet());
        if (places.isEmpty()) {
            player.sendOverlayMessage(Component.translatable(GeneratedTexts.MESSAGE_COMPASS_NOTHING_HERE));
            return;
        }
        PacketDistributor.sendToPlayer(player, new OpenCompassPayload(places));
    }

    /**
     * Searches for the nearest {@code goal}; with {@code another}, for the nearest one that {@code player}'s compass did
     * not find before. A goal that does not exist or that the dimension cannot hold is refused.
     */
    public static void search(ServerPlayer player, CompassGoal goal, boolean another) {
        ItemStack compass = heldBy(player);
        Map<Holder<Structure>, Identifier> wanted =
                compass.isEmpty() ? Map.of() : CompassPlaces.of(player.level(), goal);
        if (wanted.isEmpty()) {
            return;
        }
        CompassTarget before = compass.get(CompassComponents.TARGET);
        List<Long> found = another && before != null && before.goal().equals(goal)
                && before.position().dimension().equals(player.level().dimension()) ? before.found() : List.of();
        Set<Long> passedOver = new HashSet<>(found);
        CompassSearches.start(player, wanted, passedOver,
                (searcher, result) -> end(searcher, compass, goal, found, result));
        PacketDistributor.sendToPlayer(player, new CompassSearchingPayload(Optional.of(goal)));
    }

    /** Ends {@code player}'s search and lets their compass point nowhere. */
    public static void clear(ServerPlayer player) {
        if (CompassSearches.isSearching(player)) {
            stopSearching(player);
        }
        ItemStack compass = heldBy(player);
        compass.remove(CompassComponents.TARGET);
        compass.remove(DataComponents.LODESTONE_TRACKER);
    }

    /** A search is over: the needle points at what it found, or a message says that it found nothing. */
    private static void end(ServerPlayer player, ItemStack compass, CompassGoal goal, List<Long> before,
            Optional<CompassSearches.Found> result) {
        PacketDistributor.sendToPlayer(player, new CompassSearchingPayload(Optional.empty()));
        if (result.isEmpty()) {
            player.sendOverlayMessage(nothingFound(player, goal, !before.isEmpty()));
            return;
        }
        // The compass that asked, wherever in the inventory it lies by now; one that is gone hands over to another.
        ItemStack points = player.getInventory().contains(stack -> stack == compass) ? compass : heldBy(player);
        if (points.isEmpty()) {
            return;
        }
        CompassSearches.Found found = result.get();
        GlobalPos position = GlobalPos.of(player.level().dimension(), found.position());
        points.set(CompassComponents.TARGET, new CompassTarget(goal, found.place(), position,
                CompassTarget.remembering(before, found.chunk())));
        points.set(DataComponents.LODESTONE_TRACKER, new LodestoneTracker(Optional.of(position), false));
        player.level().playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.LODESTONE_COMPASS_LOCK,
                SoundSource.PLAYERS, 1.0F, 1.0F);
    }

    private static Component nothingFound(ServerPlayer player, CompassGoal goal, boolean another) {
        String text = another ? GeneratedTexts.MESSAGE_COMPASS_NO_OTHER : GeneratedTexts.MESSAGE_COMPASS_NOT_FOUND;
        Component title = Component.translatable(title(player.registryAccess(), goal).orElse(""));
        return Component.translatable(text, title, String.format("%,d", CompassSearches.RADIUS_BLOCKS));
    }

    /** A search stays in its dimension: whoever leaves it ends the search. */
    public static void onChangedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            stopSearching(player);
        }
    }

    /** So does a death, which may take the player to another dimension without changing it. */
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            stopSearching(player);
        }
    }

    public static void onLoggedOut(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            CompassSearches.stop(player);
        }
    }

    private static void stopSearching(ServerPlayer player) {
        CompassSearches.stop(player);
        PacketDistributor.sendToPlayer(player, new CompassSearchingPayload(Optional.empty()));
    }
}
