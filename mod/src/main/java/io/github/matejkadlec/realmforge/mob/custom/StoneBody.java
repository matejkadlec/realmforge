package io.github.matejkadlec.realmforge.mob.custom;

import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.state.BlockState;

/** How a mob of ours that is made of a block breaks apart, and the lookup of the sounds its content names. */
final class StoneBody {
    /** Break particles per cubic block of the mob's hitbox, and the most a death bursts into. */
    private static final double PARTICLES_PER_BLOCK = 40;
    private static final int MAX_PARTICLES = 160;

    private StoneBody() {
    }

    /** The break particles of {@code block}, flying to every side from all of the mob's hitbox, as a mined block's do. */
    static void burst(ServerLevel level, LivingEntity mob, BlockState block) {
        double volume = mob.getBbWidth() * mob.getBbWidth() * mob.getBbHeight();
        int count = Mth.clamp((int) Math.round(volume * PARTICLES_PER_BLOCK), 12, MAX_PARTICLES);
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, block), mob.getX(),
                mob.getY() + mob.getBbHeight() / 2, mob.getZ(), count, mob.getBbWidth() / 3, mob.getBbHeight() / 3,
                mob.getBbWidth() / 3, 0.15);
    }

    /** The break particles of {@code block} at the mob's feet, as it stirs from the ground. */
    static void crumble(ServerLevel level, LivingEntity mob, BlockState block) {
        double area = mob.getBbWidth() * mob.getBbWidth();
        int count = Mth.clamp((int) Math.round(area * PARTICLES_PER_BLOCK / 2), 12, MAX_PARTICLES);
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, block), mob.getX(), mob.getY() + 0.1,
                mob.getZ(), count, mob.getBbWidth() / 2, 0.05, mob.getBbWidth() / 2, 0.1);
    }

    /** The sound event of {@code id}, or {@code fallback} when it names none or the game has no such sound. */
    static @Nullable SoundEvent sound(Optional<Identifier> id, @Nullable SoundEvent fallback) {
        if (id.isEmpty()) {
            return fallback;
        }
        SoundEvent sound = BuiltInRegistries.SOUND_EVENT.getValue(id.get());
        return sound == null ? fallback : sound;
    }
}
