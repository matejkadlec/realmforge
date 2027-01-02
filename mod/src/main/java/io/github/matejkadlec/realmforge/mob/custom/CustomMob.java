package io.github.matejkadlec.realmforge.mob.custom;

import com.geckolib.animatable.GeoEntity;
import com.geckolib.animatable.instance.AnimatableInstanceCache;
import com.geckolib.animatable.manager.AnimatableManager;
import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import com.geckolib.animation.object.PlayState;
import com.geckolib.constant.DefaultAnimations;
import com.geckolib.util.GeckoLibUtil;
import io.github.matejkadlec.realmforge.effect.EffectLooks;
import io.github.matejkadlec.realmforge.effect.StatusEffect;
import io.github.matejkadlec.realmforge.mob.ai.Wandering;
import io.github.matejkadlec.realmforge.spell.CombatState;
import io.github.matejkadlec.realmforge.spell.Lookalike;
import io.github.matejkadlec.realmforge.spell.LungeEffect;
import io.github.matejkadlec.realmforge.spell.LungeLine;
import io.github.matejkadlec.realmforge.spell.Lunges;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellCast;
import io.github.matejkadlec.realmforge.spell.SpellTarget;
import io.github.matejkadlec.realmforge.spell.SpellVisuals;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.stream.Collectors;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.fluids.FluidType;

/**
 * A custom mob (architecture 14.2): the base of the archetypes in {@code content/mobs/} pick ({@link MeleeMob},
 * {@link CasterMob}). A hostile {@link Monster}, so it gets a level and its scaling like every hostile mob
 * (architecture 14.1), and a GeckoLib animatable: it walks, idles and fights with the animations of its model
 * ({@code assets/realmforge/geckolib/}).
 *
 * <p>The goals come from its {@link CustomMobSpec}: it targets players that hurt it or that it sees, fights as its
 * archetype does, and idles as the spec says ({@link CustomMobSpec.Idle}): it wanders as vanilla's mobs do
 * ({@link Wandering}), a guard keeps to its post, or a lurker sleeps like a rock until a player comes near
 * ({@link Lurking}). Vanilla's {@code Mob} constructor
 * registers goals before a subclass's fields exist, so this class registers them itself once the spec is set.
 *
 * <p>Clients see a cast of a cast-time or channelled spell in progress through a synced value ({@link #castAnimation}),
 * which plays the model's animation the spell names for as long as the cast runs, whichever archetype casts: its arms
 * raised ({@code attack.cast}), or its fists slamming up and down ({@code attack.slam}); a quadruped
 * ({@link CustomMobSpec.Rig}) crouches ({@code attack.crouch}) or curls up ({@code attack.curl}). A projectile its spell
 * forms grows in its raised hands, or before a quadruped's face, where its spec says ({@link SpellVisuals.Hands}).
 *
 * <p>What a cast will do to the ground is marked while it runs, in dark grey dust, so a player can step out of it: the
 * ring of an area ({@link #landing}), or the line a lunge goes along ({@link #lungePath}). During the lunge itself its AI
 * step waits, and clients know of it through another synced value ({@link #isLunging}), for which a quadruped plays
 * {@code move.lunge}.
 *
 * <ul>
 *   <li><b>Variants:</b> a mob with variants rolls one by weight when it is created on the server, saves it and
 *   syncs it, so clients draw its texture; it drops its variant's loot table instead of the type's.</li>
 *   <li><b>Sounds:</b> its spec's, played as vanilla plays a mob's; steps at full volume (the sound event carries its
 *   own), or none for a mob that walks silently.</li>
 *   <li><b>Enraging:</b> a mob with {@link CustomMobSpec.Enrage} gives itself an effect once, when its health falls
 *   below a share (RLM-754: the Hewn Sentinel below 30 %).</li>
 *   <li><b>Breaking apart:</b> a mob with death particles bursts into its block's break particles when it dies, as a
 *   mined block does, and its body is gone at once instead of falling over.</li>
 * </ul>
 *
 * <p>Light does not matter to it: vanilla's monsters prefer dark spots ({@code Monster#getWalkTargetValue}), which
 * also keeps a spawner from spawning them in a lit room; a custom mob stands in torchlit dungeons.
 */
