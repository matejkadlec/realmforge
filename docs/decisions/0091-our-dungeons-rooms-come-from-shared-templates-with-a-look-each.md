# 0091. Our dungeons' rooms come from shared templates, each dungeon with a look of its own

Date: 2026-12-31

Status: Accepted (amends point 5 of [0082](0082-agents-design-and-build-the-rooms-of-our-dungeons.md))

## Context

[0082](0082-agents-design-and-build-the-rooms-of-our-dungeons.md) made a designed room one script that builds one room,
and kept the generated and imported rooms for the space between the designed ones. After walking through the first two
(RLM-750) Matěj asked for more (RLM-788, 2026-12-28): "drop the precreated pieces and create completely our dungeon", and
for templates that all dungeons share. They are first built "in a neutral block such as quartz"; each dungeon then makes a
template its own, with its blocks, its chests and spawners and the things in it. His example is a library of about 100
rooms, of which three dungeons use about 30 each and share ten with each other.

RLM-788 compared two ways to turn one template into rooms of several dungeons: when we build (a script takes the
dungeon's look) and when the game places it (RLM-731's swap of blocks one for one). A swap moves nothing, so two
dungeons with one template would differ in their blocks alone.

Source of the change to 0082: RLM-788, which Matěj wrote
([0060](0060-what-counts-as-the-owners-confirmation-of-an-adr-conflicting-change.md)).

## Decision

1. **A template is a script in `art/rooms/templates/`** with a function `template(look, name, ...)`. It names roles (the
   wall's bottom course, a rib, the threshold), never a block. Its own `build()` shows it in quartz with its spots
   marked, so a shape is judged before it gets a look.
2. **A dungeon has one look** (`kit/look.py`), the block of every role, in `art/rooms/<dungeon>/_look.py`.
3. **A dungeon's room stays a script and two files of its own** (0082, points 1 to 4). The script builds the template in
   the dungeon's look and adds the dungeon's own things on the template's spots. The finished rooms are written when we
   build, never put together in the game.
4. **A template keeps more spots than one dungeon uses** (`Room.spot`: chest, barrel, spawner, prop), so two dungeons
   that share a template differ in where things stand too.
5. **Doorways may be larger than 3 x 3:** 3, 5, 7 or 9 wide and 3 to 6 high, one size a look. A doorway's jigsaw carries
   its size in its name (`realmforge:door_5x4`), so only doorways of one size join; `realmforge:door` stays the 3 x 3 one.
   Our own dungeons take 5 x 4: Matěj compared the two in the same corridor on 2026-12-31 (RLM-814, question 3).
6. **Generated and imported rooms stay only for the test dungeon.** This replaces point 5 of 0082: our own dungeons get no
   more of them. Those in use today go when their dungeon has its own rooms (RLM-836, RLM-840).

## Consequences

- One change to a template changes every room built from it, in every dungeon. `rf rooms build --check` and pytest fail
  until all of them are built again, and Matěj walks through a room whose shape changed.
- A template is not taken back from the game (`rf rooms adopt` refuses it): what Matěj changes in its preview goes into
  its script. A dungeon's own room still is, and from then on no longer follows its template.
- Each room is a file of its own in the jar, also where two dungeons share the shape.
- A look must light a room with its own lantern. Soul lanterns are the weakest, so the templates are lit for them.
