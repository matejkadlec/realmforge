package io.github.matejkadlec.realmforge.client.animation;

import net.minecraft.world.phys.Vec3;

/**
 * Where a swung weapon or shield was when it was last drawn, in the world (RLM-444): the line its trail streaks behind.
 *
 * @param ticks how far the swing's animation had played, in ticks
 * @param inner the middle of the blade, or one edge of the shield
 * @param outer the tip of the blade, or the shield's other edge
 */
public record SwungTool(float ticks, Vec3 inner, Vec3 outer) {
}