public abstract class CustomMob extends Monster implements GeoEntity, SpellVisuals.Hands, Lookalike {
    private static final String POST = "realmforge:post";
    private static final String VARIANT = "realmforge:variant";
    private static final String ENRAGED = "realmforge:enraged";
    private static final String ASLEEP_KEY = "realmforge:asleep";
    private static final EntityDataAccessor<Integer> DATA_VARIANT =
            SynchedEntityData.defineId(CustomMob.class, EntityDataSerializers.INT);
    /** The cast in progress's animation, by its ordinal plus 1; 0 while it casts nothing. */
    private static final EntityDataAccessor<Byte> CAST_ANIMATION =
            SynchedEntityData.defineId(CustomMob.class, EntityDataSerializers.BYTE);
    /** Whether it lunges ({@link Lunges}). */
    private static final EntityDataAccessor<Boolean> LUNGING =
            SynchedEntityData.defineId(CustomMob.class, EntityDataSerializers.BOOLEAN);
    /** Whether it sleeps ({@link Lurking}). */
    private static final EntityDataAccessor<Boolean> ASLEEP =
            SynchedEntityData.defineId(CustomMob.class, EntityDataSerializers.BOOLEAN);
    /** How often, in ticks, the ring that marks where a cast's area lands shows. */
    private static final int LANDING_RING_INTERVAL = 4;
    /** How often, in ticks, the line that marks where a cast's lunge goes shows. */
    private static final int LUNGE_PATH_INTERVAL = 5;
    /** The space between two particles of a ring, in blocks. */
    private static final double LANDING_RING_SPACING = 0.6;
    /** How far above the ground a marker's particles show, in blocks. */
    private static final double MARKER_HEIGHT = 0.1;
    /** How far above and below the straight way a lunge's line looks for the ground, in blocks. */
    private static final double GROUND_ABOVE = 1;
    private static final double GROUND_BELOW = 4;
    /** The markers' particles: dark grey dust (Matěj's playtest of Astone, 2026-10-29: grey, not orange or purple). */
    private static final DustParticleOptions MARKER = new DustParticleOptions(0x4A4A4A, 1.5F);
    private static final SpellCast.Animation[] ANIMATIONS = SpellCast.Animation.values();
    private static final Map<SpellCast.Animation, RawAnimation> CAST_LOOPS = Arrays.stream(ANIMATIONS).collect(
            Collectors.toUnmodifiableMap(Function.identity(),
                    animation -> animation.held() ? RawAnimation.begin().thenPlayAndHold(animation.modelAnimation())
                            : RawAnimation.begin().thenLoop(animation.modelAnimation())));
    private static final RawAnimation LUNGE = RawAnimation.begin().thenLoop("move.lunge");
    private static final RawAnimation CURLED = RawAnimation.begin().thenLoop("misc.curled");
    private final CustomMobSpec spec;
    private final AnimatableInstanceCache animations = GeckoLibUtil.createInstanceCache(this);
    /** Where a guard stands: the spot where it first stood on the ground. */
    private @Nullable BlockPos post;
    /** Whether it has enraged, which it does once in its life ({@link CustomMobSpec.Enrage}). */
    private boolean enraged;
    /** A lurker's sleep and waking, on the server; null for every other mob and on clients. */
    private @Nullable Lurking lurking;

    protected CustomMob(EntityType<? extends CustomMob> type, Level level, CustomMobSpec spec) {
        super(type, level);
        this.spec = spec;
        if (level instanceof ServerLevel) {
            addGoals();
            if (!spec.variants().isEmpty()) {
                entityData.set(DATA_VARIANT, rollVariant(spec.variants()));
            }
            spec.lurk().ifPresent(rule -> {
                lurking = new Lurking(this, rule);
                lurking.set(true);
            });
        }
    }

    public CustomMobSpec spec() {
        return spec;
    }

    /** Where a guard stands, once it has stood on the ground; empty for a mob that strolls. */
    public Optional<BlockPos> post() {
        return Optional.ofNullable(post);
    }

    /** Whether it is a guard standing at its post. */
    public boolean atPost() {
        return post != null && ReturnToPostGoal.atPost(this, post);
    }

