package io.github.matejkadlec.realmforge.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceKey;

/**
 * What makes a mob a summon ({@code realmforge:summoned}, RLM-818): who owns it, which spell brought it and how long it
 * stays. A mutable value that {@link Summons} counts down every tick; its clients know the owner and the spell only.
 */
public final class Summoned {
    static final Codec<Summoned> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                    UUIDUtil.CODEC.fieldOf("owner").forGetter(Summoned::owner),
                    ResourceKey.codec(SpellRegistries.SPELL).fieldOf("spell").forGetter(Summoned::spell),
                    Codec.INT.optionalFieldOf("ticks_left").forGetter(Summoned::ticksLeft))
            .apply(instance, (owner, spell, ticksLeft) -> new Summoned(owner, spell, ticksLeft, true)));

    static final StreamCodec<RegistryFriendlyByteBuf, Summoned> STREAM_CODEC = StreamCodec.composite(
            UUIDUtil.STREAM_CODEC, Summoned::owner,
            ResourceKey.streamCodec(SpellRegistries.SPELL), Summoned::spell,
            (owner, spell) -> new Summoned(owner, spell, Optional.empty(), false));

    private final UUID owner;
    private final ResourceKey<Spell> spell;
    private Optional<Integer> ticksLeft;
    /** Whether it was read from a save and has not been followed since. Transient, as is everything below. */
    private boolean loaded;
    /** The ticks in a row its owner has not been in its level. */
    private int ownerlessTicks;
    /** Whether its owner chose its present target. */
    private boolean led;

    private Summoned(UUID owner, ResourceKey<Spell> spell, Optional<Integer> ticksLeft, boolean loaded) {
        this.owner = owner;
        this.spell = spell;
        this.ticksLeft = ticksLeft;
        this.loaded = loaded;
    }

    /** A new summon of {@code owner}'s {@code spell}, for {@code ticksLeft} ticks or as long as its owner is there. */
    static Summoned by(UUID owner, ResourceKey<Spell> spell, Optional<Integer> ticksLeft) {
        return new Summoned(owner, spell, ticksLeft, false);
    }

    /** The same owner, spell and time left, for a mob that comes out of this one (a slime's split children). */
    Summoned copy() {
        return new Summoned(owner, spell, ticksLeft, false);
    }

    public UUID owner() {
        return owner;
    }

    public ResourceKey<Spell> spell() {
        return spell;
    }

    /** The ticks until its lifetime ends; empty without one, and on clients. */
    public Optional<Integer> ticksLeft() {
        return ticksLeft;
    }

    /** Counts a tick of its lifetime; returns whether it is over. */
    boolean age() {
        ticksLeft = ticksLeft.map(ticks -> ticks - 1);
        return ticksLeft.filter(ticks -> ticks <= 0).isPresent();
    }

    /** Whether it was just loaded from a save: true once. */
    boolean takeLoaded() {
        boolean was = loaded;
        loaded = false;
        return was;
    }

    /** Counts a tick with or without its owner in its level; returns the ticks in a row without. */
    int ownerless(boolean absent) {
        ownerlessTicks = absent ? ownerlessTicks + 1 : 0;
        return ownerlessTicks;
    }

    boolean isLed() {
        return led;
    }

    void setLed(boolean led) {
        this.led = led;
    }
}
