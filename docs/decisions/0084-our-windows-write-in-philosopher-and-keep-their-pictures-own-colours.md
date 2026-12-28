# 0084. Our windows write in Philosopher, their pictures keep their own colours, and their tabs hang below them

Date: 2026-12-28

Status: Accepted (amends [0007](0007-asset-pipeline.md) and
[0081](0081-pictures-are-drawn-in-code-with-draw-with-python.md): one project palette)

## Context

Our windows wrote in Minecraft's font, their tabs were vanilla buttons, and the spellbook was a page repeated from a
64 px tile. Matěj decided on 2026-12-27 and 2026-12-28 (RLM-694, RLM-700):

- the typeface is **Philosopher** in its bold cut (SIL Open Font License 1.1);
- the tabs are a bar that hangs under the window and shows icons, with a setting for names;
- the spellbook is an open book with two pages. He approved the drawing, and the book and the tabs' icons came with it
  as finished sprites, to be used as they are.

The book uses shades of paper, leather and gold of its own, most of them not in `art/palette/realmforge.gpl`.

The game rasterises a TrueType font once per font definition, at a fixed number of texture pixels per GUI pixel, and
draws it without smoothing: text is sharp only where that number is the screen's.

## Decision

1. **Our windows and their tooltips write in Philosopher Bold**, in four sizes: title 14, heading 11, text 9 and small
   8 GUI pixels (`client/screen/Lettering`). The spellbook starts, every other window of ours follows with its own
   ticket. The HUD, the config screen and vanilla's screens keep Minecraft's font. Its letters are also the fallback
   for the characters Philosopher lacks (`realmforge:fallback`), without Unifont, its sheets of every other script:
   the game walks through all characters of each font at every resource reload.
2. **Each size is written once per number of screen pixels a GUI pixel may cover** (`generate/fonts.py`, `STEPS`), and
   the window picks the one that fits its GUI scale. A window that a small screen shrinks shrinks to one of these
   steps.
3. **The font file and its licence ship together** in `assets/realmforge/font/`.
4. **A window's picture that Matěj approved goes into the game as it was drawn** (`art/textures/gui/`): one sprite, a
   pixel for a GUI pixel, in its own colours. `rf art clean` is not run on it and validation does not ask for palette
   colours there. Its size and no half-transparent pixels are still checked. Icons, items, blocks and materials stay on
   the project palette.
5. **A window's tabs hang from its bottom edge** (`client/screen/TabBar`), as icons by default or as names, by the
   client option **Tab Display Names**, one for every window with such a bar. The gear has a bar of its own at the
   right end.

Rejected: one font definition scaled to every GUI scale (uneven letters), and snapping the book to the palette (it
changes what he approved).

## Consequences

- A translation into a script that neither font holds (Chinese, Arabic) puts `minecraft:default` into
  `realmforge:fallback` in its resource pack, and pays for it with longer reloads.
- The jar grows by the font (about 110 KB).
- A new text size or a new GUI scale is a line in `generate/fonts.py`, not a new file by hand.
- Texts are wider or narrower than in Minecraft's font, so a window that moves to Philosopher needs its widths checked
  at GUI scale 2, 3 and 4.
