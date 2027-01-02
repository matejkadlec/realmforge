# art/

Sources for assets: the project palette, the scripts that draw our pictures, older generator output with its prompts, Blockbench projects (`.bbmodel`) and raw
images before they are processed into game textures. Nothing here is loaded by the game directly; the pipeline in
`tools/` turns approved sources into files under `mod/src/generated/`.

| Path | What |
| --- | --- |
| `branding/` | the logos and the icon at full size, not game textures: no palette, no grid ([Branding](#branding), below) |
| `draw/` | **the scripts that draw our pictures** with draw-with-python, one per picture or family (`arms_icons.py`, `frost_icons.py` and `spell_icons.py`: the spell icons of the Arms Warrior, of the Frost Mage and of the other spells, each with the icons of the effects those spells give, RLM-701, RLM-702; `effect_icons.py`: the other status effects' icons, RLM-754, RLM-702; `undervault_stones.py`: the tiles of Undervault's four stones and of Vaultstone Bricks, RLM-901). `uv run rf art draw <script>` writes their PNGs into `textures/` (Texture pipeline, below) |
| `models/draw/` | the scripts that write mobs' models and textures, run with `uv run python` (the Rubble Slime's so far) |
| `models/entity/` | the custom mobs' own models and textures (`content/mobs/` with `model.art`): `<id>.geo.json` and `<id>.png`, or `<id>_<variant>.png` for each variant (mob models, below) |
| `models/spell/` | the spell models of shape `cubes` (`content/spell_models/`): `<id>.geo.json`, Bedrock geometry from Blockbench or a script, which `rf gen` turns into the game's GeckoLib model (spell models, below) |
| `palette/realmforge.gpl` | the project palette (GIMP palette; Aseprite and LibreSprite read it too). Every texture stays in its colours (Texture pipeline, step 2), except the mobs' (`models/entity/`) |
| `quest-book/` | mock-ups of a quest book of our own (RLM-991): seven pictures of its screens, the scripts that draw them and a note on the build. Nothing in it is in the game ([README](quest-book/README.md)). `quest-book/journal/` holds the next round, the Journal: one window for story, quests, merchants and guide (RLM-1026, RLM-1032, [README](quest-book/journal/README.md)), which Matěj approved for v0.2.0 |
| `realm-portal/` | the realm portal's batch (RLM-300, RLM-301): the candidates of the Gatewright Bricks' tile, with their prompts and the pick in `candidates/gallery.yaml`. Every look of the frame is made from that one tile (below); the portal's animated textures and the sealstone's socket are drawn by the pipeline |
| `robes/` | the caster robes' batch (RLM-505): the candidates of the four sets' item icons and of each set's cloth and trim tile, with their prompts and picks in `candidates/gallery.yaml`. Only the Arcane Silk icons are picks: the other three sets' icons are scripted from them (`textures/variants.yaml`), and their own candidates are kept as the alternative |
| `rooms/` | the rooms we design as code, a script with its template and cameras each ([tools/README](../tools/README.md#the-room-kit)), and the import rules of the third-party dungeon rooms in `content/rooms/third_party/`, one folder per source, and where each source comes from ([README](rooms/README.md)) |
| `sounds/` | **our sound files:** each pick converted to mono OGG Vorbis, `<subject>/<name>.ogg`, which `rf gen` copies into the jar and a sound event of `content/sounds/` plays (`file: <subject>/<name>`), and `sources.yaml`, where every file comes from: the candidate and its prompt, or a third-party sound's author, URL and licence (our credits). The candidates themselves are in the sound store, outside the repository (Sound pipeline, below) |
| `spell-icons/` | what is left of A1's first batch (RLM-588, RLM-591, RLM-609, RLM-642): the retired Bleeding effect icon and the spellbook's two tiles, with their prompts and picks in `candidates/gallery.yaml`. The spells' and the other effects' candidates went when their icons were drawn (RLM-701, RLM-702). `compared/` shows each family of icons, the generated ones above and the drawn ones below |
| `spike5/` | spike 5: the same 10 textures from Retro Diffusion and PixelLab, and their review gallery ([README](spike5/README.md)) |
| `spike-guide-ui/` | guide UI spike: window frames (two RD Fast rounds and an RD Pro version) and category icons from Retro Diffusion, nine-slice previews ([README](spike-guide-ui/README.md)) |
| `textures/` | **approved art:** the drawn picture, or the cleaned texture of an older pick, `<kind>/<id>.png`, which `rf gen` writes in place of the generated placeholder, and `variants.yaml`, the item textures scripted from another one (step 5 below) |

## Branding

Matěj's picks of 2026-12-28 (RLM-691), in place of the first logo (RLM-414). The logos and
the icon are RGBA PNGs with a transparent background.

| File in `branding/` | What | Used by |
| --- | --- | --- |
| `realmforge-logo.png` | the square logo, 2048 x 2048: REALM over FORGE before a round stone gate with nine coloured stones, one per realm of v1, on an anvil | `mod/src/main/resources/realmforge-logo.png`, its 256 x 256 copy |
| `realmforge-qa-logo.png` | the same with a white "QA" at the bottom right, so the two mods are easy to tell apart | `qa-mod/src/main/resources/realmforge-qa-logo.png`, its 256 x 256 copy |
| `realmforge-icon-<size>.png` | the logo without its words, at 1024, 256, 128, 64, 48, 32 and 16 pixels | the game's window (RLM-693) |
| `realmforge-title-background.png` | the title screen's background, 960 x 540: the gate in a block landscape at dusk. Enlarge it without smoothing, to 1920 x 1080 or 3840 x 2160 | the title screen (RLM-693) |
| `realmforge-title-logo.png` | the title screen's words, 1363 x 282, transparent: "JIM MORIORIARTY PRESENTS" over REALMFORGE in one line, the logo's letters and colours drawn smooth | the title screen (RLM-693) |
| `realmforge-title-mockup.png` | the approved mock-up at 1920 x 1080, GUI scale 2: both of them with the buttons where vanilla has them. The buttons are stand-ins, not their final look | nothing in the game |

- **The copies in the jars** are scaled with Lanczos, with the colours weighted by their alpha; each mod's `logoFile`
  names its copy, which both Mods screens draw. When a logo changes, scale its copy again.
- **Never scale the icon to 48, 32 or 16 pixels:** those three are drawn pixel by pixel, so use the files as they are.
- **Who made them, and under what terms:** Claude drew them in Python code for Matěj, who picked them. No image
  generator, no vanilla textures and no other artist's work went into them. They are All Rights Reserved like the rest
  of the mod ([ADR 0067](../docs/decisions/0067-the-mod-is-all-rights-reserved-imported-rooms-included.md)).

## Texture pipeline

How a texture gets into the game ([ADR 0007](../docs/decisions/0007-asset-pipeline.md),
[ADR 0081](../docs/decisions/0081-pictures-are-drawn-in-code-with-draw-with-python.md)):

1. **Write a script** `art/draw/<name>.py` with our library
   [draw-with-python](https://github.com/matejkadlec/draw-with-python) (rule 14 of [AGENTS.md](../AGENTS.md#rules)):
   one per picture, or per family that shares its materials. Its function `draw()` returns the pictures by their place
   in `art/textures/`: `{"spell/slam": picture}`. The script is committed next to the pictures it draws. General drawing
   tools (reliefs, grounds, curves) come from the library, never from a copy here.
   Spell and status effect icons share `realmforge_tools.art.icon_kit`: their grid, light and ground. A subject drawn
   on the spells' 22 x 22 grid draws on the effects' 18 x 18 too, so a spell's effect needs no second drawing.
2. **Take the colours from the project palette:** `ramp("icon steel")` (`realmforge_tools.art.draw`) is one of its ramps
   from dark to light. When a picture needs a material the palette does not have, add a ramp to
   `palette/realmforge.gpl`, named `<material> <n>`. So there is one list of our colours, and validation needs no
   exception for a picture with a ramp of its own (RLM-701). The drawn icons' materials are the `icon ...` ramps, their
   painted grounds the `ground ...` ramps. A new colour changes no picture that is already in the game.
3. **Draw and look:** `uv run rf art draw <name>` writes the PNGs that changed (`--check` writes nothing and says which
   are out of date; a test runs the same check). It refuses a picture the game could not take. `uv run rf art gallery
   <name>` builds a page (`.cache/art/<name>-gallery.html`) with every picture beside today's, the one on `origin/master`
   (`--against` for another revision): large, and at the game's size, an icon in its slot. Look at both sizes yourself
   before you show it. Matěj takes today's picture or the new one there and copies his picks into the session.
4. **`uv run rf gen`** puts the pictures into the game in place of the generated placeholders. It reads only the PNGs,
   so neither the build nor a player needs the drawing library.
5. **What `art/textures/` holds** (RLM-642, `tools/realmforge_tools/art/approved.py`):

   | Kind | File | Becomes |
   | --- | --- | --- |
   | `item` | `art/textures/item/<item id>.png`, 16 x 16; for an item with a `needle`, `<item id>_00.png` to `_31.png` (RLM-319, `art/draw/wayfarers_compass.py`) | the item's texture, or the needle's 32 directions, clockwise from up; also a door's or sign's flat icon, by its block id (RLM-906) |
   | `spell` | `art/textures/spell/<spell id>.png`, 22 x 22, a picture that fills its slot; or 16 x 16, a sprite on the slot's ground, until it is drawn anew | the spell's icon in the spell bar, the spellbook, its tooltip and the cast bar (the GUI sprite `realmforge:spell/<id>`); a spell without one shows its initials |
   | `effect` | `art/textures/effect/<effect id>.png`, 18 x 18, or 16 x 16 centred on it | the status effect's icon |
   | `gui` | `art/textures/gui/<part>.png` | a window's whole picture, as it was drawn: `spellbook_book` (452 x 262), the spellbook's open book, the tabs' icons `tab_spell_tree` and `tab_spell_bar` (22 x 16), and the character sheet's round "?", `help` and under the mouse `help_hover` (11 x 11, `art/draw/sheet_icons.py`, RLM-626). `GUI_SPRITES` in `approved.py` names each one's size and sprite. Matěj approved the spellbook's on 2026-12-28 as drawn, so `gui` pictures keep colours outside the palette and skip `rf art clean` ([ADR 0084](../docs/decisions/0084-our-windows-write-in-philosopher-and-keep-their-pictures-own-colours.md)); the scripts that drew the spellbook's are attached to RLM-700 |
   | `armor` | `art/textures/armor/<look>.png`, 16 x 16, tileable | the cloth of an armor look (an item's `gear.look`): the pipeline composes the look's two worn textures from it (`generate/worn_armor.py`, below); a look without one keeps its woven placeholder |
   | `armor_trim` | `art/textures/armor_trim/<look>.png`, 16 x 16, tileable | the look's trim, for the bands of its worn textures; it needs the cloth, and a look without one has its bands in darker cloth |
   | `block` | `art/textures/block/<block id>.png`, 16 x 16, tileable | the tile of a block whose kind takes one: a `simple` block's texture on every side, a log's side (`<block id>.png`) and ends (`<block id>_top.png`, RLM-905), a door's halves (`<block id>_top.png`, `<block id>_bottom.png`) and a trapdoor, which may have holes (RLM-906), a shelf, 32 x 32 on the layout of vanilla's shelf model (RLM-907), the Vaultgrass Block's three faces (`<block id>_top.png`, `_side.png`, `_bottom.png`), a plant, see-through around its blades, and a tall plant's halves (`<block id>_top.png`, `_bottom.png`; RLM-908), leaves, which may have holes, and a sapling, see-through (RLM-909), and for the Gatewright Bricks the tile every look of the realm portal's frame is made from (below); a block without one keeps its speckled placeholder. A tile fills whole walls, so judge it as one: `dwp.tile(tile, 128, 96)`, enlarged, is a wall of 8 x 6 (RLM-901) |
   | `sign`, `hanging_sign` | `art/textures/sign/<set>.png`, `art/textures/hanging_sign/<set>.png`, 64 x 32 | a wood's sign and hanging sign, by the `set` of its blocks (`vaultwood`), on the layout of vanilla's sign models; transparent where no face is (RLM-907) |
   | `hanging_sign_gui` | `art/textures/hanging_sign_gui/<set>.png`, 16 x 16 | the hanging sign one writes on in its window (RLM-907) |
   | `material` | `art/textures/material/<look id>.png`, 16 x 16, tileable | a spell look's material (`content/spell_looks/`): the one tile every model of the look is drawn with, each face a patch of it (RLM-440, ADR 0073); a look without one keeps its placeholder, soft patches in the look's colours. None has art yet (RLM-679) |
   | `cover` | `art/textures/cover/<look>.png`, 64 x 64, tileable | what a status effect's look covers its holder's body in (RLM-754): `stone`, Petrified's; as large as a body's skin, so its pixels are the body's own size |

   `uv run rf validate` refuses a file there that names no content, has another size, half-transparent pixels or
   colours outside the palette.

   **A spell icon of 22 x 22** is drawn pixel for pixel in the 24 x 24 slots of the spell bar and the spell tree, up to
   the school's frame, and cut at a passive's corners. The spell list, a tooltip and the cast bar have 16 pixels for an
   icon and scale it down. The slot's key lies on its top left corner and the rank in the tree on the bottom right, so
   keep what matters out of both.

   **Candidates made before 2026-12-28** came from an image generator (`<batch>/<subject>/<candidate>.png`, prompts and
   picks in `<batch>/gallery.yaml`). They stay until their picture is replaced, then the subject and its candidates go.
   `uv run rf art gallery <batch>` still shows them before and after cleanup, and `uv run rf art clean <candidate>.png
   <texture>.png` snaps one to the 16 x 16 grid and the palette (`--ramp <name>`, or a subject's `ramps`: to those ramps
   alone, as the frost material in `rime`, Matěj's frost range, RLM-440).

   **Variants are scripted from one base** ([ADR 0007](../docs/decisions/0007-asset-pipeline.md): rarities, gem
   colours, armor tiers), not drawn one by one: `art/textures/variants.yaml` names an item whose texture is
   another item's, recoloured (RLM-505, `tools/realmforge_tools/art/variants.py`). Each `recolor` group takes the
   base's pixels in its `from` ramps of the palette (a role of the picture: its cloth, its trim, its gem) and gives
   them its `to` colours, a ramp's name or palette colour names from dark to light, by lightness. Nothing is stored:
   `rf gen` computes the variant from the base's file, so it follows the base and the palette. A variant has no file
   of its own, and validation refuses one whose item, base, ramp or colour does not exist. The caster robes'
   Apprentice's, Spellweave and Netherite icons are the Arcane Silk icons recoloured.

   **The realm portal's frame is one tile in several looks** (RLM-301): the frame's blocks show a look, washed out
   while dark and the open realm's while lit, and Matěj wants the bricks themselves to stay the same. So only the
   Gatewright Bricks have art, and `tools/realmforge_tools/art/frame_looks.py` makes each look from it: the bricks are
   the tile with its colours mapped onto the look's ramp of the palette by lightness (the tile's darkest colour takes
   the ramp's first, its lightest the last), and the sealstone's top is those bricks with the signet's socket drawn
   in, empty or holding a stone in the realm's colour. A look's colours are palette names in that file (`washed`:
   the `faded` ramp; `stone`, Undervault's: the dark half of `stone`), which validation checks. A new look is an
   entry there and a name in `FRAME_LOOKS` (`schema/realm.py`), with its block state value in the mod. To check the
   looks, light a frame: `REALMFORGE_QA_PORTAL_SHOTS` ([dev setup](../docs/dev-setup.md#33-in-wsl-quick-checks)).

   **The realm portal's animations are computed in the pipeline** (RLM-300): a portal block's texture is a strip of
   frames that has to join its neighbours on every side and loop in time, and the client tints it with the realm's
   colour, so `generate/portal_textures.py` computes the frames in the palette's light greys, see-through: the shared
   `swirl` and Undervault's `stream`. They have no file here.

   **Worn armor is composed, not painted** (RLM-505): vanilla's armor model reads two 64 x 32 textures in its own
   layout (`humanoid` for the helmet, the chestplate and the boots, `humanoid_leggings` for the leggings). `generate/worn_armor.py` fills each face of the model from the look's cloth tile and draws the
   bands from its trim tile, as a robe: a cap with a band and a brim, robes with a collar, a belt, a seam and cuffs,
   pants with a hem, sandals with a strap and a sole. Its shadows are the cloth's own colour one or two steps down
   its palette ramp (the colours named `<ramp> <n>` in the palette), so the result stays in palette colours. To
   check a look, wear it: `REALMFORGE_QA_GEAR_SHOTS` ([dev setup](../docs/dev-setup.md#33-in-wsl-quick-checks))
   saves every look from the front and the back.

**A batch whose review Matěj deferred** ([ADR 0074](../docs/decisions/0074-an-agent-picks-the-art-of-a-batch-whose-review-matej-deferred.md):
the marathon runs of 2026-11-10, and a later batch only when he defers it himself): an agent makes the picks
itself. They are provisional: the pull request, or an older batch's `gallery.yaml`, says so and names the batch's "Playtest
(deferred)" ticket, which asks him to review the gallery. "Approved art" names the folder `art/textures/`, not his
review. The spell icon batch's ticket is RLM-648, the robes batch's RLM-652.

**Spell models** (RLM-640, [ADR 0075](../docs/decisions/0075-spell-models-are-drawn-cube-by-cube-and-fire-waits-for-dynamic-lights.md),
`tools/realmforge_tools/art/spell_models.py`): a projectile's model of cubes is `models/spell/<id>.geo.json` for the
entry `content/spell_models/<id>.yaml` with `shape: cubes`.

- **Make it** in Blockbench (a "GeckoLib Animated Model" or a Bedrock model; export the geometry as `.geo.json`), or
  write its cubes from a script: a jagged lump is geometry, not painting. The three models were written by a script
  (RLM-440 to RLM-442): the `ice_chunk`, an eight-sided body of pairs of boxes a quarter turn apart that tapers to
  a point, with splinters along it; the `fire_ball`, a core of boxes turned against each other with lumps spread
  evenly over it; the `crystal`, a six-sided shaft (three boxes of 1 : √3, a sixth of a turn apart) with a stepped
  point.
- **Sides in half pixels,** so a face takes whole and half texels of the material, never a sliver.
- **At most 64 cubes,** each side of each above 0. Rotate cubes freely; do not rotate groups (bones): the game draws
  the cubes, not the bones, and validation refuses a rotated bone.
- **No inflate:** a cube is drawn at its own size, so Blockbench's `inflate` on a cube or a group would be lost and
  the cube thinner in the game than in the editor. Validation refuses one; give the cube that size instead.
- **The front is -z,** Blockbench's north: a `forward` model flies with that end first.
- **No texture and no UVs:** `rf gen` drops the source's UVs and maps every face onto the look's 16 x 16 material
  pixel for pixel, each cube from another corner of the tile, so one model serves every look.
- **It forms from its heart:** while a cast forms it, its cubes appear in the order of their distance from the
  middle of the model's bounds, so build it round its middle. Its size in the game comes from the YAML's `scale`,
  not from its pixels.
- `uv run rf gen` writes `assets/realmforge/geckolib/models/spell/<id>.geo.json`; `uv run rf validate` refuses a
  `cubes` model without its source and a source no `cubes` model names. Look at it with the spell screenshots
  ([dev setup](../docs/dev-setup.md), `REALMFORGE_QA_SPELL_SHOTS`).

**Mob models** (RLM-743, [ADR 0083](../docs/decisions/0083-a-mobs-texture-keeps-its-own-colours.md),
`tools/realmforge_tools/art/mob_models.py`): a custom mob's own look is `models/entity/<id>.geo.json` with its texture
`<id>.png`, or `<id>_<variant>.png` for each variant, for the entry `content/mobs/<id>.yaml` with
`model: {art: {hand_height: ...}}`. The first three are Matěj's picks of 2026-12-28: the Hewn Sentinel, the Hewn
Chanter and Astone.

- **Made by a script,** not in Blockbench
  ([ADR 0093](../docs/decisions/0093-mob-models-and-animations-are-written-by-scripts-without-blockbench.md)):
  draw-with-python writes the model and paints its texture (`uv run python -m dwp guide mobs`). The Rubble Slime's
  script is `models/draw/rubble_slime.py` (RLM-350): change it there and run `uv run python
  art/models/draw/rubble_slime.py [sheet.png]`, which writes both files and, when named, a review sheet.
- **As they are:** `rf gen` copies the geometry and the pixels. The textures keep their own colours, so never run
  `rf art clean` on them.
- **The bones of its rig** (`model.rig` in the YAML), which the generated animations turn, each with the pivot it turns
  about. Both rigs have a `body`, and its children:
  - `biped`, the default: `head`, `left_arm`, `right_arm`, `left_leg` and `right_leg`;
  - `quadruped` (RLM-933): `head`, `front_left_leg`, `front_right_leg`, `back_left_leg` and `back_right_leg`, each leg
    turning about the middle of its top, and the `body` about its middle, which a `boulder` rolls about.
- **More bones** (a tail, a jaw, shell plates) are fine: no animation turns them. Cubes may be rotated. A slime
  (archetype `slime`) has a `body` and, as its children, as many pieces as it likes, each a bone with any name, which
  part as it jumps; its model is the slime of size 2, 16 pixels across, and has no `hand_height`.
- **Box UVs** inside the texture, whose size the geometry's `texture_width` and `texture_height` name. Every pixel is
  opaque or clear. A variant's texture uses the same layout.
- **`hand_height`** in the YAML is how high the middle of the hands is while the arms hang down, in model pixels above
  the feet: a projectile that a spell forms grows there once the arms are raised. No cube of the model says which part
  is the hand (the first of an arm is often its shoulder), so the YAML does. A quadruped has no hands and names none:
  its projectiles form at the middle of the front face of its head's foremost cube, its muzzle's.
- **A quadruped's `build`** (`hound` or `boulder`) says how it moves: a hound trots and leaps stretched out, a boulder
  takes short heavy steps and rolls. Its poses are worked out from the model's cubes without their own rotations
  (`tools/realmforge_tools/generate/quadrupeds.py`): the curl lays the legs and the head inside the body, so the body
  has to be big enough to hide them.
- The model stands on y = 0, faces -z (Blockbench's north) and is about as tall as the mob's `size.height`. The hitbox
  does not come from it.
- `uv run rf validate` refuses a missing or wrong file, and one that no mob names. Look at a mob in the game with
  `REALMFORGE_QA_MOB_SHOTS` ([dev setup](../docs/dev-setup.md#33-in-wsl-quick-checks)).

Our font's symbols (the mob level's skull, RLM-340) are pixel rows in
`tools/realmforge_tools/generate/fonts.py`, on the default Minecraft font's 8x8 grid in palette colours, and `rf gen`
writes the font and its texture. Small GUI icons in the vanilla GUI style (the spellbook's
gear, RLM-497) are pixel rows too, in `tools/realmforge_tools/generate/gui_icons.py`, which `rf gen` writes as sprites
under `textures/gui/sprites/icon/`. So are the four spell school icons (`generate/school_icons.py`, RLM-642): they
stand before a number in a tooltip as a glyph 8 pixels tall, with the last column and row empty.

Until a piece of content has approved art, its texture is a generated placeholder
(`tools/realmforge_tools/generate/textures.py`). Never use vanilla textures or recolors of them, not even as
something to trace.

## Sound pipeline

Our own sounds ([ADR 0079](../docs/decisions/0079-our-sounds-come-from-elevenlabs-through-its-api-and-ship-as-committed-mono-ogg.md),
RLM-126; tools in `tools/realmforge_tools/sound/`). Until a sound event has a file of ours, it plays vanilla sounds
by reference (`content/sounds/`, [ADR 0007](../docs/decisions/0007-asset-pipeline.md)); never copy a vanilla sound.

1. **Generate candidates** into the **sound store**, `~/realmforge-sounds/` (or `REALMFORGE_SOUND_STORE`), which
   lives outside the repository and every worktree and is never committed. One event:

   ```bash
   uv run rf sound gen frostbolt impact --ticket RLM-445 --sound-event realmforge:spell.frostbolt.impact \
     --prompt "magic ice shattering on impact, crisp crystalline shards" --duration 1.2 --influence 0.5 --variants 4
   ```

   or a plan of several, which only makes what its prompts still lack, so it can be run again after a stop
   (`--dry-run` says what it would make and roughly cost):

   ```yaml
   # <store>/plans/frost.yaml
   ticket: RLM-590            # each entry may name its own
   entries:
     - subject: frostbolt     # the content id: a spell, mob, block, or a theme such as ui
       event: impact          # the event's name
       sound_event: realmforge:spell.frostbolt.impact
       note: Frostbolt hits its target and shatters
       prompt: magic ice shattering on impact, crisp crystalline shards, fantasy spell sound effect
       duration: 1.2          # seconds, 0.5-30 (left out: the model guesses)
       influence: 0.5         # prompt influence 0-1
       variants: 4
     - {subject: undervault, event: ambient, prompt: ..., duration: 20, loop: true, variants: 3}
     - {subject: astone, event: music, kind: music, prompt: ..., duration: 120, variants: 2}
   ```

   `uv run rf sound gen --plan <file>`. ElevenLabs needs `ELEVENLABS_API_KEY`
   ([dev setup](../docs/dev-setup.md#5-claude-code)). Every request reads the subscription before and after, records
   the real cost (the `character-cost` header; for music, the usage stats' growth across the request) in its sidecar and the store's ledger, prints the credits left and the reset
   date, and is refused before it is sent when it would leave fewer than `--reserve` (default 1,000).
   `uv run rf sound credits` shows the credits at any time. Nothing is generated unless the subscription is an active
   paid plan (free-plan output has no commercial licence; the Starter plan falls back to free at its last reset), and
   each sidecar records the tier and status (the store's first candidates, made on 2026-11-23 before the status was
   recorded, had it filled in once: ADR 0079, Consequences). Never buy
   credit, upgrade or turn on usage-based billing.
   Each candidate is `candidates/<subject>/<event>/<nn>.wav` with its sidecar `<nn>.yaml`: the prompt and
   parameters, the date, the source, the ticket and sound event it is for, what it cost, and its measurements.
2. **Review:** `uv run rf sound gallery` writes `<store>/gallery/index.html` (from Windows:
   `\\wsl.localhost\Ubuntu\home\<user>\realmforge-sounds\gallery\index.html`): every candidate with a player, grouped
   by ticket and event, best score first. The score (`rank.py`) is what can be checked without listening: no clipping
   in any channel, at least 60 % of the length asked for and not cut off at the end, little silence before the
   sound, a level above the noise, and a loop's seam. A candidate's buttons copy the command that picks it, swaps it
   in for the event's current pick, or rejects it. `uv run rf sound list [FILTER]` prints the same ranking, and
   `uv run rf sound measure` measures the store again after the checks change.
3. **Pick:** `uv run rf sound pick <subject>/<event>/<nn>` converts the candidate into
   `art/sounds/<subject>/<event>_<n>.ogg` (`--name` for another name, `--replace` to swap a pick): the silence before
   and after cut (never a loop's) with short fades, the loudness brought to -18 LUFS (a loop to -26, `--loudness` to
   change it), never past a sample peak of -1 dBFS, then mono Vorbis (libvorbis q5) through the pinned ffmpeg with
   the bitexact flags, so the same candidate gives the same bytes on every run. It refuses a candidate whose
   sidecar does not record an active paid plan. It records the source in
   `sources.yaml`, with who picked it (`--by`).
4. **Wire it:** name the file in the event, `{file: <subject>/<name>}` in `content/sounds/<subject>.yaml` (with
   `weight`, `volume`, `pitch`, `stream` for long sounds, `attenuation_distance` when it should carry farther than 16
   blocks), and run `uv run rf gen`, which copies it to `assets/realmforge/sounds/<subject>/<name>.ogg`.
   `uv run rf validate` refuses a file that is not mono Vorbis, has no source or that no event plays, and an event
   that names a file that does not exist.

Music (Eleven Music, `kind: music` in a plan or `rf sound gen --music`) comes as MP3 candidates in the same store;
its conversion and wiring come with the ticket that plays it (RLM-622). A batch whose playtest Matěj deferred picks
its sounds itself by the best score, as [ADR 0074](../docs/decisions/0074-an-agent-picks-the-art-of-a-batch-whose-review-matej-deferred.md)
says for art: the source's `picked_by` says it is provisional and names the batch's deferred ticket, which owes his
listening in the gallery. Candidates made for later tickets (the sound bank) wait in the store, and a comment on
each target ticket lists them, so no later session generates them again.

**The licence rule** ([ADR 0079](../docs/decisions/0079-our-sounds-come-from-elevenlabs-through-its-api-and-ship-as-committed-mono-ogg.md),
after [ADR 0067](../docs/decisions/0067-the-mod-is-all-rights-reserved-imported-rooms-included.md): the mod and its
assets are All Rights Reserved). We ship:

| Source | `license` in `sources.yaml` | Needs |
| --- | --- | --- |
| ElevenLabs output from the paid plan (Starter and up: commercial licence) | `elevenlabs-paid` | the candidate, prompt and model (`rf sound pick` writes them) |
| Stable Audio output (Stability AI Community License, free under 1M USD revenue) | `stability-community` | the candidate, prompt and model |
| CC0 sounds (Kenney, OpenGameArt CC0 packs, Freesound CC0) | `cc0` | the URL |
| CC BY 4.0 sounds (Freesound and others) | `cc-by-4.0` | the author and the URL: they are the credit we owe |

Never: ElevenLabs free-plan output (no commercial licence), CC BY-NC, CC BY-SA, GPL, Pixabay or Sonniss GDC sounds,
and never a copy of a vanilla sound. A third-party file is converted to mono OGG by hand (or picked from a store
candidate) and gets its `sources.yaml` entry written by hand.
