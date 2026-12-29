package io.github.matejkadlec.realmforge.client.animation;

import com.zigythebird.playeranim.animation.PlayerAnimationController;
import com.zigythebird.playeranimcore.animation.layered.IAnimation;
import com.zigythebird.playeranimcore.bones.PlayerAnimBone;
import javax.annotation.Nullable;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;
import org.joml.Vector3fc;

/**
 * A weapon move (RLM-444, architecture 11.6): the arm that holds the weapon or the shield ({@link WeaponMove}) plays
 * the animation, aimed as every cast animation's arms are, and two things follow from it:
 *
 * <ul>
 *   <li><b>the other arm</b> holds the end of a two-handed weapon's handle, wherever the swing takes it, and lets go
 *   as the arms go back to rest; with a one-handed weapon it keeps its own pose, which hangs on the body seen from
 *   outside and moves with the camera in first person;</li>
 *   <li><b>the tool's place</b> ({@link SwungTool}) is remembered every frame it is drawn, for the trail that
 *   {@code client/render/SwingTrails} spawns behind it.</li>
 * </ul>
 */
final class SwingAnimation extends AimedCastAnimation {
    /** How many ticks before the animation's end the free hand lets go of a two-handed weapon. */
    private static final float RELEASE_TICKS = 3;

    private final PlayerAnimationController controller;
    private final WeaponMove move;
    private final float length;
    @Nullable
    private SwungTool tool;

    /**
     * @param animation the {@code controller}'s animation, mirrored if the move is
     * @param length how long it plays, in ticks
     */
    SwingAnimation(AbstractClientPlayer player, PlayerAnimationController controller, IAnimation animation,
            WeaponMove move, float length) {
        super(player, animation);
        this.controller = controller;
        this.move = move;
        this.length = length;
    }

    /** Where the tool was last drawn, or null before the first frame of the swing. */
    @Nullable
    SwungTool tool() {
        return tool;
    }

    @Override
    public void get3DTransform(PlayerAnimBone bone) {
        Vector3fc shoulder = shoulder(bone.getName());
        if (shoulder == null) {
            transform(bone);
        } else if (bone.getName().equals(arm(move.arm()))) {
            transform(bone);
            aim(bone, shoulder);
            tool = new SwungTool(controller.getAnimationTicks(),
                    inWorld(bone, shoulder, move.shield() ? HeldTool.SHIELD_NEAR : HeldTool.BLADE_MIDDLE),
                    inWorld(bone, shoulder, move.shield() ? HeldTool.SHIELD_FAR : HeldTool.BLADE_TIP));
        } else {
            transform(bone);
            if (move.bothHands()) {
                hold(bone, shoulder);
            }
            // An arm that takes no part in the swing stays on the body, but in first person it would drift with it.
            if (move.bothHands() || firstPersonPass) {
                aim(bone, shoulder);
            }
        }
    }

    private void transform(PlayerAnimBone bone) {
        if (anim != null) {
            anim.get3DTransform(bone);
        }
    }

    /** Points the free arm {@code bone} at the end of the handle, less and less as the swing eases back to rest. */
    private void hold(PlayerAnimBone bone, Vector3fc shoulder) {
        PlayerAnimBone weaponArm = new PlayerAnimBone(arm(move.arm()));
        transform(weaponArm);
        Vector3f from = new Vector3f(shoulder).add(bone.position.x, -bone.position.y, bone.position.z);
        Vector3f reach = HeldTool.reach(from, inModel(weaponArm, shoulder(weaponArm.getName()), HeldTool.POMMEL));
        float held = Mth.clamp((length - controller.getAnimationTicks()) / RELEASE_TICKS, 0, 1);
        bone.rotation.lerp(reach, held);
    }

    /** The point {@code held} of the tool in model space, its arm as {@code bone} has it. */
    private Vector3f inModel(PlayerAnimBone bone, Vector3fc shoulder, Vector3fc held) {
        boolean right = move.arm() == HumanoidArm.RIGHT;
        PlayerAnimBone item = new PlayerAnimBone(right ? "right_item" : "left_item");
        transform(item);
        Vector3f pivot = new Vector3f(shoulder).add(bone.position.x, -bone.position.y, bone.position.z);
        return HeldTool.point(right, pivot, bone.rotation, item.rotation.x, held);
    }

    private Vec3 inWorld(PlayerAnimBone bone, Vector3fc shoulder, Vector3fc held) {
        return CastArms.inWorld(inModel(bone, shoulder, held), player.getPosition(partialTick),
                Mth.rotLerp(partialTick, player.yBodyRotO, player.yBodyRot), player.getScale());
    }

    private static String arm(HumanoidArm arm) {
        return arm == HumanoidArm.RIGHT ? RIGHT_ARM : LEFT_ARM;
    }
}
