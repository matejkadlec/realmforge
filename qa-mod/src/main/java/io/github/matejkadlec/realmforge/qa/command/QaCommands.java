package io.github.matejkadlec.realmforge.qa.command;

import net.minecraft.commands.Commands;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * The {@code /qa} developer commands (operators only): {@code /qa instance} for instances, {@code /qa dungeon} for
 * dungeon types and their layouts, {@code /qa state} for the player state attachments, {@code /qa stats} and
 * {@code /qa level} for stats and levels, {@code /qa mob} for a mob's level and scaling, {@code /qa character} for
 * race and class, {@code /qa dummy} for the training dummy, {@code /qa spell} for spells, {@code /qa resource} for
 * keeping a resource full, {@code /qa inventory} for clearing the inventory, {@code /qa loot} for a container with
 * a container loot table, {@code /qa realm} for
 * realms, {@code /qa room} for the hand-designed rooms, {@code /qa setpiece} for the set-piece workshop jig, {@code /qa puppet} for a fake player to watch,
 * {@code /qa run} for several commands in one line.
 * Brigadier merges every registration of the {@code /qa} literal, so other QA tools register their own subtree under
 * it (for example {@code /qa cast}).
 */
public final class QaCommands {
    private QaCommands() {
    }

    public static void register(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("qa")
                .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                .then(InstanceCommands.build())
                .then(DungeonCommands.build())
                .then(StateCommands.build())
                .then(StatsCommands.build())
                .then(LevelCommands.build())
                .then(MobCommands.build())
                .then(BossCommands.build())
                .then(CharacterCommands.build())
                .then(SpecCommands.build())
                .then(DummyCommands.build())
                .then(SpellCommands.build())
                .then(ResourceCommands.build())
                .then(InventoryCommands.build())
                .then(LootCommands.build())
                .then(RealmCommands.build())
                .then(RoomCommands.build())
                .then(SetPieceCommands.build())
                .then(PuppetCommands.build())
                .then(RunCommands.build()));
    }
}
