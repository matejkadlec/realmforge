# art/rooms/

Two things live here: the rooms we design, and the import rules of the third-party ones.

## Designed rooms

`<dungeon>/<room>.py` builds a room of one of our own dungeons with the room kit, and `uv run rf rooms build` writes
`<room>.nbt` (the template) and `<room>.json` (what the template cannot say: its cameras, the cut of the view from above,
where players are not meant to walk, its spawners' first waves) beside it: never edit those two by hand, but for one
entry of a retired room's `.json`, below ([tools/README](../../tools/README.md#the-room-kit),
[ADR 0082](../../docs/decisions/0082-agents-design-and-build-the-rooms-of-our-dungeons.md)). A script marked `RETIRED` no
longer builds its room: Matěj changed it in the game, and the `.nbt` counts. Where players are not meant to walk in it is
then edited by hand, in `out_of_reach` of its `.json`
([its shape](../../tools/README.md#the-room-kit)). A script that calls `room.content(...)`
puts its room into the game: the build then writes it and its sidecar into `content/rooms/<dungeon>/` too (RLM-825).
Sixteen rooms of Prisoner's Kingdom, nineteen of the catacombs and seventeen of the stone arena are there, in no
dungeon's pool yet.

`templates/` holds the shapes all dungeons share, shown in quartz with a stand-in on every spot. A dungeon's `_look.py`
says what the shapes are made of there, and its rooms add things of their own
([ADR 0091](../../docs/decisions/0091-our-dungeons-rooms-come-from-shared-templates-with-a-look-each.md),
[tools/README](../../tools/README.md#the-room-kit), "Templates and looks").

| Template | Size | Doorways | What |
| --- | --- | --- | --- |
| `corridor_vaulted` | 7 x 7 x 13, `length` 9, 13, 17, ... | 2 | a barrel vault on ribs, with a shallow bay between two of them |
| `crossing_dome` | 15 x 10 x 15 | 4 | a dome over a round kerb with a stone in its middle, niches in the corners |
| `hall_pillars` | 21 x 10 x 21 | `doors` 2, 3 or 4 | nine piers under groin vaults, one of them fallen (`ruin`) |
| `treasure_strongroom` | 15 x 9 x 15 | 1 | a guardroom, a barred screen with an open gate, and the hoard on a step behind it |
| `entrance_gatehouse` | 13 x 9 x 15 | 1 | a run's start: a hall just inside a shut outer gate |
| `entrance_stairhead` | 11 x 13 x 19 | 1, 6 below the arrival | a run's start: a landing at the top of a broad stair down |
| `corridor_cells` | 13 x 7 x 17, `length` 11, 13, 15, ... | 2 | cells behind bars on both sides, two of them open; its `bars` must let light through |
| `corridor_broken` | 9 x 8 x 15 | 2 | the vault came down; the way winds round the heap, under a fallen beam |
| `bend_round` | 11 x 7 x 11 | 2, adjacent | a curve round a thick corner pier, a niche at the turn |
| `junction_t` | 13 x 7 x 11 | 3 | a T with a guard's niche opposite the stem |
| `lobby_gate` | 17 x 9 x 17 | 4 | a hall on four piers, a raised portcullis over each doorway, a guards' table on a step |
| `dead_end_shrine` | 7 x 7 x 9 | 1 | a walled-off end with a shrine in the wall |
| `stair_straight` | 9 x 13 x 19 | 2, floors 6 apart | two flights five wide, a landing between them |
| `stair_turning` | 13 x 13 x 13 | 2, adjacent, floors 6 apart | a stair round a square pier, a balcony over its foot |
| `entrance_old_stair` | 11 x 13 x 21 | 1, 6 below the arrival | a run's start: a stair in three short flights, a niche on either side of each tread, the way in fallen shut |
| `corridor_alcoves` | 9 x 7 x 15 | 2 | three alcoves in each wall, between piers under a barrel vault |
| `bend_ossuary` | 11 x 7 x 11 | 2, adjacent | shelves in two tiers along both outer walls, a light in the corner pier |
| `stair_spiral` | 11 x 14 x 11 | 2, adjacent, floors 6 apart | a stair that winds round a square pier, lights in the pier |
| `crossing_statue` | 17 x 11 x 17 | 4 | a high groin vault over a stepped plinth; `figure=False` leaves the plinth free for a dungeon's statue |
| `lobby_antechamber` | 15 x 9 x 17 | 3 | a T-shaped waiting hall: benches, tables in the corners, a stone lid in the floor |
| `side_embalmers_room` | 13 x 8 x 15 | 2, adjacent | a table in the middle, a work table and shelved niches in the walls, beams overhead |
| `side_family_crypt` | 13 x 8 x 15 | 2 | four deep bays, a place of honour on a step opposite a bare wall |
| `treasure_reliquary` | 13 x 9 x 15 | 1 | five niches for treasure round a half dome, behind a low wall with an open way through |
| `gate_proving` | 15 x 11 x 19 | 1 | a run's start: a gatehouse, and behind the player a great shut gate with a lit grille |
| `corridor_banners` | 9 x 9 x 17 | 2 | a tall straight way, a buttress on both walls every four blocks, bare wall between them |
| `stair_grand` | 13 x 14 x 23 | 2, floors 6 apart | three flights seven wide with two landings, the vault climbing with them |
| `crossing_plinths` | 19 x 11 x 19 | `doors` 3 or 4 | a round hall under a ribbed dome, a plinth between every two doorways |
| `side_armory` | 13 x 8 x 15 | 2, adjacent | tall bays for racks in two walls, two stands in the middle |
| `side_trophy_hall` | 13 x 10 x 21 | 2 | six low plinths in two rows, a place of honour on a step in one long wall |

`templates/_ways.py` is no template: it holds what all but the first four share (wall courses, tunnels, groin vaults, flights, shelves, heaps), and a
template loads it with `load("templates/_ways")`.

| Room | What |
| --- | --- |
| `samples/kit_sample` | a small hall that uses most of the kit; no dungeon has it |
| `undervault/boss_seal_chamber` | the catacombs' seal chamber, where Astone is called (RLM-750) |
| `undervault/treasure_treasury` | the catacombs' treasury, the Gatewrights' grave (RLM-750) |
| `prisoners_kingdom/pk_*` | the first fourteen templates in Prisoner's Kingdom's look, "The Old Gaol" (`_look.py`; Matěj's choice, RLM-814), a longer `pk_corridor_vaulted_long` and a shorter `pk_corridor_cells_short`; what several of them hold is in `_things.py` |
| `catacombs/cat_*` | nineteen templates in the stones of Undervault, the last nine and ten of the older ones (not its gatehouse, stairhead, cells and gate lobby); what several of them hold is in `_things.py`, the founder's statue among it (`founder`, 5 or 8 blocks high, facing any way) |
| `stone_arena/arena_*` | seventeen templates in the look of the stone arena, where whoever wants Undervault's seal proves their strength: the catacombs' stones with Gatewright Bricks for the bands, borders and piers (`_look.py`; Matěj's choice, RLM-1016); the last six and eleven of the older ones, none of them a fight yet; banners, stone weapons, plain figures and the challengers' marks are in `_things.py` |

The halls, strongrooms and Prisoner's Kingdom's corridors, bend, lobby, shrine, gatehouse and turning stair (a chest on
its balcony) hold their spawners, chests and barrels (RLM-819, RLM-826), each dungeon's on spots of its own. The catacombs' ossuary and embalmers' room have chests on
their shelves, in another place each run (RLM-1052), and the arena's gate and round crossing hold none (Matěj). None lies
behind bars that nobody can cross (Matěj, RLM-814): a shut cell holds only scenery.

`pictures/` holds a few screenshots of each room as its pull request showed it, small and for looking only: nothing reads
them, and a room built again does not renew them (`REALMFORGE_QA_ROOM_SHOTS`,
[dev setup 3.3](../../docs/dev-setup.md#33-in-wsl-quick-checks)).

## Import rules

The import rules of the third-party dungeon rooms in `content/rooms/third_party/<source>/`
([ADR 0028](../../docs/decisions/0028-dungeon-rooms-generated-or-imported.md), A4c, RLM-120): one folder per source,
each with the `rules.yaml` that `rf rooms import` reads ([tools/README](../../tools/README.md#rooms)). The rules
record which pieces of a source are rooms (`include`, `exclude`, `max_size`) and how they become ours: renamed and
custom blocks, jigsaws, loot tables, entities, and for the plainest sets the variety and decorations of `dress`.
Each source's `LICENSE` and `NOTICE` (and `COPYING` for LGPL-3.0) sit next to its rooms, not here. Dungeon Now
Loading and Mo' Structures carry none, and `rf validate` refuses license files in their folders
([ADR 0067](../../docs/decisions/0067-the-mod-is-all-rights-reserved-imported-rooms-included.md)).

### Sources

Every jar comes from Modrinth; the version id and the start of the file's sha512 identify it.

| Source folder | Project, version | License | Modrinth version | sha512 starts | Import from (in the jar) |
| --- | --- | --- | --- | --- | --- |
| `stonevaults` | Stonevaults 2.0.0+26.1-neoforge | MIT | `JFIYcTQq` | `1fdb9abd433e8fac` | `data/stonevaults/structure` |
| `dungeonz` | DungeonZ 1.3.0+1.21.1 | MIT | `BOTC37SN` | `3783a778bd38306c` | `data/dungeonz/structure` |
| `desert_dungeon` | Desert Dungeon (DungeonZ addon) 1.0.1 | MIT | `BHSd1fQe` | `08ac50635aac8036` | `data/dungeonz/structure` |
| `dungeon_now_loading` | Dungeon Now Loading 2.2 (Forge 1.20.1) | CC0 1.0 | `ejP7ljqP` | `ea46ccef1705594a` | `data/dungeonnowloading/structures` |
| `mo_structures` | Mo' Structures 1.6.0+1.21.8 (NeoForge) | LGPL-3.0 | `3ad5pb5R` | `bf6567162a7f1a2d` | `data/mostructures/structure` |

Not imported:

- **Moog's End Structures** 2.1.1 (LGPL-3.0), which the research listed too: its pieces are a ship's sections of up
  to 48 blocks per axis and surface buildings without connectors; none is a room.
- **Rejected in Matěj's gallery review** (2026-10-14, RLM-120): YUNG's Better Dungeons 26.1.2-NeoForge-6.1.1
  (LGPL-3.0; its zombie and skeleton dungeons are in nearly every modpack, so ours would look less unique, and the
  skeleton dungeon is stone bricks throughout) and Moog's Voyager Structures 5.1.3 (LGPL-3.0; the crypt under its
  cathedral did not look good). Their rules were removed; import them again only if Matěj changes his mind.
- Single rooms the review rejected stay listed as `reject` in `content/rooms/third_party/review.yaml`, so importing
  their source again skips them.

The same review accepted Stonevaults' dungeons and Dungeon Now Loading's labyrinth only with more block variety:
their rules `dress` them (`tools/realmforge_tools/rooms/dress.py`, [tools/README](../../tools/README.md#rooms)),
giving the plainer surfaces mossy, cracked and gravel variants and adding vines, cobwebs and barrels, most of it to
the corridors (armor stands were tried in the playtest and dropped: placed by rule, they looked out of place). Half
the added barrels lie on their side, lid towards the room (RLM-410).
Stonevaults' dungeon entrances (`dungeon/entrances/*`), which the review accepted as they were, are left out; its
pillager dungeon's entrances are dressed like its other rooms.

Some sources build with marker blocks that their processors replace when the structure generates (Dungeon Now
Loading's red wool is the rock around a room). Our dungeons place the templates without
those processors, so the rules map each marker to what the processor always, or nearly always, makes of it; random
decay (mossy or cracked variants) is left to our themes.

**Containers.** A source's own loot tables are dropped on import, and neither the imported chests and barrels nor
the barrels the dressing adds carry a loot table in their templates. The dungeon gives each one its type's container
loot table for the room's role and makes it a loot container, whose contents every player gets for themselves, when
it builds the room (RLM-290, [architecture 15.5](../../docs/architecture.md#155-instances),
[container loot](../../docs/design/container-loot.md)); `rf validate` refuses a dungeon type that would leave one
empty. A rules file that maps a loot table on purpose (`loot_tables`) keeps it: such a container rolls its own.

Each license was checked at the version imported (2026-10-14); the `NOTICE` says where it is stated (for Dungeon Now
Loading and Mo' Structures, which keep no `NOTICE` since ADR 0067, the table above is the record), and where
sources disagreed (Dungeon Now Loading: CC0 in the jar, MIT on Modrinth, repository gone) the import follows the
jar. None of the imported pieces
copies a vanilla template: each was compared with 26.1.2's templates of the same footprint. The closest copies,
Mo' Structures' abandoned village temples, are not imported.

## Importing a source again

Unpack the jar's folder outside the repository and import it with the rules; a re-import keeps the sidecars' pools,
tags, weight and room rules (`max_per_layout`, `near_start`, `explosion_breaks`, `entry`, `containers`, `openings`),
and skips the rooms the gallery's review rejected:

```bash
unzip -q stonevaults-2.0.0+26.1-neoforge.jar 'data/stonevaults/structure/*' -d /tmp/stonevaults
uv run rf rooms import /tmp/stonevaults/data/stonevaults/structure --to content/rooms/third_party/stonevaults --rules art/rooms/stonevaults/rules.yaml
uv run rf gen
```

The dressing reads each room's slot tags from its sidecar (a `hallway` gets at most one barrel, other rooms a
pattern of two to four by floor area), so **retagging a dressed room needs its source imported again**, in the same
commit: the committed template otherwise keeps the dressing of its old tags, and the next import changes it where
nobody expects it. RLM-178 retagged Stonevaults' `lobby_01` without one, and its re-import in RLM-237 took a barrel out.
The rooms of Stonevaults' dungeons and pillager dungeon and of Dungeon Now Loading's labyrinth are dressed. Both
were imported again when the barrels became patterns (RLM-262): only the added barrels moved. Both were imported
again for RLM-410, since when half the added barrels lie on their side, lid towards the room (Matěj's playtest of
2026-10-24): 17 of the 42 barrels the dressing adds changed their `facing` from `up` to a side, 11 of 24 in nine
Stonevaults rooms and 6 of 18 in four labyrinth rooms, and no barrel moved. In Stonevaults nothing else changed.
The labyrinth's import also brought RLM-364's dressing rules to it (no change within a block of a mechanism,
decorations only where a player reaches), since its last import was older than those rules: 49 blocks in 6 rooms
(`checker` 2, `explosive_barrel` 30, `prison_cell` 5, `skeleton_platform` 3, `stable` 7, `tutorial_spawner_carrier`
2), all of them dressing: 13 vines gone and 7 new, 5 cobwebs gone and 1 new, and 23 blocks of `explosive_barrel`'s
surfaces that swapped between plain, cracked and mossy stone bricks. In neither source did a connector, a marker, a
mechanism, an entity or a block entity change, was a container added, taken or moved, or a sidecar touched. None of
the labyrinth's rooms is in a pool. Stonevaults' rules
also `place` the fall cushion into `lobby_01`, where every drop down its entrance shaft lands (RLM-276), and, after
Matěj's playtest of 2026-10-24 (RLM-363, RLM-364), mend the rooms that locked players in or kept loot out of reach
(buttons inside `zombie_three_way_temple`'s iron doors, no bars in `husk_temple`'s doorways, nor in what its
connectors leave behind, levers over `jail_2`'s cell doors, tinted glass for the door of `jail`'s garden), set a chest
and a barrel on its side at the end of `jail`'s passage, its only containers (Matěj, 2026-10-25), and set the exit
marker of the room that ends the test dungeon, `treasure/parrot` (RLM-363; the egg room ended it until it kept two
chests). Players break spawners in instances (RLM-412, ADR 0056), so the rules also expose the two spawners the rooms
hid: a cobweb takes the place of the slab over `skeleton_trap`'s, and `husk_temple`'s sandstone monument stays whole,
since its sidecar's `openings` take out the chiseled sandstone on the side of its spawner a run opens (Matěj's img1,
2026-10-28); `skeleton_trap`'s spawner, which turned to pigs after its first spawn, spawns skeletons alone. The egg
room (`treasure/egg`, RLM-361) grows a layer for lava over its glass ceiling, in a rim of stone bricks, gets a cave
spider spawner in its quartz egg, closed in until a run opens one side (its `openings`), and keeps two of its six
chests.

A newer version of a source updates its `NOTICE` (version, file, what changed) and this table. A newer version of
Dungeon Now Loading or Mo' Structures updates only the table: neither gets a `NOTICE` back, which `rf validate`
refuses ([ADR 0067](../../docs/decisions/0067-the-mod-is-all-rights-reserved-imported-rooms-included.md)).
