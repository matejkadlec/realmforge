# 0081. Pictures are drawn in code with our own library, draw-with-python

Date: 2026-12-28

Status: Accepted (supersedes [0023](0023-texture-generator.md), refines [0007](0007-asset-pipeline.md): no image
generator)

## Context

[0023](0023-texture-generator.md) made Retro Diffusion Fast the generator of our textures. In December agents drew
pictures with Python scripts instead: the spellbook, the character sheet and the tab icons (RLM-694, RLM-700, RLM-225),
then seven Arms icons beside the generated ones, the logos and the icon (RLM-691) and Undervault's three mobs
(RLM-743). Matěj compared them and decided:

- 2026-12-27: "We won't use Retro Diffusion. It's simply worse, and it costs extra money." He found the generated
  spell icons "quite mid".
- 2026-12-28: the drawing tools become a library of their own,
  [draw-with-python](https://github.com/matejkadlec/draw-with-python), public and MIT, made mainly for our art; agents
  use it when they draw for Realmforge, and may change it and push to its repository during that work, reviewed by an
  independent review agent.

RLM-701 holds both decisions and connects the library to the pipeline. The rule for agents starts now, with rule 14 of
[AGENTS.md](../../AGENTS.md#rules).

## Decision

1. **Agents draw our pictures in Python code with draw-with-python:** textures, icons, GUI parts, mob textures, and
   everything else players see. No image generator, so Retro Diffusion is out like PixelLab before it.
2. **General drawing tools live in the library, our art lives here.** A missing or broken tool is fixed there, through
   a pull request that an independent review agent has passed. Realmforge's pictures and the scripts that draw them stay
   in this repository, All Rights Reserved ([0067](0067-the-mod-is-all-rights-reserved-imported-rooms-included.md)), and
   never go into the library, which is MIT.
3. **What stays from 0023 and 0007:** no vanilla textures and no other artist's work as input or as something to trace;
   one project palette, `art/palette/realmforge.gpl`; `rf art clean` and the gallery; Matěj reviews what players see,
   but for a batch he deferred ([0074](0074-an-agent-picks-the-art-of-a-batch-whose-review-matej-deferred.md)).
4. **Drawing needs nothing that only Matěj's machine has.** A ticket is not local-only because it needs a picture.

Rejected: keeping the drawing tools in `tools/` (a second project of Matěj's could not use them, and they have nothing
to do with our content), and keeping Retro Diffusion as a fallback (two looks in one game, and credit to top up).

## Consequences

- Cloud sessions can take art tickets. Tickets that carry `Location: local-only` only for their textures lose the
  reason for it.
- Generated textures that are in the game stay until their picture is drawn anew.
- Until RLM-701 pins the library's version and adds `rf art draw`, a script runs through `uv run --no-project --with`
  (rule 14), and its picture enters the pipeline as a candidate like any other.
- The design documents and the roadmap still name Retro Diffusion in places. RLM-701 updates them; where they
  disagree with this decision, this decision holds.
