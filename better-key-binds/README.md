# Better Key Binds

A client-side NeoForge mod for Minecraft 26.1.2: every key bind can have a **secondary key**, as in World of
Warcraft, and either key triggers it. Bind Open Chat to Enter and T, Walk Forwards to W and the Up arrow, Attack to a
mouse button and a key.

It is a mod of its own that lives in the Realmforge repository: it does not depend on Realmforge, Realmforge does not
depend on it, and servers don't need it ([ADR 0048](../docs/decisions/0048-better-key-binds-our-own-client-mod-independent-of-realmforge.md)).

## Using it

- Options → Controls → Key Binds shows a second key button right of each key bind's primary one. Click it and press
  a key (with Ctrl, Shift or Alt held first for a combination) or a mouse button; Esc unbinds it. A key bind never
  holds the same key twice: giving the secondary key the primary's key (and modifier) unbinds the primary.
- Either key works: a key bind is held while either of its keys is held (letting go of one while the other is still
  down keeps it held), and a press of either key counts as a click. A toggle key (Sneak, Sprint set to Toggle) flips
  on a press of either key.
- The secondary key follows the same rules as the primary: NeoForge's key modifiers and its conflict contexts (an
  in-game key and a GUI key may share a key).
- In game, a key's primary key bind wins: with D as Strafe Right's key and Strafe Left's (or Advancements') secondary
  key, D only strafes right. The secondary key acts where no primary key bind takes the key, so with L as Advancements'
  key and JEI's Show Recipe's secondary key, L opens the advancements in game and shows recipes in the inventory.
  Vanilla's debug keys take no key: they act only with F3 held, so Open Chat's secondary key B opens the chat, and
  F3 + B still only shows hitboxes. F3 itself wins like any primary key, as Debug Overlay and Debug Modifier act on it
  alone: a secondary key on F3 does nothing on an F3 press. Screens check keys their own way (`KeyMapping#matches`, NeoForge's
  `isActiveAndMatches`), so there the secondary key always works: with I as Open/Close Inventory's secondary key, I
  closes the inventory too, and Drop, Pick Block, Swap Offhand and the hotbar keys work on a hovered slot with their
  secondary keys.
- A key bind's Reset returns both keys to their defaults; a secondary key's default is unbound. "Reset Keys" resets
  every secondary key too.
- Conflicts show as on the primary column: `[ key ]` in yellow, a yellow stripe and a tooltip naming the other key
  binds. With [Controlling](https://www.curseforge.com/minecraft/mc-mods/controlling), "Show Conflicts" lists rows
  whose conflict involves a secondary key, the search by key (`key:T`) finds key binds by their secondary key, and
  "Toggle Free" leaves out the keys used as secondary keys.
- Controlling's screen gets three fixes of its own: it opens with the search box unfocused (its suggestions show once
  it is clicked), the box can be clicked again after Esc closed it, and the category headings no longer reach into
  the first key bind's row.

Default: every secondary key is unbound.

## How it works

| Part | Where |
| --- | --- |
| Each key bind's secondary key: a hidden `KeyMapping` with its own key and `KeyModifier` and its primary's conflict context. It is in vanilla's key lookup, never in `Options.keyMappings`, so key presses reach it like any key and neither the Key Binds screen nor `options.txt` lists it. | `SecondaryKeyMapping` |
| The link from a key bind to its secondary key, the merge rules, loading and saving | `SecondaryKeys` |
| The secondary key file | `SecondaryKeysFile` |
| `isDown()` (held while either key is held), `consumeClick()` (both keys' clicks), `matches()` and `isActiveAndMatches()` (a screen's key check), `isDefault()` and `setToDefault()` (both keys), and the in-game lookup of a pressed key (primary key binds win) | `mixin/KeyMappingMixin`, `mixin/ToggleKeyMappingMixin` |
| The second key column on vanilla's Key Binds screen | `SecondaryKeyColumn`, `mixin/KeyBindsListKeyEntryMixin`, `mixin/KeyBindsListMixin` |
| Waiting for a pressed button's key (NeoForge screen events, on any screen that extends vanilla's) | `SecondaryKeyCapture`, `KeyCapture` |
| Focus on a Key Binds screen with a search box: closed on opening, kept in step with the box | `KeyBindsScreenFocus` |
| Controlling: its rows and category headings, "Show Conflicts", the search by key and "Toggle Free" | `mixin/controlling/` |

The secondary keys are saved in `config/better_key_binds-secondary_keys.txt`, one key bind per line:

```text
key.chat:key.keyboard.t
key.inventory:key.keyboard.e:SHIFT
key.attack:key.mouse.4
```

The key bind is its name as in `options.txt` (without `key_`), the key a key name, the modifier `CONTROL`, `SHIFT`
or `ALT` (none without one). Key binds of mods that are not installed keep their lines. The file is read once every
mod has registered its key mappings, not from `options.txt`, whose early startup save drops the lines of key binds it
does not know yet.

The Controlling mixins are in their own mixin config, which is not required: they only apply when Controlling is
loaded, and a Controlling update that changes the code they hook into never crashes the game. What it can cost:

- A class, method or field a mixin names is gone: Mixin skips that whole mixin and logs an error.
- A hook's injection point moved (a call it wraps or a call it injects at): the config's `defaultRequire` is 0, so
  Mixin skips that hook alone, and a warning names it. The config's plugin (`ControllingMixins`) checks the hooks
  when Controlling's class loads; MixinExtras applies a `@WrapOperation` only after that check, so the row's layout
  hook reports itself the first time a row is drawn, and the other two wraps (the search by key, the category
  headings) show only in game. Each hook then costs only what it adds:
  - the row's layout hook (the `setPosition` call it wraps): the secondary key column. Its button shows and is
    clickable only once the row has placed it, so Controlling's own layout stays, without a stray button (the row's
    other hooks sit at a method's end, which no update moves);
  - "Show Conflicts", the search by key or "Toggle Free": that tool ignores secondary keys again;
  - the category headings: they reach into the next row again, as in Controlling itself.

After a Controlling update in the pack, move the `compileOnly` versions in `build.gradle`, check the column in game,
and look for `Better Key Binds:` warnings in the log.

## Building and testing

From the repository root ([AGENTS.md](../AGENTS.md#commands) has the setup):

```bash
./gradlew :better-key-binds:build          # jar in better-key-binds/build/libs/, JUnit
./gradlew :better-key-binds:installToPrism # copy the jar into the Prism instance (docs/dev-setup.md)
./gradlew runClient                        # the dev client loads it next to Realmforge's mods
```

The JUnit tests cover the file format, the key capture, the merge of both keys (NeoForge's key check of the container
screens included), the primary key winning a shared key (debug keys on plain keys aside), a secondary key taking its own primary's
key, and the conflicts with secondary keys.

## Releases

Version: `better_key_binds_version` in `gradle.properties` in this folder, shown as `<version>+mc<minecraft
version>`, from 0.1.0. A release is tagged `better-key-binds-v<version>` (for example `better-key-binds-v0.1.0`) and
carries the jar; Realmforge's own releases keep their `v*` tags. The Realmforge modpack ships this jar next to the
core mod's.

[`curseforge/`](curseforge/page.md) holds what its CurseForge page needs: every field of the create form and the first
file's (`page.md`), the icon with the script that draws it, and the screenshots. None of it goes into the jar.

## License

MPL-2.0, see [LICENSE](LICENSE).
