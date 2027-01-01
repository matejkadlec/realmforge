package io.github.matejkadlec.realmforge.dungeon.instance;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.github.matejkadlec.realmforge.boss.Boss;
import io.github.matejkadlec.realmforge.boss.BossRegistries;
import java.util.Optional;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;

/**
 * The boss whose lair ends a run and whose death completes it (RLM-741, architecture 15.5).
 *
 * @param boss its entry of {@code realmforge:boss}
 * @param summon how a player calls it at the lair's altar; empty when it stands in the lair from the start
 */
public record LairBoss(ResourceKey<Boss> boss, Optional<Summon> summon) {
    public static final Codec<LairBoss> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            ResourceKey.codec(BossRegistries.BOSS).fieldOf("boss").forGetter(LairBoss::boss),
            Summon.CODEC.optionalFieldOf("summon").forGetter(LairBoss::summon)
    ).apply(instance, LairBoss::new));

    /**
     * What calls a boss at its altar.
     *
     * @param item the item a player uses on it
     * @param consume whether calling the boss uses one up
     */
    public record Summon(Identifier item, boolean consume) {
        public static final Codec<Summon> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Identifier.CODEC.fieldOf("item").forGetter(Summon::item),
                Codec.BOOL.optionalFieldOf("consume", false).forGetter(Summon::consume)
        ).apply(instance, Summon::new));
    }
}
