# Better Key Binds on CurseForge

Every field of CurseForge's create form, ready to paste (RLM-715). Matěj creates the project (RLM-720). The icon
waits for his approval before that.

CurseForge's rules this page follows: a name without the game, the class word or a version; a summary that says what the
project does; an English description that says what it adds and how to install it, with no link to a file download
outside CurseForge.

## The project

| Field | Value |
| --- | --- |
| Name | `Better Key Binds` |
| Summary | `Adds a secondary key to every key bind: set two keys for the same action, and either one triggers it.` |
| Class | Mods |
| Main category | `Utility & QoL` (a proposal: pick the closest in the form) |
| Additional categories | none needed; `Miscellaneous` if the form asks for one (a proposal: pick the closest in the form) |
| Avatar | [`avatar.png`](avatar.png), 400 x 400 |
| License | `Mozilla Public License 2.0` (MPL-2.0) |
| Source link | `https://github.com/matejkadlec/realmforge/tree/master/better-key-binds` |
| Issues link | `https://github.com/matejkadlec/realmforge/issues` |
| Project distribution (third-party launchers may download it) | on |

## Description

Paste it into the editor's source view. It uses only tags from CurseForge's list of
[supported HTML](https://support.curseforge.com/support/solutions/articles/9000284625-supported-html-tags-css-for-project-descriptions).

```html
<p><strong>Better Key Binds gives every key bind a secondary key, and either key triggers it.</strong> Open the chat with T or Enter, walk with WASD or the arrow keys, attack with a mouse button or a key.</p>

<h2>What it adds</h2>
<ul>
<li><strong>A second key column</strong> in Options &rarr; Controls &rarr; Key Binds, right of the primary key. It lists every key bind, those of other mods included.</li>
<li><strong>Two keys that act as one.</strong> A key bind stays held while either of its keys is held, and a press of either key counts. Sneak and Sprint set to Toggle switch on a press of either key.</li>
<li><strong>Keys, mouse buttons and combinations</strong> with Ctrl, Shift or Alt, as for the primary key.</li>
<li><strong>Conflict markers</strong> on the secondary column too, with a tooltip that names the other key binds.</li>
<li><strong>Support for <a href="https://www.curseforge.com/minecraft/mc-mods/controlling">Controlling</a></strong> (optional): the column also shows in its Key Binds screen, and its search by key, Show Conflicts and Toggle Free count secondary keys.</li>
</ul>
<p>Every secondary key starts unbound, so nothing changes until you set one.</p>

<h2>How to use it</h2>
<ol>
<li>Open Options &rarr; Controls &rarr; Key Binds.</li>
<li>Click the second button in a key bind's row.</li>
<li>Press a key or a mouse button. For a combination, hold Ctrl, Shift or Alt first. Esc unbinds the secondary key.</li>
</ol>
<p>Reset returns both keys of a key bind to their defaults, and Reset Keys does so for all of them.</p>

<h2>Installation</h2>
<ul>
<li>Requires Minecraft 26.1.2 with NeoForge 26.1.2.116 or newer.</li>
<li>Install it with the CurseForge App, or put the jar from the Files tab into your <code>mods</code> folder.</li>
<li>It is a client mod: only you need it, and it works on servers that do not have it.</li>
</ul>

<h2>Good to know</h2>
<ul>
<li>A key bind never holds the same key twice: a secondary key set to the primary's key unbinds the primary.</li>
<li>In game, a key's primary key bind wins. If D is Strafe Right's primary key and another key bind's secondary key, D only strafes right. In screens such as the inventory, the secondary key always works.</li>
<li>A secondary key on F3 does nothing, because the debug keys use F3.</li>
<li>Secondary keys are saved in <code>config/better_key_binds-secondary_keys.txt</code>, not in <code>options.txt</code>. Copy that file to take them to another instance.</li>
</ul>

<h2>License</h2>
<p>Better Key Binds is open source under the Mozilla Public License 2.0. Modpacks may include it.</p>
```

## Gallery

In this order, each a real screenshot of the game, 1920 x 1080 and unedited:

| File | Title |
| --- | --- |
| [`01-key-binds-screen.png`](01-key-binds-screen.png) | `The secondary key column in the Key Binds screen` |
| [`02-controlling.png`](02-controlling.png) | `The same column in Controlling's Key Binds screen` |
| [`03-both-keys.png`](03-both-keys.png) | `Key binds with both keys set` |

Taken with the repository's Key Binds screenshot run (`docs/dev-setup.md`, section 3.3) at GUI scale 3: pages 1 and 2
of vanilla's screen and page 1 of Controlling's. Other mods' key binds were unbound, so every yellow marker in them is
vanilla's own: its F3 debug keys share A, S, D and others, and two of its key binds share the middle mouse button.

## The first file

Build it with `./gradlew :better-key-binds:build` and upload
`better-key-binds/build/libs/better-key-binds-0.1.0+mc26.1.2.jar`.

| Field | Value |
| --- | --- |
| Display name | `Better Key Binds 0.1.0 (NeoForge 26.1.2)` |
| Release type | Release (RLM-709, question 2) |
| Game versions | `26.1.2`, `NeoForge`, `Client`, `Java 25` |
| Related project | `controlling`, optional dependency |

Changelog:

```html
<p>First release.</p>
<ul>
<li>Every key bind can have a secondary key, set in a second column of the Key Binds screen; either key triggers it.</li>
<li>Secondary keys can be keys, mouse buttons, or combinations with Ctrl, Shift or Alt.</li>
<li>Conflicts with secondary keys are marked and named in a tooltip.</li>
<li>Works in Controlling's Key Binds screen, with its search by key, Show Conflicts and Toggle Free.</li>
</ul>
```
