# 0082. Agents design and build the rooms of our own dungeons, as code

Date: 2026-12-28

Status: Accepted (amends point 1 of [0028](0028-dungeon-rooms-generated-or-imported.md); point 5 amended by
[0091](0091-our-dungeons-rooms-come-from-shared-templates-with-a-look-each.md))

## Context

[0028](0028-dungeon-rooms-generated-or-imported.md) fills dungeons with generated and imported rooms. Neither gives the
rooms that tell a dungeon's story: a boss's hall with a face in the stone of its gate, or a treasury that is a grave.
Those rooms (the seal chamber and the treasury of the catacombs, RLM-750) waited for Matěj to build them by hand.

On 2026-12-28 Matěj decided that agents design and build all rooms of all our custom dungeons, and that he walks through
them and approves them (RLM-781, RLM-750).

## Decision

1. **A designed room is a script.** `art/rooms/<realm>/<room>.py` builds one room with the room kit
   (`tools/realmforge_tools/rooms/kit/`), and `uv run rf rooms build` writes the template beside it. The same script
   writes the same bytes, and both files are committed.
2. **The agent looks before Matěj does.** Every room is judged from inside, at a player's height, on screenshots the dev
   client takes by itself (`REALMFORGE_QA_ROOM_SHOTS`), and corrected over several rounds. The kit's checks (a closed
   shell, light, floors that can be reached, allowed blocks) must pass.
3. **Matěj approves by walking through:** `/qa room show <name>` puts him into the room.
4. **His hand wins.** A room he changes in the game is saved from the world (`/qa room save`, `rf rooms adopt`). From
   then on the saved file counts, the script is marked `RETIRED` and nothing builds over it.
5. **Generated and imported rooms stay** as 0028 describes them, for the rooms between the designed ones.

## Consequences

- No task waits for a room built by hand. Matěj's part is the walk-through.
- A room can be reviewed as code, and a change to a wall or a vault is an edit instead of an evening in creative mode.
- A retired script no longer describes its room. It stays as the record of how the room began.
- The kit's blocks take their states (stairs, walls, fences, panes) from a port of vanilla's rules, since a template is
  placed without updates. A GameTest compares every room's states with the game's.
