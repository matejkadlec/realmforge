package io.github.matejkadlec.realmforge.client.render;

import io.github.matejkadlec.realmforge.client.animation.CastAnimation;
import io.github.matejkadlec.realmforge.client.animation.SwungTool;
import io.github.matejkadlec.realmforge.client.spell.ClientCasts;
import io.github.matejkadlec.realmforge.spell.CombatState.Cast;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellLook;
import io.github.matejkadlec.realmforge.spell.Spells;
import io.github.matejkadlec.realmforge.spell.TintedParticles;
import io.github.matejkadlec.realmforge.spell.Visuals;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.Holder;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/**
 * The trail behind a swung weapon or shield (RLM-444, architecture 11.6): while a player's swing strikes, the {@code
 * swing} emitters of its spell's look spawn along the way the tool took since the last tick ({@link SwingPath}). Where
 * it is comes from the animation itself ({@link CastAnimation#swungTool}), in first person and seen from outside alike,
 * so the trail always follows the blade. Main thread only.
 */
public final class SwingTrails {
    /** How fast a streak drifts after the tool, in blocks per tick: next to nothing, it only gives its direction. */
    private static final double DRIFT = 0.02;
    /** Where each swinging player's tool was a tick ago, by entity id. */
    private static final Map<Integer, SwungTool> LAST = new HashMap<>();

    private SwingTrails() {
    }

    /** Called once from {@code RealmforgeClient}. */
    public static void register() {
        // After the players' animations moved on and before the particles tick: a particle waits for its engine's next
        // tick to show, so one spawned at the end of the client tick would trail a tick behind the blade.
        NeoForge.EVENT_BUS.addListener(LevelTickEvent.Post.class, event -> {
            if (event.getLevel() instanceof ClientLevel level) {
                tick(level);
            }
        });
        NeoForge.EVENT_BUS.addListener(ClientPlayerNetworkEvent.LoggingOut.class, event -> LAST.clear());
    }

    private static void tick(ClientLevel level) {
        Map<Integer, Cast> casts = ClientCasts.all();
        LAST.keySet().removeIf(id -> !casts.containsKey(id) || !casts.get(id).swing());
        if (!FormingCurves.swirls(Minecraft.getInstance().isPaused(), level.tickRateManager().runsNormally())) {
            return;
        }
        casts.forEach((casterId, cast) -> {
            Entity caster = cast.swing() ? level.getEntity(casterId) : null;
            if (caster == null) {
                return;
            }
            CastAnimation.swungTool(caster, SpellForming.firstPerson(caster)).ifPresent(tool -> {
                SwungTool last = LAST.put(casterId, tool);
                if (last != null) {
                    Spells.get(level.registryAccess(), cast.spell()).map(Holder::value)
                            .ifPresent(spell -> trail(level, spell, last, tool));
                }
            });
        });
    }

    /** The trail of one tick: the tool went from {@code last} to {@code tool}. */
    private static void trail(ClientLevel level, Spell spell, SwungTool last, SwungTool tool) {
        Optional<SpellLook> look = spell.visuals().map(Visuals::look).map(Holder::value);
        if (look.isEmpty()) {
            return;
        }
        RandomSource random = level.getRandom();
        for (SpellLook.Swing swing : look.get().swing()) {
            int count = Mth.floor(swing.perTick())
                    + (random.nextFloat() < swing.perTick() - Mth.floor(swing.perTick()) ? 1 : 0);
            for (SwingPath.Streak streak : SwingPath.streaks(last, tool, spell.cast().hitTick(), count)) {
                Vec3 at = streak.at();
                Vec3 drift = streak.along().scale(DRIFT);
                TintedParticles.of(swing.particle(), look.get().color(random, swing.colors())).ifPresent(
                        particle -> level.addParticle(particle, at.x, at.y, at.z, drift.x, drift.y, drift.z));
            }
        }
    }
}
