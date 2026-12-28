# 0083. A mob's model and textures come into the game as they were drawn, in colours of their own

Date: 2026-12-28

Status: Accepted (amends [0081](0081-pictures-are-drawn-in-code-with-draw-with-python.md) and
[0007](0007-asset-pipeline.md): one project palette)

## Context

[0007](0007-asset-pipeline.md) and [0081](0081-pictures-are-drawn-in-code-with-draw-with-python.md) snap every texture
to one project palette, `art/palette/realmforge.gpl`. Matěj picked the looks of the Hewn Sentinel, the Hewn Chanter
and Astone on 2026-12-28 from pictures of their 3D models (RLM-743). Their textures use colour ramps of their own, 29
to 42 colours each, none of them in the palette. The ticket's comments say so, and he asked for the build with "Take
the attached files as they are and draw nothing anew."

## Decision

1. **A custom mob's own model and textures live together in `art/models/entity/`** and go into the game as they are.
   Its YAML turns them on (`model.art`), and a mob without them keeps its generated placeholder.
2. **They keep their own colours.** `rf gen` does not ask for palette colours there, and `rf art clean` is not run on
   them. Everything else stays on the project palette: items, icons, GUI parts, blocks, materials.
3. **What is still checked:** the bones the animations turn, box UVs inside the texture, the texture's size, and no
   half-transparent pixels.

Rejected: snapping the picks to the palette (it changes what Matěj picked), and adding their colours to the palette
(about a hundred more colours that every later `rf art clean` could snap an icon to).

## Consequences

- A mob's colours are judged by eye against the blocks and mobs around it: no check keeps them close to the palette.
- `art/models/entity/` is the source. A changed look replaces its files there.