    /** Its variant, on the server and on clients; empty for a mob of one kind. */
    public Optional<CustomMobSpec.Variant> variant() {
        List<CustomMobSpec.Variant> variants = spec.variants();
        return variants.isEmpty() ? Optional.empty()
                : Optional.of(variants.get(Mth.clamp(entityData.get(DATA_VARIANT), 0, variants.size() - 1)));
    }

    /** Makes it the variant {@code id}; whether it has one of that id. Tests and the QA tools pick one this way. */
    public boolean setVariant(String id) {
        for (int index = 0; index < spec.variants().size(); index++) {
            if (spec.variants().get(index).id().equals(id)) {
                entityData.set(DATA_VARIANT, index);
                return true;
            }
        }
        return false;
    }

    /** As a custom mob's decoy, it is of the same variant (RLM-822). */
    @Override
    public void lookLike(LivingEntity other) {
        if (other instanceof CustomMob mob) {
            mob.variant().ifPresent(variant -> setVariant(variant.id()));
        }
    }

    /** The loot table of its variant, {@code realmforge:entities/<mob>/<variant>}; empty without variants. */
    public Optional<ResourceKey<LootTable>> variantLootTable() {
        Identifier type = BuiltInRegistries.ENTITY_TYPE.getKey(getType());
        return variant().map(variant -> ResourceKey.create(Registries.LOOT_TABLE,
                type.withPath("entities/" + type.getPath() + "/" + variant.id())));
    }

    private int rollVariant(List<CustomMobSpec.Variant> variants) {
        int total = variants.stream().mapToInt(CustomMobSpec.Variant::weight).sum();
        int roll = getRandom().nextInt(total);
        for (int index = 0; index < variants.size(); index++) {
            roll -= variants.get(index).weight();
            if (roll < 0) {
                return index;
            }
        }
        return variants.size() - 1;
    }

    /** Whether a cast-time or channelled spell of this mob is in progress, on the server and on clients. */
    public boolean isCasting() {
        return castAnimation().isPresent();
    }

    /** How it moves for the cast-time or channelled spell in progress, if any, on the server and on clients. */
    public Optional<SpellCast.Animation> castAnimation() {
        int value = entityData.get(CAST_ANIMATION);
        return value > 0 && value <= ANIMATIONS.length ? Optional.of(ANIMATIONS[value - 1]) : Optional.empty();
    }

    /**
     * Whether it rushes or leaps along the line of a {@code realmforge:lunge} now (RLM-932), on the server and, a tick
     * later, on clients.
     */
    public boolean isLunging() {
        return level().isClientSide() ? entityData.get(LUNGING) : Lunges.isLunging(this);
    }

    /** Whether it is a lurker that sleeps, on the server and on clients. */
    public boolean isAsleep() {
        return entityData.get(ASLEEP);
    }

    /** Whether it sleeps or, on the server, still wakes: it neither moves nor attacks. */
    private boolean isDormant() {
        return isAsleep() || lurking != null && lurking.isWaking();
    }

    /** Wakes a sleeping lurker as a player who comes near does; nothing for any other mob. */
    public void wakeUp() {
        if (lurking != null && level() instanceof ServerLevel level) {
            lurking.wake(level);
        }
    }

    /**
     * Puts a lurker to sleep, or has it fully awake, at once; nothing for any other mob. Tests and the QA tools do this;
     * it sleeps and wakes by itself through {@link Lurking}.
     */
    public void setAsleep(boolean asleep) {
        if (lurking != null) {
            lurking.set(asleep);
        }
    }

    /** What clients see; {@link Lurking} alone calls it. */
    void showAsleep(boolean asleep) {
        entityData.set(ASLEEP, asleep);
    }

    /**
     * While it lunges, sleeps or wakes it does nothing else: its whole AI step waits, as vanilla's for a stunned
     * ravager.
     */
    @Override
    protected boolean isImmobile() {
        return super.isImmobile() || isLunging() || isDormant();
    }

    /** Nobody who bumps into a sleeping lurker moves it, nor does flowing water. */
    @Override
    public boolean isPushable() {
        return super.isPushable() && !isDormant();
    }

