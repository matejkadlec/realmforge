# Development setup

Development happens in **WSL (Ubuntu)**; playing and playtesting happen on **Windows**: the dev client with the QA
mod from a Windows clone ([section 3.2](#32-on-windows-playtests)), the full modpack in Prism Launcher
([section 4](#4-playing-the-pack-on-windows-prism-launcher--packwiz-installer)). Background:
[ADR 0011](decisions/0011-repository-layout-and-workflow.md).

## 1. Tools in WSL (no sudo needed)

Keep the repository on the Linux filesystem (e.g. `~/projects/realmforge`). Never build from `/mnt/c/...`:
the Windows-WSL file bridge makes Gradle many times slower.

| Tool | Install |
| --- | --- |
| Java 25 (Temurin) | [SDKMAN](https://sdkman.io): `curl -s "https://get.sdkman.io" \| bash`, then `sdk install java 25.0.4-tem` (and `sdk default java 25.0.4-tem`) |
| Python 3.12+ and uv | [uv](https://docs.astral.sh/uv/): `curl -LsSf https://astral.sh/uv/install.sh \| sh`; uv downloads the pinned Python itself |
| git, GitHub CLI | usually preinstalled; `gh auth login` once |
| packwiz | needs Go once: unpack the [Go tarball](https://go.dev/dl/) into `~/.local/share/go`, then `GOBIN=~/.local/bin ~/.local/share/go/bin/go install github.com/packwiz/packwiz@ef87d964f8cbd52b3b13ea42453ef322290e2b9e` |

SDKMAN adds itself to `~/.bashrc`. Scripts and non-interactive shells need
`source ~/.sdkman/bin/sdkman-init.sh` first.

**The room gallery's renderer** (`uv run rf rooms gallery`, [tools/README](../tools/README.md#rooms)) draws on
Vulkan, and in WSL without a GPU on Mesa's software driver lavapipe, from the package `mesa-vulkan-drivers`. Ubuntu
on WSL usually has it already: `ls /usr/share/vulkan/icd.d/lvp_icd.json` finds it. Otherwise it is the one install
here that needs sudo: `sudo apt install mesa-vulkan-drivers`. Without it the gallery stops with a message naming the
package.

**A native Ubuntu machine without a display** (a server; checked on 26.04) needs the same tools and a few packages that
Ubuntu on WSL has or does without:

```bash
sudo apt install zip unzip xvfb libgl1-mesa-dri mesa-vulkan-drivers libxi6 libxtst6
```

SDKMAN needs `zip` and `unzip`. Java's window toolkit needs `libxi6` and `libxtst6`: without them the client with the
whole pack crashes when a world loads (`UnsatisfiedLinkError: ... libXi.so.6`, through Distant Horizons). The client
runs headless, offline and drawn on the CPU, as in the runs without input of [3.3](#33-in-wsl-quick-checks):
`xvfb-run -a -s "-screen 0 1280x960x24" ./gradlew runClient -PofflineClient`, with the variable of one of those runs
set, or it stays on the title screen. There is no sound.

**Which Java runs Gradle.** `gradlew` starts on whatever Java `JAVA_HOME` or `PATH` gives it (17 or newer). The
Gradle daemon, which compiles the build scripts and runs the build, always runs on Java 25:
`gradle/gradle-daemon-jvm.properties` (written by `./gradlew updateDaemonJvm --jvm-version=25`) makes Gradle pick an
installed Java 25 or download it into `~/.gradle/jdks` through the foojay resolver. Without it, a newer default Java
(26, say) fails before configuration with `Unsupported class file major version 70`, because Gradle 9.2.1 runs only
on Java 17 to 25. The mod's own toolchain (`java.toolchain` in `*/build.gradle`) is Java 25 as well: Minecraft 26.1
runs on it ([ADR 0026](decisions/0026-platform-minecraft-26-1-2-neoforge.md)).

**Which Java runs our tools.** `uv run rf ids vanilla` (the vanilla data generator) and `uv run rf pack-boot` (the
NeoForge installer, the server and the client) start Java themselves, from `JAVA_HOME` or `PATH`, and need Java 25;
the pack boot stops with a clear message on an older one. With SDKMAN's default at 25 that just works; Gradle's own
download in `~/.gradle/jdks` also serves: `JAVA_HOME=$(ls -d ~/.gradle/jdks/*25*/ | head -1) uv run rf pack-boot`.

## 2. First build

```bash
uv sync                      # Python environment
uv run rf gen --check        # content valid, generated files up to date
uv run pytest
./gradlew build              # first run downloads Minecraft + assets (~1 GB) and decompiles: 5-10 minutes
./gradlew runGameTestServer  # headless GameTests
uv run rf gametest-log       # no data loading errors in the GameTest log
```

Optional, for agents and for reading Minecraft code: `./gradlew :mod:extractMinecraftSources` unpacks the
decompiled Minecraft + NeoForge sources into `build/mc-sources/`.

## 3. The dev client (`runClient`)

`./gradlew runClient` starts a dev client with the core mod and the QA mod, so the `/qa` commands work, and with
every client-side and shared mod of the pack (3.1). Its game directory is `run/client` in the checkout (saves,
options, logs). Playtests run it on Windows (3.2), where mouse look works; in
WSL it is good only for "does it load" checks (3.3).

### 3.1 What every dev client gets

- **Your own Minecraft account.** The client run has `devLogin = true` (`qa-mod/build.gradle`): ModDevGradle starts
  the game through covers1624's [DevLogin](https://github.com/covers1624/DevLogin), so you play as yourself, with
  your skin, instead of an offline player named `Dev`. The first launch on a machine prints a `[DevLogin]` line
  with a Microsoft link and a code in the console; open the link, enter the code and sign in with the Microsoft
  account that owns Minecraft, and the game starts. DevLogin keeps the tokens in `~/.devlogin/accounts.json`
  (`%USERPROFILE%\.devlogin\accounts.json` on Windows) and reuses them; when they expire, the console asks again.
  The file holds login tokens: never commit, share or paste it. Deleting it logs you out.
  Your skin comes from one profile lookup at Mojang's session server when the game starts. When it times out, the
  log shows `Couldn't look up profile properties ... Read timed out`, and vanilla plays the whole session with a
  default skin. The dev client therefore tries the lookup up to three times (RLM-570, architecture 19.3), logging
  `Profile lookup failed; trying again`; a default skin after three failures means the session server is down, and a
  restart once it answers brings the skin back.
  `./gradlew runClient -PofflineClient` skips DevLogin and starts as the offline player `Dev`, without any prompt:
  agents use it for their screenshot runs (3.3), because nobody answers the login prompt there. Without the
  property the client logs in through DevLogin as before.
- **Default options.** Before the client starts, `seedDevOptions` copies `dev/options.txt` into
  `run/client/options.txt`, but only while that file does not exist, so what you change in game persists. The
  defaults: GUI scale 2, master volume off, VSync off, field of view 110, FOV effects off, no accessibility
  onboarding and no tutorial hints. Delete `run/client/options.txt` to get them back. To change them for every
  fresh client, edit `dev/options.txt` without comment lines (Minecraft logs those as bad options); option names
  and encodings are vanilla's (`fov:1.0` is 70 + 40 × 1.0).
- **The pack's config.** Before every launch, `seedPackConfig` copies the pack's config overrides
  (`pack/config/`) into `run/client/config/`, replacing the files the mods wrote, as packwiz-installer does for a
  player; the dev server and the GameTest server get them too. So a mod's settings changed in game last only until
  the next launch: change them in `pack/config/` ([pack README](../pack/README.md#configuration)). The quest book
  (`config/ftbquests/quests/`) is replaced whole, so the run holds exactly what `rf gen` wrote, and a quest edited
  in game is gone at the next launch: change `content/quests/` instead.
- **The whole pack.** Every mod in `pack/mods/` whose `side` is `client` or `both` (JEI, Jade, Better Combat,
  FTB Quests, Sodium, Iris, Distant Horizons and the rest), at the exact build the pack ships
  ([ADR 0042](decisions/0042-the-dev-runs-load-the-whole-pack.md)). `qa-mod/build.gradle` reads the list from
  `pack/mods/*.pw.toml`, so a mod added to or removed from the pack is in or out of the next launch; the first
  launch after a change downloads the new jars (Modrinth's Maven, CurseMaven for the FTB mods), and
  `verifyPackClientMods` checks each jar against the hash in its `.pw.toml`. The dev server and the GameTest server
  load the `server` and `both` mods the same way, so the GameTests run with them too. Apotheosis keeps Apothic
  Attributes' crit and dodge switched off ([architecture 19.4](architecture.md#194-optional-integrations)), and
  Yeetus Experimentus skips the experimental-settings warning that our data pack dimensions cause for every new
  world ([architecture 15.1](architecture.md#151-dimensions)). In game, `/qa cast 200` makes you cast for 10
  seconds: a test animation plays and melee, Better Combat's included, is blocked until it ends
  ([ADR 0020](decisions/0020-cast-animations-and-melee-while-casting.md)).
- **The pack's default keys.** Default Options sets the pack's default keys from
  `pack/config/defaultoptions/keybindings.txt` ([pack README](../pack/README.md#configuration)). A new
  `run/client/options.txt` starts with them; an existing one keeps its keys until you press **Reset Keys** in Key
  Binds (or delete the file, which also brings back `dev/options.txt`). Controlling adds a search to Key Binds.
- **A lean client on demand.** `./gradlew runClient -PleanClient` loads only our mods, GeckoLib (the core mod's
  model library), Player Animation Library (the core mod's cast animation, on the client) and Yeetus Experimentus: it
  starts faster, for quick checks and agents' screenshot runs, and shows our code without the other mods.
  `-PwithBetterCombat` adds Better Combat and Cloth Config to it:
  `./gradlew runClient -PleanClient -PwithBetterCombat`, and `-PwithControlling` Controlling and Searchables. Without
  `-PleanClient` these flags change nothing, because the whole pack has those mods already.
- **WorldEdit on demand, for building** (RLM-393,
  [ADR 0053](decisions/0053-target-dummies-in-the-pack-worldedit-for-building-and-no-ftb-teams-parties.md)):
  `./gradlew runClient -PwithWorldEdit` (`.\gradlew.bat runClient -PwithWorldEdit` on Windows) adds WorldEdit 7.4.3
  to the client, full or lean. It is no pack mod, so players never get it; `qa-mod/build.gradle` pins it and checks its
  hash like the pack's mods (`verifyWorldEdit`). WorldEdit's commands need a world with commands allowed. Matěj's guide
  is the Confluence page "WorldEdit guide (RLM-393)" in his space; section 4 installs it into Prism.
- **The Key Binds headers are checked.** Once the title screen shows, the QA mod logs every key category Key Binds
  lists with its header (`Key categories in Key Binds (...)`), and an error for each header that shows a raw
  translation key (`Key category ... has no translation`, RLM-382). The core mod's resources carry the headers the
  pack's mods lack ([architecture 19.4](architecture.md#194-optional-integrations)).
- **No `@OnlyIn` warning screen.** A dev run (never a player's game) would stop at a loading screen listing every
  mod that still uses NeoForge's `@OnlyIn` (Jade Addons); the runs set `neoforge.warnings.onlyin.hide`, and the log
  keeps the `OnlyInWarningsHandler` lines.
- **Logs.** Every launch writes `run/client/logs/latest.log` and `run/client/logs/debug.log` (the same plus debug
  lines); older launches are gzipped next to them (`2026-10-12-1.log.gz`, `debug-1.log.gz`), and a crash leaves a
  report in `run/client/crash-reports/`. To hand a problem to an agent, attach the file, or paste the output of
  `grep -nE "ERROR|Exception" run/client/logs/latest.log`.

### 3.2 On Windows (playtests)

The Windows client has native graphics and working mouse look, and unlike Prism (section 4) it loads the QA mod.
It needs its own clone on the Windows file system. Never build the WSL checkout from Windows (`\\wsl$\...`), and
never a Windows folder from WSL (`/mnt/c/...`).

Once, in PowerShell, with [Git for Windows](https://git-scm.com/download/win) and a JDK installed (Temurin 25 from
[adoptium.net](https://adoptium.net/); any Java 17 or newer starts Gradle, and the daemon finds or downloads Java 25
by itself, see [section 1](#1-tools-in-wsl-no-sudo-needed)):

```powershell
cd $HOME\projects
git clone https://github.com/matejkadlec/realmforge.git realmforge-win
```

Everything the build needs is in the repository: the generated files are committed (no Python or uv), and
`.gitattributes` keeps LF line endings (CRLF only for `.bat`), so nothing comes from WSL. The first `runClient`
downloads Minecraft and NeoForge and takes several minutes; then DevLogin asks for your login (3.1).

For each playtest, switch the clone to the branch under test and start the client:

```powershell
cd $HOME\projects\realmforge-win
git fetch origin
git switch <branch>
.\gradlew.bat runClient
```

For a later revision of the same branch, `git pull --ff-only` updates it. After a rebase (a `qa1` that rebased the
played branch, a force-pushed revision), your branch and `origin/<branch>` have diverged and the pull refuses:
`git fetch origin` followed by `git reset --keep origin/<branch>` moves it to the remote head, which
`git rev-parse --short HEAD` prints, and refuses to discard local edits. The handoff says which of the two to run.
When you are done, `.\gradlew.bat --stop` stops the Gradle daemon and frees its memory. Then answer in any Claude Code
session: `qa1` when the playtest passed (the batch gets its pull request), or `qa2` with what is wrong (the agent
revises the same branch; [AI development flow](ai-development-flow.md#playtest-handoff)). A retest of a pull request
that is already open (a reconfirmation) is answered in the session that asked for it.

Every playtest leaves its branch in the clone, and the Claude desktop app adds its session branches and worktrees.
`git_clean_worktrees.ps1`, the PowerShell port of the cleanup script, removes the merged ones from the clone's
`master`:

```powershell
cd $HOME\projects\realmforge-win
git switch master
git pull --ff-only
powershell -ExecutionPolicy Bypass -File .\git_clean_worktrees.ps1
```

What it keeps, its options and its requirements are in the
[README](../README.md#git-worktree-cleanup).

### 3.3 In WSL (quick checks)

Windows 11 shows Linux GUI apps through **WSLg**, so `./gradlew runClient` in WSL opens the game window on the
Windows desktop. Use it for quick checks: does the game load, does the item show up, does a screen open.

To check an agent's batch in WSL, play from a **playtest checkout**, a detached worktree of the handed-off head
(`../realmforge-worktrees/<dir>-playtest`), never from the agent's own worktree: the agent may build or rebase
there while the game runs. The handoff gives the commands
([AI development flow](ai-development-flow.md#launch-commands)).

- **Mouse look does not work.** The camera snaps to straight down and does not follow the mouse: WSLg passes input
  over Wayland and RDP and gives GLFW no relative pointer lock, which first-person mouse look needs
  ([microsoft/wslg#376](https://github.com/microsoft/wslg/issues/376)). Our code cannot fix it, so anything that
  needs looking around runs on Windows (3.2).
- **WSLg must be on.** `%USERPROFILE%\.wslconfig` must not set `guiApplications=false` (the client then fails with
  `glfwInit failed`), and `echo $DISPLAY` in WSL prints `:0`.
- **Graphics** go through WSLg's GPU path (Mesa D3D12), which is slower than native. The `EARLYDISPLAY` line
  `GL info:` in the log names the renderer; `llvmpipe` there means software rendering on the CPU. Then run
  `wsl --update` in PowerShell, update the GPU driver on Windows, run `wsl --shutdown` and retry.
  `glxinfo -B` (package `mesa-utils`) should report a `D3D12` renderer.
- **Harmless log messages** that look like errors:
  - `Failed to load library flite` with a stack trace: the narrator; WSL has no `libflite.so`.
  - `Error starting SoundSystem` and `Failed to open OpenAL device`, plus ALSA lines in the console: WSL has no
    audio device.
  - `Ambiguity between arguments [teleport, ...]` (also `[time, ...]`, `[waypoint, ...]`): vanilla's command tree,
    logged in dev environments.
  - `neoforge:pipeline/item_cutout_unlit shader program does not use sampler Sampler2` (and
    `item_translucent_unlit`): NeoForge's render pipelines.
  - `Ignoring chat session from Dev due to missing Services public key`: only in the offline `Dev` profile.
- **The runs without input below work in a cloud session too** (RLM-992): each starts the client offline
  (`-PofflineClient`) and headless (`xvfb-run`; cloud sessions have Xvfb and Mesa), and none has a step that needs
  Matěj's machine. Mesa draws in software there, so they show models, textures, screens and poses, but say nothing about
  shaders, frame rates or sound. Only a run without `-PofflineClient` stays local, because it waits for his Minecraft
  login.
- **Cast screenshots without input.** `REALMFORGE_QA_CAST_SHOTS=<label> ./gradlew runClient` makes the QA mod
  create a superflat world from the title screen, run `/qa cast`, save the cast pose and quit, about 50 seconds
  after the title screen, with the whole pack, so Better Combat is loaded (`-PleanClient` shoots without it, and
  `-PleanClient -PwithBetterCombat` with it but without the other pack mods). It shoots six views (looking level,
  up 45 and 80 degrees, down 45 and 80, right after a 90-degree turn) in four cameras (first person, both
  third-person views, and a still `side` camera 2.5 blocks to the player's right) at field of view 110 and 70, to
  `run/client/screenshots/<label>-<plain|bettercombat>-<view>-fov<n>-<camera>-hold.png`, plus the peak of the
  pulse (`-pulse.png`) looking level. It needs no mouse, so it works around the broken mouse look above; agents
  use it to check the framing of cast animations (RLM-89, RLM-108). Agents add `-PofflineClient` (3.1), usually
  with `-PleanClient`: `REALMFORGE_QA_CAST_SHOTS=<label> ./gradlew runClient -PofflineClient -PleanClient`.
  Without `-PofflineClient` DevLogin runs first, and without a cached login it waits for the console prompt.
  Headless: `xvfb-run -a -s "-screen 0 1280x960x24"` before it, with the variable set.
- **Spell screenshots without input.** `REALMFORGE_QA_SPELL_SHOTS=<label> ./gradlew runClient -PofflineClient
  -PleanClient` makes the QA mod create a superflat world from the title screen, build a wall 8 blocks ahead and cast
  a few spells along the player's look: the twin test spells at a villager and at the wall, Arcane Missiles at the
  wall, one bolt in first person, Frostbolt and Fireball forming in the player's hands (from a camera on the hands,
  and through the player's eyes at a field of view of 70 and of 110) and flying to the wall, a cast cancelled half
  way, Arcane Missiles' hands, a Frostbolt that kills a villager, and a Hewn Chanter's Stoneform at a villager. It saves frames of each
  scene, without the HUD, most from a still camera beside the flight, to
  `run/client/screenshots/<label>-<scene>-t<tick>.png`, and quits, in about five minutes. Agents use it to look at a
  projectile's model and material, its trail, the burst of its impact, and what forms in a caster's hands: a model
  growing cube by cube, where it sits in first person, an interrupted cast fading and the bolt leaving the hands
  (RLM-639, RLM-640). Six scenes named `animation-…` are the arms' cast animations (RLM-641), each from the camera on
  the hands and through the player's eyes, the latter with the HUD: Ice Barrier's push of an instant spell (no cast
  bar), the release as a Frostbolt leaves, and Arcane Missiles' channel. The first ones, `swing-…`, are the Warrior's
  weapon moves with their trails (RLM-444), from the camera on the hands, from ahead of the player and through their
  eyes: Slam with a sword and with a two-handed Katana, the stab with a sword and an axe, the bash with the shield in
  either hand; run them with `-PwithBetterCombat`, which is what makes a weapon two-handed. Both kinds run at a
  quarter of the game's speed (`/tick rate 5`): a headless client draws only a few frames a second, fewer than the
  ticks of a half-second animation. `REALMFORGE_QA_SPELL_SHOTS_SCENES=<start>` runs only the scenes whose names start
  with it (`animation`, about three minutes; `swing`), so one part can be looked at again without the rest. Headless:
  `xvfb-run -a -s "-screen 0 1280x720x24"` before it, with the variable set.
- **Key Binds screenshots without input.** `REALMFORGE_QA_KEY_BINDS_SHOTS=<label> ./gradlew runClient -PofflineClient`
  makes the QA mod open Key Binds from the title screen (Controlling's screen, as a player sees it), save it page by
  page from the top of its list to the bottom, each page sharing a row with the one before, to
  `run/client/screenshots/<label>-keybinds-<page>.png` in a 1280×960 window, and quit, in about a minute with the whole
  pack (RLM-382). `REALMFORGE_QA_KEY_BINDS_SHOTS_SIZE=1920x1080` takes them in a window of that size, and with
  `-PleanClient` the screen is vanilla's (`-PleanClient -PwithControlling`: Controlling's without the other mods), as
  for the pictures of Better Key Binds' CurseForge page (RLM-715). It needs no world and no mouse, so it runs headless
  too: `xvfb-run -a -s "-screen 0 1920x1080x24" ./gradlew runClient -PofflineClient` with the variable set (cloud
  sessions have Xvfb and Mesa).
- **Spell tree screenshots without input.** `REALMFORGE_QA_SPELL_TREE_SHOTS=<label> ./gradlew runClient -PofflineClient
  -PleanClient` makes the QA mod create a superflat world and a Mage, so the spellbook opens by itself, click Choose,
  plan points, take some back and Confirm as a player would (real clicks and real payloads, which a GameTest's fake
  player cannot send), close it and cast Frostbolt for the HUD's spell bar and cast bar with their icons
  (`4b-hud-cast-bar`, RLM-642), repeat it with a Warrior for Bloodthirst's arrow and the Spell Bar tab's clicks, both
  tabs at GUI scale 2, 3 and 4 with the tabs' icons and names (RLM-694) and in a 1280×720 window, save each state to
  `run/client/screenshots/<label>-spelltree-<state>.png`, log
  `Spell tree check passed` or `FAILED` for what each click should do, and quit (RLM-333). Headless:
  `xvfb-run -a -s "-screen 0 1920x1080x24"` before it, with the variable set.
- **Compass screenshots without input.** `REALMFORGE_QA_COMPASS_SHOTS=<label> ./gradlew runClient -PofflineClient` makes
  the QA mod create a normal world and use the Wayfarer's Compass as a player would: pick a group, search with a double
  click, with Enter and with Find Another, type, clear (real clicks and payloads, RLM-319). It saves each state to
  `run/client/screenshots/<label>-compass-<state>.png`, at GUI scale 3, 2 and on Minecraft's smallest screen, logs
  `Compass check passed` or `FAILED`, and quits, in about three minutes with the whole pack, whose places it lists.
  Headless: `xvfb-run -a -s "-screen 0 1920x1080x24"` before it, with the variable set.
- **Gear screenshots without input.** `REALMFORGE_QA_GEAR_SHOTS=<label> ./gradlew runClient -PofflineClient
  -PleanClient` makes the QA mod create a superflat world and a Mage, put on every armor look of ours in turn (the
  pieces that share a `look`, each in its slot), save the player from the front and from the back to
  `run/client/screenshots/<label>-gear-<look>-<front|back>.png` with the HUD hidden, then open the survival inventory
  with every armor piece in it for the item icons (`<label>-gear-inventory.png`), and quit (RLM-505). Headless:
  `xvfb-run -a -s "-screen 0 1280x960x24"` before it, with the variable set.
- **Mob screenshots without input.** `REALMFORGE_QA_MOB_SHOTS=<label> ./gradlew runClient -PofflineClient
  -PleanClient` makes the QA mod create a superflat world, put every custom mob in front of the player in turn, each of
  its variants, and save it to `run/client/screenshots/<label>-mob-<mob>[-<variant>]-<view>.png` without the HUD
  (`front`, `half` turned, `left`, `right`, `back`), then the first variant walking past, swinging for a hit and casting
  (Stoneform, Hurled Boulder, Quake, the Illusioner's bolt, silence and images) at a quarter of the game's speed
  (`-walk-t<tick>`, `-swing-t<tick>`,
  `-<spell>-t<tick>`), and quit (RLM-743). A quadruped (RLM-933) bites, then crouches and leaps (`-crouch-t<tick>`) and
  curls up and lunges (`-curl-t<tick>`, a boulder's roll) from its side, and is shot curled up from all five sides
  (`-curled-front`); one that lurks (RLM-934) also asleep as it appears (`-asleep`) and waking (`-wake-t<tick>`). A slime is shot in its three sizes (`-size4-front`), then jumping and
  splitting (`-jump-t<tick>`, `-split-t<tick>`). `REALMFORGE_QA_MOB_SHOTS_MOBS=<regular expression>` takes only the mobs whose
  ids match; `glow` is the Illusioner with Glowing, in the open and behind a wall, and a glowing slime (RLM-1008).
  Headless: `xvfb-run -a -s "-screen 0 1280x960x24"` before it, with the variables set. The last scene,
  `decoys`, is the test titan among its two mirror images with the HUD on (`<label>-mob-decoys-titan-in-the-middle`,
  `-decoy-in-the-middle`, `-burst-t<tick>`), to see whether Neat's cards or Jade's tooltip tell them apart (RLM-822): run
  it without `-PleanClient`, so the pack's mods load, with `REALMFORGE_QA_MOB_SHOTS_MOBS=decoys`.
- **Realm portal screenshots without input.** `REALMFORGE_QA_PORTAL_SHOTS=<label> ./gradlew runClient -PofflineClient
  -PleanClient` makes the QA mod create a superflat world and a level 1 Mage, build a frame of Gatewright Bricks round
  a Gatewright Sealstone in front of them and save to `run/client/screenshots/<label>-portal-<state>.png`: the frame
  with each block's name over the hotbar (`held-bricks`, `held-sealstone`), a trip into Undervault refused without its
  unlock and then below its entry level (`refusal-unlock`, `refusal-level`: "Requires level 6."), and the signet on
  the sealstone at level 1 and at level 6 (`sealstone-level`, `opens-onto`: the lit portal and "The portal opens onto
  the Undervault") (RLM-306, RLM-337, RLM-394). Then the portal's look without the HUD (RLM-300, RLM-301): the portal
  lit onto Undervault in its frame's stone look at two moments of its stream (`lit-front-a`, `lit-front-b`), a storm
  blink started with `/qa realm storm` at a slowed tick rate (`lit-storm-1` to `lit-storm-3`: one of them is dark) and
  the portal from its left (`lit-angle`); then it steps through, and shows the frame the trip built in Undervault,
  lit back onto Overworld with the shared swirl in a washed-out frame, under night vision (`return-front-a`,
  `return-front-b`, `return-angle`), and quits. Headless: `xvfb-run -a -s "-screen 0 1280x960x24"` before it, with
  the variable set.
- **Room screenshots without input.** `REALMFORGE_QA_ROOM_SHOTS=<what> ./gradlew runClient -PofflineClient
  -PleanClient`, where `<what>` is a room, a folder or a file of `art/rooms/` (several with commas between), makes the
  QA mod create an empty world, show each room as `/qa room show` does and save it from inside, without the HUD, to
  `run/client/screenshots/<room>-<view>.png`: from the doorway at a player's eyes (`door`), from the middle to the four
  sides (`middle-<side>`), from every corner (`corner-<corner>`), straight up (`up`), the cameras the room's script
  names, and from above with the ceiling off (`above`); then it quits (RLM-781). A room takes about 50 seconds.
  `REALMFORGE_QA_ROOM_SHOTS_VIEWS=<regular expression>` takes only the views whose names match.
  `REALMFORGE_QA_ROOM_SHOTS_SEED=<number>` picks the draw of a room with chance tables of its own (0 unless set).
  `REALMFORGE_QA_ROOM_SHOTS_WATCH=<minutes>` keeps the client open: it shoots a room again as soon as `rf rooms build`
  has written it anew, also when only a camera or the cut changed, and quits when none has changed for that long. A view
  the client had drawn nothing of after 200 ticks, as on a busy machine, is an error in the log: take it again. Headless:
  `xvfb-run -a -s "-screen 0 1280x720x24"` before it, with the variables set. How rooms are built:
  [tools/README](../tools/README.md#the-room-kit).
- **A trace of real charges without input.** `REALMFORGE_QA_CHARGE_TRACE=<label> ./gradlew runClient -PofflineClient`
  makes the QA mod create a superflat world from the title screen, make a level-18 Warrior and cast Charge at a husk from
  several setups (from either side, diagonally, with forward held, at a mod's target dummy when the pack has one),
  logging the real local player's position tick by tick in `[charge-trace]` lines and quit, in about two minutes with
  the whole pack (`-PleanClient` shortens it). It is the only automated check of what a player's client does with a
  charge, as a GameTest's fake player has no client (RLM-543). It runs headless:
  `xvfb-run -a -s "-screen 0 1280x720x24" ./gradlew runClient -PofflineClient` with the variable set. Each setup ends with
  a `===` line: the closest the player came to the target, where the target was stunned and where the player stopped, in
  blocks from the target's middle.
- `./gradlew runServer` starts a dev dedicated server in `run/server` with the pack's `server` and `both` mods;
  accept the EULA once in `run/server/eula.txt`.

### 3.4 Building set pieces (the workshop)

Set pieces are built in the dev client and imported with `rf` ([design: the building
workflow](design/set-pieces.md#the-building-workflow), [tools/README](../tools/README.md#set-pieces)). Build on
Windows (3.2), where mouse look works:

1. In the Windows clone on `master` (or the branch you work on), `.\gradlew.bat runClient`, and create a creative
   world, superflat is easiest (say `workshop`). `.\gradlew.bat runClient -PwithWorldEdit` adds WorldEdit for faster
   building inside the frame (3.1); the structure block below still saves the piece.
2. `/qa setpiece jig <mask>` builds the frame for a mask north of you and turns you to face it: walls three high
   (stone bricks; `/qa setpiece jig <mask> minecraft:deepslate_tiles` for others), glass on the cells that must stay
   walkable, and a structure block in the floor beside the frame, in Save mode, its box set to the piece's cells.
   The masks are the mask report's: `wall_1x1` to `wall_5x2` against a wall, `corner_1x1` and `corner_2x2`,
   `niche_1x1` to `niche_3x1`, `free_1x1` to `free_3x3`, and `built_niche_3x1`, a niche whose walls the piece brings
   (the hay niche); tab completion lists them.
3. Build the piece inside the box (what stands outside it is not saved; a piece lower than three blocks needs no
   change to the box), open the structure block and press **Save**. The game writes
   `$HOME\projects\realmforge-win\run\client\saves\<world>\generated\realmforge_qa\structure\set_piece\<mask>_<token>.nbt`,
   the token six random letters and digits that no other jig takes, in this world or another. Build with vanilla blocks only: the import and `rf gen` refuse other mods' blocks (Macaw's included, AGENTS.md rule 3). A
   piece keeps only decorative entities (item frames, paintings, armor stands, displays): a mob or a dropped item
   inside the box makes the import refuse it.
4. Import in WSL, in your checkout (the Windows clone has no Python): every new save of the world at once, each under
   its save's name, or one save under the id you choose:

   ```bash
   cd ~/projects/realmforge
   uv run rf set-pieces import --from-world /mnt/c/Users/<you>/projects/realmforge-win/run/client/saves/workshop
   uv run rf set-pieces import /mnt/c/Users/<you>/projects/realmforge-win/run/client/saves/workshop/generated/realmforge_qa/structure/set_piece/built_niche_3x1_k3j9z1.nbt --id hay_niche
   ```

   Reading the saves from `/mnt/c/` is fine; only builds stay on their own side. In WSL's own client the path is
   `run/client/saves/<world>`, and `--from-world <world>` alone finds it.
5. Fill in the `tags` of each drafted fit rule in `content/set_pieces/` (what the piece is: storage, crypt, shrine,
   ...), check its roles and weight, then `uv run rf gen`. `uv run rf rooms gallery` shows where the pieces fit, with
   a sample dressing (needs Vulkan, section 1).

## 4. Playing the pack on Windows (Prism Launcher + packwiz-installer)

The modpack lives in `pack/` as packwiz metadata. Prism downloads the mods itself with packwiz-installer on
every launch, so the instance always matches the repository.

1. Install [Prism Launcher](https://prismlauncher.org/) on Windows and sign in with your Microsoft account.
2. **Add Instance** → Vanilla **26.1.2**, name it `Realmforge`. Then **Edit** → **Version** → **Install Loader** →
   **NeoForge 26.1.2.116** (the exact version from `pack/pack.toml`). An instance from before the port (1.21.1)
   is best replaced by a new one: its old mod jars and configs do not fit 26.1.2.
3. Download `packwiz-installer-bootstrap.jar` from
   [packwiz-installer-bootstrap releases](https://github.com/packwiz/packwiz-installer-bootstrap/releases) and put
   it into the instance's game folder (**Folder** button → `minecraft`, called `.minecraft` in older instances).
4. **Edit** → **Settings** → **Custom commands** → enable, and set **Pre-launch command** to one of:
   - local, from your WSL checkout (start `cd pack && packwiz serve` in WSL first; WSL forwards `localhost` to
     Windows):
     `"$INST_JAVA" -jar packwiz-installer-bootstrap.jar http://localhost:8080/pack.toml`
   - from GitHub (what is on `master`):
     `"$INST_JAVA" -jar packwiz-installer-bootstrap.jar https://raw.githubusercontent.com/matejkadlec/realmforge/master/pack/pack.toml`
5. Launch. The installer window lists the mods it downloads. The pack has no optional mods at the moment.
6. Install our own mods into the instance (from WSL): the core mod and Better Key Binds, our client mod with secondary
   key binds ([ADR 0048](decisions/0048-better-key-binds-our-own-client-mod-independent-of-realmforge.md)). Put the
   instance's mods folder into `~/.gradle/gradle.properties` once:

   ```properties
   realmforge.prismModsDir=/mnt/c/Users/<windows-user>/AppData/Roaming/PrismLauncher/instances/Realmforge/minecraft/mods
   ```

   then run `./gradlew :mod:installToPrism :better-key-binds:installToPrism` after each change. Each builds its jar,
   removes its older jars (`realmforge-*.jar`, `better-key-binds-*.jar`) from that folder and copies the new one.
   Copying to `/mnt/c` is fine; only building there is slow. packwiz-installer leaves files it didn't install alone,
   so the jars survive pack updates. The QA mod is never installed into Prism.

   WorldEdit, for your own building only (3.1): `./gradlew :qa-mod:installWorldEditToPrism` copies the dev client's
   WorldEdit jar (`worldedit-mod-7.4.3.jar`) into the same folder and removes older `worldedit-*.jar` files there. It is
   not in the pack, so packwiz-installer leaves it alone like our jars (it deletes only the files its manifest lists,
   checked in packwiz-installer 0.5.14). Delete the jar from the folder to remove WorldEdit.
7. Shaders: put [Complementary Shaders](https://www.complementary.dev/shaders/) into the instance's
   `shaderpacks/` folder and enable it in Iris's video settings.

8. **Java** (RLM-479): **Edit** → **Settings** → **Java**. Prism can download a Java 25 runtime for the instance
   there. Enable **Memory** and set **Maximum memory allocation** to at least 6144 MiB, then enable **Java arguments**
   and paste:

   ```text
   -XX:+UseZGC
   ```

   Java's default collector, G1, makes Distant Horizons post "G1 Garbage collector detected. This can cause FPS
   stuttering" in chat on every join; with ZGC it stays quiet. ZGC wants more headroom above the memory the game
   uses than G1 (the pack boot test runs the whole pack's client in 4 GB, `tools/realmforge_tools/packboot.py`),
   hence the 6 GB. Checked on Temurin 25.0.4.1: `-XX:+UseZGC` is generational ZGC, the only mode since JDK 24; the
   old `-XX:+ZGenerational` only prints "Ignoring option ZGenerational; support was removed in 24.0", so leave it
   out. The dev client and dev server (`qa-mod/build.gradle`) and the pack boot test run on ZGC too; the GameTest
   server keeps the default. Players get the same advice in the
   [pack README](../pack/README.md#java-arguments).

## 5. Claude Code

`.claude/settings.json` (committed) registers a hook that validates content after every edit in `content/` or
`tools/`, and enables the MCP servers from `.mcp.json`. Personal settings go into `.claude/settings.local.json`
(gitignored). `AGENTS.md` (`CLAUDE.md` imports it) is the entry point for every agent session.

**Jira (Atlassian MCP).** The flow skills (`flow1`, `flow2`) and `finalize-pr` reach Jira (space Realmforge, key
`RLM`) through the `atlassian` server in `.mcp.json`, which runs the `mcp-remote` proxy. Install it once (needs
Node.js, for example through [nvm](https://github.com/nvm-sh/nvm)):

```bash
npm install -g mcp-remote@0.1.37
```

The first Claude Code session that starts the server opens Atlassian's login in the browser; the token is cached
in `~/.mcp-auth/`, so later sessions reuse it. `/mcp` in a Claude Code terminal shows whether the server is
connected. `.claude/settings.json` allows the Atlassian tools without a prompt, because the flows move and
comment on tickets on their own. Cloud sessions use the claude.ai Atlassian connector instead.

**Pictures.** Agents draw them in Python code with our library
[draw-with-python](https://github.com/matejkadlec/draw-with-python)
([ADR 0081](decisions/0081-pictures-are-drawn-in-code-with-draw-with-python.md), rule 14 of
[AGENTS.md](../AGENTS.md#rules)). `uv sync` installs it
with the other development dependencies, and `uv run rf art draw <script>` runs a script of `art/draw/`
([art/README.md](../art/README.md#texture-pipeline)). It needs no account, key or MCP server, and works in local and
cloud sessions alike.
The Retro Diffusion server that some machines still have is no longer used: `claude mcp remove --scope user
retro-diffusion` takes it out.

**Blockbench MCP server: approved 2026-10-12, not used** (Matěj, 2026-12-31, RLM-945;
[ADR 0093](decisions/0093-mob-models-and-animations-are-written-by-scripts-without-blockbench.md)). Nothing to install:
the mobs' models come from scripts ([art/README.md](../art/README.md#texture-pipeline), Mob models). A trial of
`jasonjgardner/blockbench-mcp-plugin` 1.11.1 in a cloud session (2026-12-31) found:

- it creates, checks and exports GeckoLib models and animations in the formats our pipeline reads;
- it works only on `.bbmodel` files and cannot open our `.geo.json` sources, and its export mirrors X;
- its renderer needs Node 23.6 and a GPU, which a cloud session lacks; the game's own screenshots
  (`REALMFORGE_QA_MOB_SHOTS`, [3.3](#33-in-wsl-quick-checks)) work there.

**ElevenLabs (sounds).** `uv run rf sound gen` calls the ElevenLabs API directly, not through an MCP server
([ADR 0079](decisions/0079-our-sounds-come-from-elevenlabs-through-its-api-and-ship-as-committed-mono-ogg.md),
[art/README.md](../art/README.md#sound-pipeline)). Its key comes from the environment variable
`ELEVENLABS_API_KEY`, set once per machine in the `env` block of the user-level Claude Code settings of the system
Claude Code runs on. For the WSL sessions that is Ubuntu's `~/.claude/settings.json`
(`\\wsl.localhost\Ubuntu\home\<user>\.claude\settings.json` from Windows), not the Windows user's:

```json
{
  "env": {
    "ELEVENLABS_API_KEY": "<your key>"
  }
}
```

Add the key next to the other top-level settings, never into the repository, a ticket or a chat; `rf sound credits`
checks that it works and prints the credits left and the reset date. Candidates go into the sound store,
`~/realmforge-sounds/` (or the folder `REALMFORGE_SOUND_STORE` names), outside every checkout, so they survive the
worktrees; the gallery opens from Windows at `\\wsl.localhost\Ubuntu\home\<user>\realmforge-sounds\gallery\index.html`.
The OGG conversion uses the ffmpeg build that `uv sync` installs with the `imageio-ffmpeg` package: no system ffmpeg
is needed. Generations spend the subscription's credits, and every request is refused when it would leave fewer than
`--reserve` (default 1,000); agents never buy credit, upgrade the plan or turn on usage-based billing. Cloud
sessions have no key, so sound generation runs in a local session.

**Gradle queue.** Agents running in several worktrees start their Gradle builds and GameTests through
`.claude/scripts/gradle-queue.sh <task>`, which waits while the machine is short of memory
([AI development flow](ai-development-flow.md#gradle-queue)).

### Cloud sessions

Cloud sessions (claude.ai/code, or a cloud session started from the desktop app) run in a fresh container with
Java 21, uv and Xvfb preinstalled; there is no SDKMAN and `JAVA_HOME` points at Java 21. Since the port to 26.1.2 the
build needs Java 25, and the warm-up's first Gradle run (below) downloads it for the daemon and the toolchains
through the foojay resolver: `api.foojay.io`, then the Temurin archive from `github.com`
(`adoptium/temurin25-binaries`) and `release-assets.githubusercontent.com`, about 140 MB into `~/.gradle/jdks/` in
some 20 seconds. The agent proxy allowed all three hosts when RLM-130 checked it (2026-10-13), and the build, the
GameTests and both pack boots ran on that Java. Should an environment refuse one, the warm-up log and
`curl -sS "$HTTPS_PROXY/__agentproxy/status"` name it; add it to the environment's network access. `rf ids vanilla`
and `rf pack-boot` need `JAVA_HOME` pointed at that Java 25:

```bash
JAVA_HOME=$(ls -d ~/.gradle/jdks/*25*/ | head -1) uv run rf pack-boot
```

The pack boot works there on both sides (the client under Xvfb). Some hosts stay refused without failing it: the mods'
update checks (`curseupdate.com`, `update.serilum.com`, `updates.blamejared.com`) and the NeoForge installer's mirror
list (`mirrors.neoforged.net`). The dedicated server fetches Mojang's public key without any proxy
(`Proxy.NO_PROXY`), which the container cannot resolve; the server's allowlist in `packboot.py` explains that line.

The room gallery (`uv run rf rooms gallery`, [tools/README](../tools/README.md#rooms)) needs Mesa's Vulkan software
driver, which the cloud image lacks: it has the Vulkan loader (`libvulkan1`) but no `/usr/share/vulkan/icd.d/`. The
session runs as root and installs the driver itself:

```bash
apt-get update && apt-get install -y mesa-vulkan-drivers
```

That took 11 seconds when RLM-141 checked it (2026-10-13): a 17.5 MB download from `archive.ubuntu.com` and
`security.ubuntu.com`, the default package manager hosts. The first gallery run then downloaded the client jar from
`piston-meta.mojang.com` and `piston-data.mojang.com`, which the agent proxy allowed, and rendered the three spike
rooms in about 7 seconds, the download included. The container is new in every session, so a session that renders
rooms installs the driver again. The warm-up leaves it out (98.5 MB on disk that most sessions never use); an
environment whose sessions render rooms often can run the same command in its setup script (environment settings).

`.claude/settings.json` runs `.claude/hooks/cloud-warmup.sh` at SessionStart: `--env` on every SessionStart, the
warm-up only at `startup` and `resume` (not after `/clear`, compaction or a fork, so it never starts mid-session
next to the agent's own Gradle runs). Both exit at once unless `CLAUDE_CODE_REMOTE` is `true`, so local sessions
are unaffected.

- **`cloud-warmup.sh --env`** (synchronous, milliseconds). The container resolves no hostnames itself; every
  download goes through Claude's HTTPS proxy. Its `NO_PROXY` still lists PyPI, so uv would skip the proxy and fail
  with `dns error`. The hook removes PyPI from `NO_PROXY` for the whole session (via `CLAUDE_ENV_FILE`). At
  `startup` and `resume` (the `source` in the hook input) it also tells Claude, as session context, when the
  warm-up below is about to run (the Maven Central mirror below is its other job): no finished warm-up for the current build inputs (`status` not `done`, a changed
  `stamp`, or no `build/mc-sources/`). A resumed session whose agent changed a build input, or whose last warm-up
  failed, then knows that a Gradle run is starting next to its own; with a matching stamp it prints nothing.
- **`cloud-warmup.sh`** (`"async": true`, never delays the session). In the background it runs `uv sync --locked`,
  then `./gradlew :mod:extractMinecraftSources classes`: the Gradle distribution, all dependencies, the NeoForm
  decompile/recompile, `build/mc-sources/` and a first compile. The Gradle daemon keeps running for the agent's
  first build. Measured in a fresh clone with an empty Gradle home (October 2026): the first `./gradlew build`
  takes about 5 minutes cold; the warm-up takes about 4 minutes in the background, and the first build after it
  about 45 seconds. With the Java 25 download (2026-10-13) the warm-up took 4.6 minutes, and the first build a
  minute, most of it the game assets its JUnit run downloads (435 MiB).
  - **Maven Central mirror (RLM-426).** Maven Central answers the agent proxy's shared IP with
    `429 Too Many Requests`, also behind the plugin portal (`plugins.gradle.org` redirects library downloads to
    `repo.maven.apache.org`): on 2026-10-29 a warm-up failed three times in a row on ModDevGradle's
    `com.google.code.gson:gson:2.10.1`. So `--env` (and the warm-up itself) writes a user-level Gradle init script,
    `~/.gradle/init.d/realmforge-central-mirror.gradle` (or under `GRADLE_USER_HOME`), outside the repository: it
    adds Google's mirror of Central, `https://maven-central.storage-download.googleapis.com/maven2/`, first to the
    plugin repositories and moves every repository that points at `repo.maven.apache.org` or `repo1.maven.org` to
    it. The mirror serves the same files; the agent proxy allows it. The repository's Gradle files stay as they
    are, so local sessions and CI resolve from Central as before. With the script, the same session's warm-up
    finished in 228 s. `tests/test_gradle_queue.sh` checks that a cloud session gets the script and a local one
    does not.
  - A repository may still answer a burst with `429 Too Many Requests` for a few minutes. After a 429 (or a
    502/503/504) the warm-up retries the Gradle step after 60 s and again after 120 s; any other failure ends it
    at once.
  - State in `.cache/warmup/` (gitignored): `status` (`running`, `done` or `failed`), `summary`, `log`, and
    `stamp`, a hash of the build inputs (`gradle.properties`, wrapper properties, `settings.gradle`, the
    `build.gradle` files, `uv.lock`, `pyproject.toml`, `.python-version`). On resume, the same stamp skips the
    warm-up.
  - When it ends, Claude Code passes the summary to Claude on the next turn. On failure the summary and the log
    name the hosts the agent proxy refused.
  - **`cloud-warmup.sh --wait [seconds]`** blocks until the warm-up has finished (default limit 540 s, exit code
    2 when it is still running, 1 when it failed or was interrupted). `.claude/scripts/gradle-queue.sh` polls it
    before every run and starts Gradle only once the warm-up is no longer running; agents run it themselves before
    any Gradle command outside the queue and after a resume (rule in `CLAUDE.md`).
- The environment's network access (environment settings → **Network access**) must allow the default package
  managers plus `downloads.gradle.org` and the Central mirror's `maven-central.storage-download.googleapis.com`;
  NeoForge and Mojang hosts were reachable without extra entries. A blocked host fails with `403` /
  `CONNECT tunnel failed`; `curl -sS "$HTTPS_PROXY/__agentproxy/status"` lists the recent denials.
- The environment's setup script (environment settings) provisions tools only. It runs before Claude Code launches
  and its result is cached for later sessions, but only when it finishes within about five minutes. The Gradle
  warm-up alone takes about four, plus any rate-limit retries, so the project warm-up stays in the hook.
