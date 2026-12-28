package io.github.matejkadlec.realmforge.character.net;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.character.SpellPlan;
import io.github.matejkadlec.realmforge.spell.SpellRegistries;
import io.netty.buffer.ByteBuf;
import java.util.LinkedHashMap;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceKey;

/**
 * Client to server: the player clicked Confirm in the spellbook's Spell Tree tab, to spend the points they planned
 * there (architecture 10.1, 17.3; RLM-699). An intent: {@code SpellTrees} checks it again on the server and takes the
 * whole plan or nothing.
 */
public record SpendSpellPointsPayload(SpellPlan plan) implements CustomPacketPayload {
    public static final Type<SpendSpellPointsPayload> TYPE = new Type<>(Realmforge.id("spend_spell_points"));
    public static final StreamCodec<ByteBuf, SpendSpellPointsPayload> STREAM_CODEC = ByteBufCodecs.map(
            LinkedHashMap::new, ResourceKey.streamCodec(SpellRegistries.SPELL), ByteBufCodecs.VAR_INT,
            SpellPlan.MAX_SPELLS).map(ranks -> new SpendSpellPointsPayload(new SpellPlan(ranks)),
            payload -> new LinkedHashMap<>(payload.plan().ranks()));

    @Override
    public Type<SpendSpellPointsPayload> type() {
        return TYPE;
    }
}
