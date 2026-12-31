package io.github.matejkadlec.realmforge.spell;

import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.particles.ColorParticleOption;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * A look's burst over a creature's body, where a summon goes ({@link Summons}) and at both ends of a blink
 * ({@link BlinkEffect}). The server sends these particles, unlike a projectile's: the creature may be any entity type,
 * whose client knows nothing of its spell.
 */
final class LookBurst {
    /** How fast the burst flies out, in blocks per tick, as a projectile's impact does. */
    private static final double SPEED = 0.12;

    private LookBurst() {
    }

    /** Sends the burst over {@code body} as it stands, or stood, at {@code feet}. One packet per emitter and colour. */
    static void send(ServerLevel level, LivingEntity body, Vec3 feet, SpellLook look) {
        for (SpellLook.Burst burst : look.burst()) {
            Map<Integer, Integer> colors = new HashMap<>();
            for (int n = 0; n < burst.count(); n++) {
                colors.merge(look.color(body.getRandom(), burst.colors()), 1, Integer::sum);
            }
            double across = body.getBbWidth() / 2 * burst.spread();
            double up = body.getBbHeight() / 4 * burst.spread();
            colors.forEach((color, count) -> {
                Optional<ColorParticleOption> particle = TintedParticles.of(burst.particle(), color);
                particle.ifPresent(option -> level.sendParticles(option, feet.x, feet.y + body.getBbHeight() / 2,
                        feet.z, count, across, up, across, SPEED * burst.spread()));
            });
        }
    }
}
