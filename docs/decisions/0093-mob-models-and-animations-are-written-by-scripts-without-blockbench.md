# 0093. Mob models and animations are written by scripts, without Blockbench

Date: 2027-01-01

Status: Accepted (amends [0007](0007-asset-pipeline.md): "Models and animations" for mobs)

## Context

[0007](0007-asset-pipeline.md) planned the models and animations with a Blockbench MCP server, and Matěj's approval of
2026-10-12 (RLM-48) named one: `jasonjgardner/blockbench-mcp-plugin`. It was never set up. The first three mobs' models
were written by scripts instead (RLM-743, [0083](0083-a-mobs-texture-keeps-its-own-colours.md)), and agents look at them
in the game's own screenshots (`REALMFORGE_QA_MOB_SHOTS`), which work in cloud sessions too.

A trial of the headless server (version 1.11.1, commit `1425da7`, 2026-12-31) showed that it creates, checks and exports
GeckoLib models, but works only on `.bbmodel` files: it cannot open our `.geo.json` sources. Its renderer needs a GPU,
which a cloud session lacks.

Matěj answered on 2026-12-31 (RLM-945, question 1, option A): the server is not set up.

## Decision

1. **Scripts write the mobs' models and animations.** The sources stay `art/models/entity/<id>.geo.json` and its
   textures; GeckoLib still plays them in the game.
2. **They are reviewed from the game's screenshots** by agents, and by Matěj, whose eye still decides the look (0007).
3. **No Blockbench MCP server** in `.mcp.json` or on any machine. The approval of 2026-10-12 is not used.

Rejected: the server as a checker in agents' sessions (every model would have a second source that can drift from the
first, and its checks repeat what `rf validate` does), and the desktop app on Matěj's PC with a tool that takes his
edits back into the repository.

## Consequences

- One tool less to install, pin and keep working.
- Matěj describes a change to a mob's look instead of moving cubes himself.
- Spell models are not touched: a `.geo.json` in `art/models/spell/` may still come from the Blockbench app or a script
  ([0073](0073-spell-visuals-are-reusable-parts-in-data.md),
  [0075](0075-spell-models-are-drawn-cube-by-cube-and-fire-waits-for-dynamic-lights.md)).