    @Override
    public boolean isPushedByFluid(FluidType type) {
        return super.isPushedByFluid(type) && !isDormant();
    }

    /** Vanilla turns a standing mob's body after its head; a sleeping one lies as it lay down. */
    @Override
    protected void tickHeadTurn(float yBodyRotT) {
        if (isDormant()) {
            yBodyRot = getYRot();
            yHeadRot = getYRot();
        } else {
            super.tickHeadTurn(yBodyRotT);
        }
    }

    /** A hit that hurts it wakes it. */
    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float damage) {
        boolean hurt = super.hurtServer(level, source, damage);
        if (hurt && isAlive()) {
            wakeUp();
        }
        return hurt;
    }

    /** Where the area of a cast lands: the middle and the radius of the ring that marks it. */
    public record Landing(Vec3 middle, double radius) {
    }

    /**
     * Where the area of its cast in progress will land, when the spell's first effect is an area: round the entity the
     * cast acts on (itself, or its target where it stands now), or round the ground point the cast was aimed at when
     * it began. On the server only.
     */
    public Optional<Landing> landing() {
        return castTarget().flatMap(target -> castSpell().flatMap(MobAbilities::landingArea)
                .map(area -> new Landing(target.entity().map(Entity::position).orElse(target.position()),
                        area.radius())));
    }

    /**
     * The way a cast's lunge will go: the points on the ground that mark it, from the mob to its end, and the landing
     * round that end, if the lunge has one.
     */
    public record LungePath(List<Vec3> points, Optional<Landing> landing) {
    }

    /**
     * Where its cast in progress will lunge, when the spell's first effect is one: from where it stands through the
     * ground point the cast was aimed at when it began ({@link LungeLine}). On the server only.
     */
    public Optional<LungePath> lungePath() {
        return castTarget().flatMap(target -> castSpell().flatMap(MobAbilities::lunge).map(lunge -> {
            List<Vec3> points = Lunges.line(this, target.position(), lunge).points().stream().map(this::toGround)
                    .toList();
            return new LungePath(points, lunge.landing().map(LungeEffect.Reach::radius)
                    .map(radius -> new Landing(points.getLast(), radius)));
        }));
    }

    private Optional<SpellTarget> castTarget() {
        return Spells.currentCastTarget(this);
    }

    private Optional<Spell> castSpell() {
        return Spells.currentCast(this).map(CombatState.Cast::spell)
                .flatMap(key -> Spells.get(registryAccess(), key)).map(spell -> spell.value());
    }

    /** {@code point} moved up or down onto the ground near it, or as it is where there is none or it lies in a block. */
    private Vec3 toGround(Vec3 point) {
        BlockHitResult ground = level().clip(new ClipContext(point.add(0, GROUND_ABOVE, 0),
                point.add(0, -GROUND_BELOW, 0), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        return ground.getType() == HitResult.Type.MISS || ground.isInside() ? point : ground.getLocation();
    }

    /** While it casts, particles mark where the cast's area lands ({@link #landing}) or its lunge goes. */
    private void markCast(ServerLevel level) {
        if (tickCount % LANDING_RING_INTERVAL == 0) {
            landing().ifPresent(landing -> markRing(level, landing));
        }
        if (tickCount % LUNGE_PATH_INTERVAL == 0) {
            lungePath().ifPresent(path -> {
                path.points().forEach(point -> mark(level, point.x, point.y, point.z));
                path.landing().ifPresent(landing -> markRing(level, landing));
            });
        }
    }

    private static void markRing(ServerLevel level, Landing landing) {
        int count = Mth.ceil(2 * Math.PI * landing.radius() / LANDING_RING_SPACING);
        for (int i = 0; i < count; i++) {
            double angle = 2 * Math.PI * i / count;
            mark(level, landing.middle().x + Math.cos(angle) * landing.radius(), landing.middle().y,
                    landing.middle().z + Math.sin(angle) * landing.radius());
        }
    }

    private static void mark(ServerLevel level, double x, double y, double z) {
        // A telegraph: forced, so it shows in full whatever the Particles option says (ADR 0073 decision 4).
        level.sendParticles(MARKER, true, true, x, y + MARKER_HEIGHT, z, 1, 0, 0, 0, 0);
    }

    /**
     * On a client, a mob drawn in ice (Frozen, RLM-539) is fully frozen, so GeckoLib's renderer shakes it as vanilla
     * shakes a mob in powder snow; the server keeps vanilla's answer, so the ice never hurts it as freezing does.
     */
    @Override
    public boolean isFullyFrozen() {
        return super.isFullyFrozen() || level().isClientSide() && EffectLooks.has(this, StatusEffect.Look.ICE);
    }

    @Override
    public Vec3 formingHands() {
        return new Vec3(0, spec.hands().up(), spec.hands().ahead());
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder entityData) {
        super.defineSynchedData(entityData);
        entityData.define(DATA_VARIANT, 0);
        entityData.define(CAST_ANIMATION, (byte) 0);
        entityData.define(LUNGING, false);
        entityData.define(ASLEEP, false);
    }

    @Override
    protected final void registerGoals() {
        // Called by Mob's constructor, before the spec is set; see addGoals.
    }

    private void addGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        addFightGoals();
        switch (spec.idle()) {
            case GUARD -> goalSelector.addGoal(5, new ReturnToPostGoal(this));
            case STROLL -> {
                // Vanilla's wandering, at the Zombified Piglin's speed (mob/ai/Wandering).
                goalSelector.addGoal(Wandering.PRIORITY, new WaterAvoidingRandomStrollGoal(this,
                        Wandering.speedModifier(getAttributeBaseValue(Attributes.MOVEMENT_SPEED))));
                goalSelector.addGoal(Wandering.LOOK_PRIORITY, new RandomLookAroundGoal(this));
            }
            // Awake without a target it waits where it stands until it sleeps again.
            case LURK -> {
            }
        }
        goalSelector.addGoal(Wandering.LOOK_PRIORITY, new LookAtPlayerGoal(this, Player.class, Wandering.LOOK_RANGE));
        addTargetGoals();
    }

    /** The archetype's fighting goals, at priority 1 to 4. */
    protected abstract void addFightGoals();

    /** Whom it fights: whoever hurts it, and the nearest player it sees. */
    protected void addTargetGoals() {
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        if (post == null && spec.idle() == CustomMobSpec.Idle.GUARD && onGround()) {
            post = blockPosition();
        }
    }

    /**
     * After the AI step, which a stun skips (RLM-532), so the cast animation also ends with a cast the stun
     * interrupted, and a stunned mob enrages too. It marks what its cast will do as well.
     */
    @Override
    public void aiStep() {
        super.aiStep();
        if (level() instanceof ServerLevel level) {
            enrage();
            entityData.set(LUNGING, isLunging());
            entityData.set(CAST_ANIMATION, (byte) Spells.currentCast(this)
                    .flatMap(cast -> Spells.get(registryAccess(), cast.spell()))
                    .map(spell -> spec.rig().shown(spell.value().cast().animation()).ordinal() + 1)
                    .orElse(0).intValue());
            if (isAlive()) {
                markCast(level);
                if (lurking != null && !isNoAi()) {
                    lurking.tick(level);
                }
            }
        }
    }

    /** Below its spec's share of health it gets its effect, once in its life and until it dies (RLM-754). */
    private void enrage() {
        if (enraged || !isAlive()) {
            return;
        }
        spec.enrage().filter(rule -> getHealth() < getMaxHealth() * rule.belowHealth()).ifPresent(rule -> {
            enraged = true;
            BuiltInRegistries.MOB_EFFECT.get(rule.effect()).ifPresent(effect ->
                    addEffect(new MobEffectInstance(effect, MobEffectInstance.INFINITE_DURATION,
                            rule.level() - 1)));
        });
    }

    @Override
    public float getWalkTargetValue(BlockPos pos, LevelReader level) {
        return 0.0F;
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        if (post != null) {
            output.store(POST, BlockPos.CODEC, post);
        }
        variant().ifPresent(variant -> output.putString(VARIANT, variant.id()));
        if (enraged) {
            output.putBoolean(ENRAGED, true);
        }
        if (lurking != null) {
            output.putBoolean(ASLEEP_KEY, isAsleep());
        }
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        post = input.read(POST, BlockPos.CODEC).orElse(null);
        input.getString(VARIANT).ifPresent(this::setVariant);
        enraged = input.getBooleanOr(ENRAGED, false);
        // A summoned one's data does not say: it sleeps, as every lurker does when it spawns.
        setAsleep(input.getBooleanOr(ASLEEP_KEY, true));
    }

    @Override
    protected void dropFromLootTable(ServerLevel level, DamageSource source, boolean playerKilled) {
        Optional<ResourceKey<LootTable>> variantTable = variantLootTable();
        // A loot table a command set (DeathLootTable) wins over the variant's, as it does over the type's.
        if (variantTable.isPresent() && getLootTable().equals(getType().getDefaultLootTable())) {
            dropFromLootTable(level, source, playerKilled, variantTable.get());
        } else {
            super.dropFromLootTable(level, source, playerKilled);
        }
    }

    @Override
    public void die(DamageSource source) {
        boolean wasDead = dead;
        super.die(source);
        if (!wasDead && dead && level() instanceof ServerLevel level) {
            deathParticles().ifPresent(block -> StoneBody.burst(level, this, block.defaultBlockState()));
        }
    }

    /** A mob that breaks apart is gone at once: no falling over, no smoke. */
    @Override
    protected void tickDeath() {
        if (deathParticles().isEmpty()) {
            super.tickDeath();
            return;
        }
        deathTime++;
        if (!level().isClientSide() && !isRemoved()) {
            remove(RemovalReason.KILLED);
        }
    }

    /** The block it is made of, whose break particles it bursts into. */
    Optional<Block> deathParticles() {
        return spec.deathParticles().map(BuiltInRegistries.BLOCK::getValue).filter(block -> block != Blocks.AIR);
    }

    @Override
    protected @Nullable SoundEvent getAmbientSound() {
        return isAsleep() ? null : StoneBody.sound(spec.sounds().ambient(), super.getAmbientSound());
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return StoneBody.sound(spec.sounds().hurt(), super.getHurtSound(source));
    }

    @Override
    protected SoundEvent getDeathSound() {
        return StoneBody.sound(spec.sounds().death(), super.getDeathSound());
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState block) {
        if (spec.sounds().silentSteps()) {
            return;
        }
        SoundEvent step = StoneBody.sound(spec.sounds().step(), null);
        if (step == null) {
            super.playStepSound(pos, block);
        } else {
            playSound(step, 1.0F, 1.0F);
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(spec.lurk().map(CustomMob::lurkController)
                .orElseGet(DefaultAnimations::genericWalkIdleController));
        addActionControllers(controllers);
        controllers.add(new AnimationController<CustomMob>("Cast", test -> test.animatable().castAnimation()
                .map(animation -> test.setAndContinue(CAST_LOOPS.get(animation)))
                .orElse(PlayState.STOP)));
        if (spec.rig() == CustomMobSpec.Rig.QUADRUPED) {
            controllers.add(new AnimationController<CustomMob>("Lunge",
                    test -> test.animatable().isLunging() ? test.setAndContinue(LUNGE) : PlayState.STOP));
        }
    }

    /**
     * GeckoLib's walking and idling for a lurker, which lies curled up while it sleeps: it uncurls, and curls up again,
     * over the time it takes to wake. A client that first sees one asleep sees it curled up from the first frame.
     */
    private static AnimationController<CustomMob> lurkController(CustomMobSpec.Lurk rule) {
        return new AnimationController<>("Walk/Idle", test -> {
            RawAnimation shown = test.controller().getCurrentRawAnimation();
            RawAnimation next = test.animatable().isAsleep() ? CURLED
                    : test.isMoving() ? DefaultAnimations.WALK : DefaultAnimations.IDLE;
            if (!next.equals(shown)) {
                boolean curls = shown != null && (shown.equals(CURLED) || next.equals(CURLED));
                test.controller().setTransitionTicks(curls ? rule.wakeTicks() : 0);
            }
            return test.setAndContinue(next);
        });
    }

    /** The archetype's animation controllers for its attacks, besides walking and idling. */
    protected abstract void addActionControllers(AnimatableManager.ControllerRegistrar controllers);

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return animations;
    }
}
