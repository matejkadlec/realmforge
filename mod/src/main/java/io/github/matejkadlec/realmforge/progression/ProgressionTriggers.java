package io.github.matejkadlec.realmforge.progression;

import io.github.matejkadlec.realmforge.Realmforge;
import net.minecraft.advancements.CriterionTrigger;
import net.minecraft.core.registries.Registries;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Our criteria triggers, which complete advancements generated from content (architecture 16). */
public final class ProgressionTriggers {
    private static final DeferredRegister<CriterionTrigger<?>> TRIGGERS =
            DeferredRegister.create(Registries.TRIGGER_TYPE, Realmforge.MOD_ID);

    /** {@code realmforge:level_reached}: a player's character level changed, or they logged in. */
    public static final DeferredHolder<CriterionTrigger<?>, LevelReachedTrigger> LEVEL_REACHED =
            TRIGGERS.register("level_reached", LevelReachedTrigger::new);
    /** {@code realmforge:dungeon_completed}: a dungeon run the player was in the party of was completed. */
    public static final DeferredHolder<CriterionTrigger<?>, DungeonCompletedTrigger> DUNGEON_COMPLETED =
            TRIGGERS.register("dungeon_completed", DungeonCompletedTrigger::new);
    /** {@code realmforge:spell_cast}: the player's cast of a spell went off. */
    public static final DeferredHolder<CriterionTrigger<?>, SpellCastTrigger> SPELL_CAST =
            TRIGGERS.register("spell_cast", SpellCastTrigger::new);
    /** {@code realmforge:boss_defeated}: a boss the player damaged, or in whose arena they stood, died. */
    public static final DeferredHolder<CriterionTrigger<?>, BossDefeatedTrigger> BOSS_DEFEATED =
            TRIGGERS.register("boss_defeated", BossDefeatedTrigger::new);
    /** {@code realmforge:portal_frame_built}: the player completed a realm portal's frame, or lit a portal. */
    public static final DeferredHolder<CriterionTrigger<?>, PortalFrameBuiltTrigger> PORTAL_FRAME_BUILT =
            TRIGGERS.register("portal_frame_built", PortalFrameBuiltTrigger::new);
    /** {@code realmforge:dungeon_room_reached}: the player stands in a room of their dungeon run. */
    public static final DeferredHolder<CriterionTrigger<?>, DungeonRoomReachedTrigger> DUNGEON_ROOM_REACHED =
            TRIGGERS.register("dungeon_room_reached", DungeonRoomReachedTrigger::new);
    /** {@code realmforge:raid_wave_defeated}: a wave of a raid the player fought in, or stood near, was defeated. */
    public static final DeferredHolder<CriterionTrigger<?>, RaidWaveDefeatedTrigger> RAID_WAVE_DEFEATED =
            TRIGGERS.register("raid_wave_defeated", RaidWaveDefeatedTrigger::new);

    private ProgressionTriggers() {
    }

    static void register(IEventBus modBus) {
        TRIGGERS.register(modBus);
    }
}
