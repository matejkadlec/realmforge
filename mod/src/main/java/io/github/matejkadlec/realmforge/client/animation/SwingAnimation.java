package io.github.matejkadlec.realmforge.client.animation;

import com.zigythebird.playeranim.animation.PlayerAnimationController;
import com.zigythebird.playeranimcore.animation.AnimationData;
import com.zigythebird.playeranimcore.animation.layered.IAnimation;
import com.zigythebird.playeranimcore.bones.PlayerAnimBone;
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
 *   as the arms go back to rest; with a one-handed weapon it keeps its own pose;</li>
 *   <li><b>the tool's place</b> ({@link SwungTool}) is where the animated arm holds it, for the trail that {@code
 *   client/render/SwingTrails} spawns behind it.</li>
 * </ul>
 */
final class SwingAnimation extends AimedCastAnimation {
    /** How many ticks before the animation's end the free hand lets go of a two-handed weapon. */
    private static final float RELEASE_TICKS = 3;

    private final PlayerAnimationController controller;
    private final WeaponMove move;
    private final float length;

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

    /** Where the tool is as this tick begins to be drawn, in the player's own view when {@code firstPerson}. */
    SwungTool tool(boolean firstPerson) {
        setupAnim(new AnimationData(0, 0, firstPerson));
        PlayerAnimBone arm = new PlayerAnimBone(arm(move.arm()));
        Vector3fc shoulder = shoulder(arm.getName());
        transform(arm);
        aim(arm, shoulder);
        return new SwungTool(controller.getAnimationTicks(),
                inWorld(arm, shoulder, move.shield() ? HeldTool.SHIELD_NEAR : HeldTool.BLADE_MIDDLE),
                inWorld(arm, shoulder, move.shield() ? HeldTool.SHIELD_FAR : HeldTool.BLADE_TIP));
    }

    @Override
    public void get3DTransform(PlayerAnimBone bone) {
        Vector3fc shoulder = shoulder(bone.getName());
        if (shoulder == null) {
            transform(bone);
        } else if (bone.getName().equals(arm(move.arm()))) {
            transform(bone);
            aim(bone, shoulder);
        } else {
            transform(bone);
            if (firstPersonPass) {
                aim(bone, shoulder);
            }
            if (move.bothHands()) {
                hold(bone, shoulder);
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
        Vector3fc weaponShoulder = shoulder(weaponArm.getName());
        transform(weaponArm);
        aim(weaponArm, weaponShoulder);
        Vector3f from = new Vector3f(shoulder).add(bone.position.x, -bone.position.y, bone.position.z);
        Vector3f reach = HeldTool.reach(from, inModel(weaponArm, weaponShoulder, HeldTool.POMMEL));
        float held = Mth.clamp((length - controller.getAnimationTicks()) / RELEASE_TICKS, 0, 1);
        // The short way round: an angle is ambiguous by a full turn.
        bone.rotation.lerp(new Vector3f(CastArms.nearest(reach.x, bone.rotation.x),
                CastArms.nearest(reach.y, bone.rotation.y), CastArms.nearest(reach.z, bone.rotation.z)), held);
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
