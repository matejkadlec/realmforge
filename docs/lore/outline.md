# Lore outline

> The background story of Realmforge and its realms (RLM-43), first written on 2026-10-13 from the
> [vision](../vision.md), the [realm design](../design/realms.md) (RLM-40), the
> [realm portal spec](../design/realm-portal.md) (RLM-41) with Matěj's portal decision of 2026-10-13 (RLM-128), and
> the reference-game research ([reference-games.md](../research/reference-games.md): WF-3, WF-7, WF-8, WF-9, RE-5,
> RE-18, RE-20). The story stays in the background: it gives quests, bosses and items a reason to exist. It explains
> the rules Matěj has decided and forces none he has not; where a line would, it waits under
> [What the lore leaves open](#what-the-lore-leaves-open). Matěj approved the first outline, its names and the style
> guide on 2026-10-13 (RLM-139, [Decisions](#decisions)). How texts use it: the [style guide](style.md); how to write
> new story and quests: the [practices](practices.md). Updated on 2026-10-16 with the v1 realm layout (RLM-188) and on
> 2026-10-20 with Asgard and Atlantis (RLM-245, RLM-265). Updated on 2026-12-28 with Matěj's decisions of RLM-763: the
> shut way down, the Lodge's story of the founder and one signet per realm (RLM-767, [Decisions](#decisions) item 12).
>
> **Updated on 2026-10-27 (RLM-464)** to agree with the two chapters Matěj approved,
> [chapter 1, The Ominous Tale](chapters/01-the-ominous-tale.md) (2026-10-24) and
> [chapter 2, The Weight of Stone](chapters/02-the-weight-of-stone.md) (2026-10-27, RLM-351), and with his decisions
> of 2026-10-22: the names of RLM-357 (the Ithari, Skyhearth for Asgard, Taveth for Odin, Deepholm for Atlantis,
> Elenyor, the Unforger for the First Wright, Netherius, the Worldburner and Hearthvale) and the "Decided so far" list
> of the Realmforge Story Outline doc, the working draft (draft 8) the chapters were written from. That draft as a
> whole still waits for Matěj's review, so this outline takes from it only what he decided and what the approved
> chapters tell. Where the two chapters say more than this outline, the chapters win. The design documents use the
> new names since RLM-465.
>
> **Stages:** chapters 1 and 2 are M2's, in two steps: v0.1.0, where both can be played from start to end, and v0.2.0,
> which adds what that needs least ([roadmap](../roadmap.md#m2-in-two-steps),
> [ADR 0086](../decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)).

## At a glance

- **Realmforge** is the world, and its name is its history: it was forged. At its edges lies the **Void**, not darkness
  but nothing at all, which unmakes what it touches. About 5,000 years ago the **Gatewrights**, the guild of makers of a
  long-lived people, the **Ithari**, stamped five **realms** into the Void around Overworld: stone, the twins sun and
  ice, the deep and the mire. They stand around Overworld like a sea wall against the Void: **the Wall**.
- **Seals and keepers:** each realm's first gate was shut for good. That gate is its **seal**, and an Ithari **keeper**
  (a Sealbound) is bound into it and holds it. Keepers should be relieved now and then, like a changing of the guard,
  but no relief has come since the war, 700 years ago: the council of Skyhearth shut the way down. The oldest keepers
  are tiring, and their seals crack.
- **The Chain of Seals,** which the Ithari call the road: the Ithari pass every gate, but the trials stand aside for
  them, so they never grow stronger. For someone who can, the Gatewrights left one **signet** in the Lodge's hall, and
  behind every seal a **guardian**, a trial that holds the **shards** of the next signets. Every signet opens only its
  own seal; there is no master signet. That is why the realms open one by one, in order.
- **The player** is a newcomer from Overworld whom the **Wayfarers' Lodge**, the Ithari's order of road-wardens, calls a
  **Wayfarer**. The road never changes the Ithari, but the player grows with every trial passed, and when they fall, the
  world pulls them home (chapter 1).
- **Maren Vell**, the Lodge's archivist, lives in **Skyhearth**, the Ithari's floating city, and reaches the
  player through **Skyhearth's Mirror** as **Maren's Image**.
- **The finale** waits on Unmade Isles: its final boss is **Elenyor, the Unforger**, whom history calls the First
  Gatewright, the Gatewrights' founder (Matěj, RLM-139, RLM-357). The player learns who he is only there.
- **Every realm has two peoples:** a friendly one to trade and quest with, and a hostile one to fight (WF-3), plus one
  element that shows on its mobs and drops (RE-5).
- **The tone is adventure, not dread:** an old, slightly mysterious world, told in ruins, inscriptions, murals and
  short quest texts (WF-7). No horror, no realm without light (RE-18).

## The world

### Realmforge and the Void

The Void is not darkness but nothing at all, and it unmakes what it touches (RLM-139). Four old worlds were never made
by anyone: **Overworld**, **Hearthvale**, **the Nether** and **the End**. Hearthvale was the Ithari's own world, the
Nether's guardian was its fire dragon, Netherius, and the End's holders were his brother, Enderius, and the beings of
the End. Of the four, Overworld was the most exposed to the Void, which ate deepest into its edge at **the breach**
(Matěj, 2026-10-22, the Story Outline's "Decided so far"; chapter 1).

To protect Overworld, the Ithari's guild of makers, the **Gatewrights**, made new realms that stand between it and the
Void, all around it (Matěj, 2026-10-22). A Gatewright raises a gate in Overworld, sets a signet into its sealstone and
opens it onto the Void. The signet presses its pattern into the Void like a ring into wax, and a realm takes shape
there, its people included (Matěj's idea; chapter 2 tells it on the seal chamber's murals). The first was the stone
signet, and the realm it made is Undervault. Each realm has one signet, and what glows in its seal's sealstone is only
that signet's mark, pressed into the stone when the realm was forged (Matěj, 2026-12-28, RLM-763). The Gatewrights
called their work, and the world it made, **Realmforge**.

### The Wall, the seals and the road

The five forged realms stand around Overworld like a sea wall against the Void: **the Wall** (chapter 1). Each realm's
first gate was shut behind a seal: that gate is its **seal**, with one side in the Lodge's great hall in Overworld and
one in the realm's seal chamber, where the keeper's face shows in the frame (chapters 1 and 2). Every realm is one gate
from Overworld, and a gate can only be raised there: the order of the realms comes from the signets and the level caps,
never from distance (Matěj, 2026-10-22).

| Lore | What it is in the game |
| --- | --- |
| A realm's **seal** opens only to its **signet**, and no signet opens more than one seal | the realm portal opens onto a realm when its signet is used on the sealstone ([realm portal](../design/realm-portal.md)); there is no master signet (RLM-395) |
| One **gate design** for every realm, raised only in Overworld | one portal frame of Gatewright Bricks, with the Gatewright Sealstone as its keystone (RLM-394, their names in the game too); a frame inside a realm opens only back to Overworld (RLM-188) |
| Each realm's **guardian** holds a **shard** for each seal it opens (two when twin realms follow): only the first signet was left whole, and every signet after it is bound by whoever earned it (chapter 2, RLM-767) | the main-path boss drops, at 100% on every kill, one material per realm it opens, two for the twins (RE-9, RLM-395) |
| A signet is forged around its shard, with an ore or gem of the realm before it and a little of the realm it opens | the next signet is crafted from that drop in the middle, 4 of the previous realm's ore or gem and 4 of the new realm's theme block; the twins' signets each take a different Undervault gem, 2 Rubies for the Sunwastes' and 2 Sapphires for the Everwinter's, with 2 Netherite Scraps and 4 theme blocks (RLM-395, RLM-432) |
| A traveler keeps their signet: a seal, or anyone who checks it, only needs to see it | no quest takes, cuts or sends a signet (RLM-395) |
| The seal knows a traveler by their deeds, not by the signet in their hand | per-player unlock through the realm's unlock quest; holding someone else's signet does not let a player through (RLM-128) |
| **Twin seals:** two realms were stamped as a pair, sun and ice, and the next seal needs both their shards | the twins Sunwastes and Everwinter share level cap 30, and the next signet needs both final bosses' drops (RLM-367) |
| **The binding:** the seals weigh the strength of everyone on the road and let a Wayfarer grow with each guardian beaten | the level caps, raised by each chapter's last quest (D2, RLM-188, RLM-367) |

### The keepers

A **keeper** is an Ithari bound into a seal, and every sealed realm has one: the Sealbound. A keeper gives his name to
the stone, which is why keepers' names are never spoken ("Our name was given to the stone, as is the custom",
chapter 2). In time every keeper is relieved: a new one comes from Skyhearth and takes his place, like a changing of the
guard (chapters 1 and 2), and the cracks in his seal are his tiredness made visible. It is the Wayfarers' duty to walk
the gates and check on the keepers (Matěj, 2026-10-22: keepers rotate, so no keeper "has failed"). Since the war neither
a relief nor a Wayfarer of the Ithari has come, because the way down from Skyhearth is shut
([The war](#the-war-700-years-ago)). Undervault's keeper is **the Stonebound**.

### The Gatewrights and the Ithari

- **The Ithari** are a long-lived people (thousands of years), not humans: the Gatewrights, the Wayfarers and
  Skyhearth's people are all Ithari (Matěj, 2026-10-22, RLM-357). Maren's Image shows one: taller than anyone the player
  knows, with a faint gold in her eyes (chapter 1).
- **The Gatewrights** are the Ithari's guild of makers ("wright" is an old word for a maker). Their works are
  everywhere: ruins, gate frames, vaults, catacombs, statues, murals, and inscriptions in a blocky script that the
  Lodge has slowly learned to read. They left the gate design, the signet craft, the guardians and their trials, the
  Hewn (stone servants), the hall of welcome before Undervault's keeper, and their writings, which are the lore's
  main carrier (WF-7).
- **The founder,** the First Gatewright, raised the first gate and set the stone signet into it (the seal chamber's
  murals, chapter 2). Every hall the Gatewrights built has his statue, a Gatewright holding a signet up to the light,
  and the keepers remember his visits: he asked what the Void looked like from their seal (chapter 2). His name is
  **Elenyor**, and in the finale he is **Elenyor, the Unforger** (Matěj, RLM-357).
- **The Wayfarers' Lodge** is the Ithari's old order of road-wardens, whose duty is to walk the gates and check on the
  keepers. Its great hall stands in Overworld over the breach, with the five seals' Overworld sides in a ring and the
  stone signet's vault behind them. Since the war its archive and its last Wayfarers live in Skyhearth (chapter 1).
- **Skyhearth** is the Ithari's city of white stone with gold between its bricks, the seat of their council. It floated
  above Hearthvale; since the war it floats above Overworld (Matěj, 2026-10-22), home to Hearthvale's refugees under
  their king, **Taveth** (chapter 2). Its platforms reach it from any realm (Matěj, 2026-10-22; RLM-302) ([The hub
  realm: Skyhearth](#the-hub-realm-skyhearth)).

### The war, 700 years ago

About 700 years ago, three old worlds were lost. The Nether was destroyed, and its gates with it (chapter 2). Netherius,
the Worldburner burned Hearthvale into **Ashfire** (RLM-357), and its refugees live in Skyhearth (chapter 2). The End
was reshaped into **Unmade Isles** (Matěj, 2026-10-22). When the war came, the Wayfarers went up to Skyhearth and left
behind the Overworld folk who had worked at the Lodge's hall, who were forced to stay, fight and hide: the illagers
(chapter 1).

**The way down is shut** (Matěj, 2026-12-28, RLM-763). After the war the council of Skyhearth shut the way down, and
since then nobody and nothing comes down: only the light of Skyhearth's Mirror gets through, and the raven that brought
the mirror, once. Maren knows that much. She does not know why the council still keeps the way shut, or why it sends the
keepers no relief, and she says so (chapter 1). It is the first sign that something is wrong in Skyhearth; Taveth's
secret answers it later.

**The official story** is what the Lodge tells of the founder, and Maren believes it (Matěj, 2026-12-28, RLM-763): he
fell a hero. The Void broke through the gates of the Nether, and he was lost closing them (chapter 2, at his statue).
She is wrong. The enemy she can name is Netherius, who burned Hearthvale (**Proposal**, RLM-767).

**The truth** is Matěj's decision of 2026-10-22 and stays hidden until the finale: the founder listened to the Void
until it took him over. He took Netherius, drew the Nether's fire out into an army, sent it into Hearthvale, and went to
unmake the End, where he got stuck part-way and cannot leave Unmade Isles. Taveth, Skyhearth's king, is secretly the
last of the Gatewright council; the player learns it on Unmade Isles. How the council caged the founder, and what Taveth
hides, are the Story Outline draft's, waiting for Matěj.

### Why now

The oldest keepers are tiring, and their seals crack, in the realms and in the Lodge's hall (chapter 1); no relief has
come down since the war, and Undervault's keeper has held his seal longest (chapter 2). The cracks shake Overworld too,
and old crypts split open (chapter 1); in the realms the tremors wake things such as the Hewn (chapter 2). Maren Vell
reads it plainly: someone has to walk the road again, clear each realm so that reliefs can follow, and pass each
guardian's trial for the next signet.

The road's first signet, the stone signet, waited in the vault of the Lodge's hall. The Illusioner, the illagers'
chief, stole it to reach the Gatewrights' storehouse, and when he tried to force the seal with it, it broke in his
hands. Every Illusioner carries a piece, the **Stone Signet Shard**; bound with diamonds and stone, it forges the
Signet of the Undervault again (Matěj, 2026-10-24, RLM-395; chapter 1). A lost signet comes from another Illusioner's
shard, or from the Lodge Merchant ([realm portal spec](../design/realm-portal.md#realm-signets)).

## The player

- **Role:** a newcomer from Overworld, capable and curious, whom the Lodge calls a **Wayfarer**. Not a chosen one: the
  seals accept anyone who passes their trials, and the road changes the player where it never changes the Ithari ("My
  people pass every gate, and the trials stand aside for us, so the road never changes us. You grow with every trial you
  pass", chapter 1). Texts never assume the player's race, class, gender or name ([style guide](style.md#the-player)).
- **The arc,** a prologue and one chapter per main realm (Matěj, 2026-10-22; how the game numbers them is RLM-466):
  1. **Overworld (chapter 1, The Ominous Tale, levels 1–10):** Maren's trial, the open crypts, the illagers, the
     Lodge's hall, the first gate and the Illusioner ([chapter 1](chapters/01-the-ominous-tale.md)).
  2. **Undervault (chapter 2, The Weight of Stone, levels 6–18):** the forge-stock, the Cairnfolk and the Hewn, the
     catacombs, the Stonebound and Astone, the Unbroken ([chapter 2](chapters/02-the-weight-of-stone.md)).
  3. **Skyhearth (from about level 15, a mandatory side quest, M3 or later):** the player rises to Skyhearth with
     the Skyhearth Medallion, meets Maren in person and Taveth, and is sent on to the twins.
  4. **The twins (chapters 3 and 4):** Sunwastes and Everwinter, under one level cap (RLM-367).
  5. **Deepholm, Quagmire and Ashfire (chapters 5 to 7):** Ashfire's final boss is Netherius, the Worldburner.
  6. **Unmade Isles (chapter 8, the last of v1):** the finale.
- **The finale (Matěj, RLM-139, RLM-357):** in the Void Cathedral on Unmade Isles the player faces Elenyor, the
  Unforger, the founder taken by the Void. How it ends, and whether the last seal is forged anew from the main
  path's signets as the [Void realm design](../design/realms.md#the-void-realm) proposes (Matěj decides it in
  RLM-164), wait for Matěj's review of the Story Outline draft. Play goes on after it: the realms, their dungeons and
  later the contracts stay.

## The realms

The realms of the [realm design](../design/realms.md), in the road's order. Realm names are the names players read,
approved by Matěj (RLM-139, RLM-188, RLM-357), and the design documents use them (RLM-465). A realm's name has no
article as a name, a label or a title (Matěj, 2026-10-15); a sentence that refers to the realm takes "the" almost
everywhere, the Overworld too (Matěj, 2026-10-31, RLM-337). Where a player first meets one, it carries a plain
subtitle with its element, such as "Undervault — Stone Realm" ([style guide](style.md#text-types)). Colours are the
portal colours of the [realm portal spec](../design/realm-portal.md).

| Realm (design) | Name | Story chapter (levels) | Element | Friendly people | Hostile people | Guardian |
| --- | --- | --- | --- | --- | --- | --- |
| Overworld | Overworld | 1 (1–10) | home | the villagers | the illagers and the wild's monsters (vanilla) | none: no seal; the chapter's last boss is Illusioner, the Ominous Chief |
| Stone realm | Undervault | 2 (6–18) | earth and stone | the Cairnfolk | the Hewn | Astone, the Unbroken |
| Desert realm | Sunwastes | 3 (16–24) | sun and sand | the Wellkeepers | the Gilded | a great sphinx (twin seal) |
| Tundra realm | Everwinter | 4 (20–30) | frost | the Kettlefolk | the Thawed | the Ice Queen, whose name is open (twin seal) |
| Hub realm | Skyhearth | none (from about 15) | the Ithari's floating city | Hearthvale's refugees, under their king Taveth | none | none: no seal |
| Water realm | Deepholm | 5 (26–40) | the deep | open | open | open |
| Swamp realm | Quagmire | 6 (36–44) | the mire, slime | open | the slimes | open |
| Fire realm | Ashfire | 7 (40–52) | fire | the Emberwrights | Netherius's army of Nether beings | its final boss, Netherius, the Worldburner (RLM-357), is no guardian: he was the Nether's guardian (Matěj, 2026-10-22) |
| Void realm | Unmade Isles | 8 (48–60) | void | the Chainkeepers | the Unforged | Elenyor, the Unforger (finale) |

Each paragraph below gives the realm's history, its peoples and its threat; the dungeons, mobs and materials it
names are the realm design's.

### Overworld

The heart of the world and the hub: every gate opens into it, and a gate can only be raised here. It is the player's
home and has no seal and no signet. The Lodge's great hall stands over the breach, with the five seals' Overworld sides
in a ring, and long-abandoned Wayfarer outposts dot the land. Its danger is the ordinary wild (night monsters, crypts
the cracks broke open) and the **illagers**: the Overworld folk the Wayfarers left behind in the war, bitter for 700
years, who now claim the gates and are bad on their own, serving nobody (Matěj, 2026-10-22). Their chief, Illusioner,
the Ominous Chief, stole the stone signet. [Chapter 1](chapters/01-the-ominous-tale.md) tells it. In v0.1.0 the
Lodge is a voice in the quest book; v0.2.0 brings the Lodge's hall, a unique structure (RLM-393, RLM-726), and Maren's
Image in Skyhearth's Mirror (RLM-738).

### The stone realm: Undervault

The first realm the Gatewrights forged, stamped by the stone signet: one giant cave of stone, with stone above and
below, its people included. They kept their forge-stock in it for every realm after and buried their dead in it,
and called it their vault. Glowstone glitters in its ceiling, and crystals in the catacombs once steered light from
hall to hall (the light-beam puzzles). The forge-stock is ancient debris, sunk below the walkable floor and fused
there over an age: metal born in fire, carried in from the Nether long before the war, and the last netherite in
Realmforge since the Nether was destroyed. Where the stone signet pressed hardest into the Void, the stone set into
gems, ruby, sapphire and topaz, which the Cairnfolk call the signet's marks.

- **The Cairnfolk** were forged with the realm and awaken with the stone. Their sole purpose is to mine it, as the
  Gatewrights forged them to. They are a sturdy, cheerful mining folk who have never seen the sky (it upsets them),
  and they are amazed that anyone comes from above. Each Cairnfolk house has a **Keykeeper**, a generated Cairnfolk
  with a random name who trades ore for the catacomb key (RLM-448, M4).
- **The Hewn** are the Gatewrights' stone servants, carved to guard their storehouse and their catacombs. They stood
  still for ages, until the tremors from the cracking seal woke them; with nobody left to give orders, they keep
  everyone out. **Hewn Sentinels**, each carved around a gem heart, hold the doors with stone fists, and **Hewn
  Chanters** form stones out of thin air and throw them. The Gatewrights carved hounds as well, to run down what the
  slow Sentinels could not catch. The **Hewn Hounds** still hunt the vault's roads in packs. In the **Hewn's Mine**,
  **Hewn Miners** still dig the forge-stock and **Hewn Overseers** guard it: anyone who takes the Gatewrights' ore is a
  thief to them.
- **Rubble Slimes** serve nobody and were carved by nobody: loose chunks of the realm's living rock that hop through
  the cave and break into smaller ones (RLM-350).
- **Boulder Lurkers:** not all of the realm's stone was carved. Some of it lives by itself and is older than the Hewn:
  the Boulder Lurkers lie among the rocks like rocks until something walks by (RLM-936).
- **Halcyar, the Dust-Crowned** and his six **Plinth Knights** stand in a hall of welcome of Skyhearth's white and
  gold stone, built for whoever would one day come for the keeper's trial; nobody came, not in thousands of years.
- **The keeper, the Stonebound,** is bound into the stone seal at the end of the stone arena: terse, formal, speaking
  as "we", and asking for a relief. He gives the means to call the trial to the altar.
- **The guardian, Astone, the Unbroken,** is a colossus of living stone who rises out of the arena: a trial, not a
  villain. She is she/her, and in the story she falls once and for all, into rubble that lies still (Matěj, 2026-10-27).
  The Gatewrights sealed inside her the shards of the next two signets, the Sun Signet Shard and the Ice Signet Shard,
  and not whole signets, because every signet after the first is bound by whoever earned it (RLM-767); in the rubble
  lies her heart, the Stone Heart, which opens the way to Skyhearth.
- **Others:** the Golem Works, a works of metal servants whose makers stay unknown in chapter 2, and Rubia, living
  rock of ruby and stone who guards the deepest ruby seams in the Cairnfolk's old hold (optional, RLM-253).
- **Lore carriers:** inscriptions on catacomb sarcophagi (the lore riddles of the realm design), the seal chamber's
  murals of the First Forging, the Stonebound's words, and the Keykeepers' lines. Chapter 2 tells it
  ([chapter 2](chapters/02-the-weight-of-stone.md)).

### The desert realm: Sunwastes

The sun realm, one of the twins: the Gatewrights stamped it and Everwinter as a matched pair, sun and ice. Its
people, the Sun Court, built pyramids and a great sphinx as vaults for their treasures, and buried their own forges
under the sand when the seal closed.

- **The Wellkeepers** live in the big oases and in the few towns not yet empty. They know the dunes, guard the
  water and trade with anyone who respects it.
- **The Gilded** are the Sun Court's servants, who covered themselves in gold to outlast the sealing. They did,
  after a fashion: sand-dry and gold-masked, they still guard the pyramids and raid the oases for what they think is
  theirs.
- **The guardian** is a great sphinx in its own dungeon, which holds one of the two shards the next seal needs.
  Its trial is the realm's riddles as much as its claws.

### The tundra realm: Everwinter

The frost realm, the other twin, stamped to hold something still, and it held: ships froze in the lakes mid-voyage
and a sea-raiding people slept under the ice for an age.

- **The Kettlefolk** live in stilt villages around the hot springs, fishing through the ice. They are warm, nosy
  and generous, and they know which lakes hum at night.
- **The Thawed** are the raiders under the ice, waking as the seal thins. They are not dead, only very late, and
  they want their fortress, their ships and their sea back. Their nordic fortress and their frozen shipwrecks are
  the realm's dungeons.
- **The guardian** is the Ice Queen in the ice castle, who holds the other shard that seal needs ("{name}, the Ice
  Queen"; her name is open, RLM-357). The two shards together forge the Signet of Deepholm.

### The hub realm: Skyhearth

The Ithari's city of white stone with gold between its bricks, the seat of their council, which floated above Hearthvale
until the war and now floats above Overworld (Matěj, 2026-10-22). It has no seal, no guardian and no trial. Its people
are Hearthvale's refugees under their king, **Taveth**, the name the refugees gave him; the Lodge's archive and its last
Wayfarers live there, Maren Vell among them. Unique NPCs live only here (Matěj, 2026-10-15): Edric, the Explorer, who
remembers the green land and the dragon in the fire, Bonnie, the Jeweler, and, once the player opens the way, Torva
Flintmark. Its people know the realms beyond Undervault and send the player on into them from about level 15, and it is
the centre of the game: its stories, quests, trades and friendships run through every later chapter (Matěj, 2026-10-17).
Nothing there can be built or broken.

Skyhearth admits from below only those who carry a guardian's heart: a Wayfarer crafts the Skyhearth Medallion from
the Stone Heart and the three Undervault gems, builds the platform, stands in its middle and rises (chapter 2, M3 or
later; RLM-245, RLM-302). The council hall holds the law of relief, carved into its wall, and a map of the Wall whose
stops light up as the player opens them. Maren's archive holds the founder's old letters ("The Void is not empty. It
is patient."). Its history and people are written with the realm
([realm design](../design/realms.md#the-hub-realm)).

### The water realm: Deepholm

The ocean realm, the fourth of the Forging ("the Deep One", chapter 1): sand hills, coral reefs and the wrecks of
ships on its floor, water reaching nearly to the sky, and nothing above it but an empty surface. A city lies on the
seabed. Its peoples and guardian are written with its chapter
([realm design](../design/realms.md#the-water-realm)).

### The swamp realm: Quagmire

The mire, the last realm of the Forging ("The Mire, which nobody liked", chapter 1): a sunken, steaming realm of
slime of many kinds, in swamps and in banks of slime. Its peoples and guardian are written with its chapter.

### The fire realm: Ashfire

Hearthvale, the Ithari's own old world of green plains, rivers and mountains, until Netherius, the Worldburner burned
it 700 years ago (Matěj, 2026-10-22, RLM-357). Now its plains are black and red stone under burnt trees, with lava
lakes and volcanoes, and it comes deliberately late on the road: what burns here is too strong for a newcomer. It is
not the Nether, though its burner was the Nether's dragon. ("Nothing in it is" the Nether's, Matěj said on 2026-10-16,
before Netherius's army of Nether beings came into the story on 2026-10-22.)

- **The Emberwrights** are its friendly people (RLM-139); who they are now that Ashfire is Hearthvale is written
  with the chapter.
- **Netherius's army** of Nether beings (Matěj, 2026-10-22); its kinds are written with the chapter.
- **The final boss** is **Netherius, the Worldburner** (RLM-357), a fire dragon who fights on the ground (vision).
  He was the Nether's guardian, not Ashfire's (Matěj, 2026-10-22). His story is written with the chapter.

### The Void realm: Unmade Isles

The End, half unforged by the founder in the war (Matěj, 2026-10-22): islands drifting over the Void, bound together
with great chains and bridges, with dark stone gates and a cathedral on the farthest island. The Void here is not
dark: it glows violet, under a pale moon, and the isles' purple stone, dark wood and crystals catch that light
(RE-18). Where the Void touches forged stone a green ore grows, malachite, the one thing the Void seems unable to
unmake.

- **The Chainkeepers** are the last order on the islands, each keeping one link of the great chains from a link-house
  where a chain is anchored. They are solemn, few and very glad to see anyone. They say the chains catch whoever falls,
  and the Void gives them back (the realm design's fall rule).
- **The Unforged** are things of the Void: half-made shapes that copy what they see of the realms and get it slightly
  wrong. Each copies a people of an earlier realm, a Hewn or a Gilded, with one detail out of place (RLM-139, the realm
  design). Where they strike, the Void unmakes a little of what a Wayfarer wears, unless it is malachite. They are
  strange rather than gruesome.
- **Enderius, the Worldender,** Netherius's brother and the End's dragon, still serves the founder there as a boss
  (about level 57, RLM-357).
- **The final boss** is Elenyor, the Unforger, in the Void Cathedral ([The player](#the-player)).
- The [realm design](../design/realms.md#the-void-realm) designs this realm (RLM-95); Matěj's approval of that design
  is RLM-164.

### Further realms

The road can grow beyond v1 with the [candidate realms](../design/realms.md#candidate-realms). The dense forest is
dropped (Matěj, RLM-188); the underwater realm, dropped then too, became Deepholm (Matěj, 2026-10-19, RLM-265), and
the sky islands' celestial palace became the hub, now Skyhearth.

A new realm fits the road when it has: one element (RE-5) and a look of its own (RE-20); a friendly and a hostile
people; a guardian holding the shards of the seals after it; and a reason it exists in the story.

## Factions and recurring characters

### Factions

| Faction | Where | Stance | Gives quests about |
| --- | --- | --- | --- |
| The Wayfarers' Lodge | Skyhearth, its hall in Overworld, and with the player through Skyhearth's Mirror | friendly | the main road, Gatewright lore, exploration; later contracts and guild ranks (M7) |
| Skyhearth's people | Skyhearth | friendly | the realms beyond Undervault, trades, friendships |
| The illagers | Overworld's ruins, outposts, forts and towers | hostile | - |
| The Cairnfolk | Undervault's houses and mines | friendly | ore, mining, the catacomb key, repeatable trades |
| The Hewn | Undervault's catacombs, halls and mine | hostile | - |
| The Wellkeepers | the oases and towns of Sunwastes | friendly | water, the dunes, the Gilded's raids |
| The Gilded | the pyramids of Sunwastes | hostile | - |
| The Kettlefolk | the hot-spring villages of Everwinter | friendly | fishing, the frozen lakes, the shipwrecks |
| The Thawed | the fortress and ships of Everwinter | hostile | - |
| The Emberwrights | Ashfire | friendly | crafting, Netherius |
| Netherius's army | Ashfire | hostile | - |
| The Chainkeepers | the islands of Unmade Isles | friendly | the chains, the Cathedral |
| The Unforged | Unmade Isles and the Void | hostile | - |
| The keepers (Sealbound) | one in every sealed realm's seal chamber | friendly | the guardian's trial, their relief |

The friendly peoples are the realms' quest-givers, traders and, once villages are reworked, their villagers. Outside
Skyhearth, NPCs are generated with random names and a role, like the Cairnfolk Keykeepers (RLM-448). A faction that
gives repeatable trades (the Cairnfolk taking ore) is also a natural home for the repeatable quests of a chapter.

### Recurring characters

- **Maren Vell**, Ithari archivist of the Wayfarers' Lodge in Skyhearth: the player's mentor and the voice of the
  quest journal. Scholarly, kind, a little dry; she reads Gatewright script better than anyone alive and had never
  seen Undervault ("It's bigger than the books"). She reaches the player as **Maren's Image**, taller than anyone
  the player knows, a little see-through, with a faint gold in her eyes, through **Skyhearth's Mirror**, which a
  Skyhearth raven brings in chapter 1. The player meets her in person in Skyhearth.
- **The Stonebound**, Undervault's keeper: bound into the stone seal, his face in its frame; slow to speak, formal,
  and always "we". Every sealed realm has a keeper like him, so the player meets the same kind of figure before each
  guardian.
- **Taveth**, Skyhearth's king, known by the name the refugees gave him, and secretly the last of the Gatewright
  council (revealed on Unmade Isles, Matěj, 2026-10-22).
- **Torva Flintmark**, the first Cairnfolk to see a sky: blunt and cheerful, she came up to Skyhearth after the
  player opened the way, and sells the late-game dungeon keys there (RLM-181). She is not in Undervault: generated
  Keykeepers carry the keys there (RLM-448).
- **Edric, the Explorer** and **Bonnie, the Jeweler**, of Skyhearth (RLM-244, RLM-248, RLM-357).
- **Illusioner, the Ominous Chief**, chief of the illagers, who stole and broke the stone signet (chapter 1).
- **Elenyor, the Unforger**, the First Gatewright: heard throughout the road in the inscriptions and letters he left,
  seen in his statues, met only at the end.

<a id="chapters-1-and-2-for-q2"></a>

## Chapters 1 and 2

M2 builds chapters 1 and 2, and Q2 their quests (RLM-38). Their full texts are the approved chapters,
each part with its story and its **In the game** notes: [chapter 1, The Ominous Tale](chapters/01-the-ominous-tale.md)
and [chapter 2, The Weight of Stone](chapters/02-the-weight-of-stone.md). Each chapter's last quest grants its chapter
advancement and raises the level cap. The quest book tells a short version of each, with Maren's lines
as quest text. In v0.1.0 it also tells the parts that are not in the game yet (each chapter's "In v0.1.0" part), and
v0.2.0 adds those parts. The full texts come with v0.2.0 too, as the story
pages of [the Journal](../design/journal.md) (RLM-1037; Matěj, 2027-01-02).

Players read a chapter's title with its level range and without a number, "The Ominous Tale (Lv. 1 - 10)" and "The
Weight of Stone (Lv. 6 - 18)" ([style guide](style.md#text-types), RLM-334).

**Chapter 1, The Ominous Tale** (Overworld, levels 1–10), its main path:

| Part | Story | Main quests |
| --- | --- | --- |
| 1. A Letter From the Sky | a Skyhearth raven brings Maren's letter and Skyhearth's Mirror; Maren's trial; why it has to be someone from Overworld, and why nobody comes down from Skyhearth | the raven, Maren's Trial (RLM-397), "The More You Know" |
| 2. The Open Crypts | the cracks split old crypts open; the Wayfarer's Compass; the evoker paid in Gatewright brick, whose dead kept the villages busy while the ruins were stripped | the crypt quests (RLM-320), the Tower of the Undead, the Illager Hideout, the Monster Maze |
| 3. The Raiders | the illagers' history; raids; the Bastille freed | a pillager outpost, the raids, the Illager Fort, the Bastille (RLM-398) |
| 4. The Hall Over the Breach | the five cracked seals; the empty vault; Maren's memory | the Lodge's hall (RLM-393, RLM-408) |
| 5. The Gate | the first gate a Wayfarer has raised in an age, dark without a signet | gather, craft and raise the gate (RLM-394) |
| 6. The Ominous Chief | the Illusioner's tower and his own dark gate | Illusioner, the Ominous Chief (RLM-321) |
| 7. The Signet of the Undervault | the Stone Signet Shard forges the Signet of the Undervault; the gate lights | the signet (RLM-395, RLM-406); the chapter's end |

**Chapter 2, The Weight of Stone** (Undervault, levels 6–18), its main quests as the text numbers them:

| # | Quest | Step | Story |
| --- | --- | --- | --- |
| 1 | Enter the Undervault | v0.1.0 | first arrival; "Undervault — Stone Realm" |
| 2 | Why the Wayfarer Goes Down | v0.1.0 (text), v0.2.0 (scene) | the keeper has had no relief since the war; clear his halls, reach him, pass the trial |
| 3 | The Gatewrights' Forge-Stock | v0.1.0 | 4 Ancient Debris, the last netherite in Realmforge; a smithing template |
| 4 | Tools of the Undervault | v0.1.0 | a Netherite Pickaxe ("Hella tough"), with two optional netherite side quests |
| 5 | Overcome the Obedient | v0.1.0 | 10 Hewn Sentinels and 10 Hewn Chanters; the Cairnfolk and the tremors in the text |
| 6 | Find the Hewn's Mine | v0.2.0 | the mine (RLM-429) |
| 7 | The Overseers' Watch | v0.2.0 | 3 Hewn Overseers |
| 8 | The Golem Works | v0.1.0 | the Abandoned Factory's 7-wave trial |
| 9 | Ore for the Cairnfolk | v0.1.0 | 16 Emeralds and 8 Ancient Debris for the catacomb key; the Keykeeper on the thief |
| 10 | The Signet's Marks | v0.1.0 | one ore of each gem (RLM-433) |
| 11 | The Catacombs | v0.1.0 | the treasury and the arena key; the founder's statues and the Lodge's story of how he fell |
| 12 | Halcyar's Chamber | v0.2.0 | Halcyar, the Dust-Crowned and the Plinth Knights (RLM-451) |
| 13 | The Stonebound | v0.1.0 | the seal chamber, its murals and the keeper's request for a relief |
| 14 | Astone, the Unbroken | v0.1.0 | the guardian's trial; the Stone Heart and the two twin shards |
| 15 | Home With the Shards | v0.1.0 | Maren reads the shards (sun and ice) and invites the player to Skyhearth; cap 30 (20 until chapter 3 exists, RLM-773) |
| - | Rise to Skyhearth | M3 or later | the Skyhearth Medallion, the platform, Maren, Taveth and Torva |

- **Optional quests:** chapter 1's undead and illager structures, and chapter 2's Rubia (M3 or later), the Deep Crypt
  and the netherite side quests, as each chapter lists them.
- **Before the way in:** RLM-224's optional "Prepare" quest (recommended gear and items) stands between the chapters,
  until Overworld's final boss takes that place in a later milestone (Matěj, 2026-10-16).
- **Lost pages:** Gatewright inscriptions found along the way can be click-to-read quests that teach one system
  each (PR-2, PR-11), in the founder's voice.

## How the lore explains decided rules

Decided rules that a line of lore makes feel natural. Texts may use these lines; none of them changes a rule.

| Rule (source) | Lore |
| --- | --- |
| Respawn always at the bed in Overworld or at world spawn, never in a realm (RLM-128) | the pull of home: wherever the player falls, the world pulls them home to Overworld ("when one of you falls, the world pulls you home", chapter 1) |
| Keep inventory on death (vision) | the pull of home brings back what the traveler carried, too |
| "Return to last death" scroll (RLM-128) | a scroll that follows the thread the traveler's spirit left on the way home |
| Level cap per chapter, its last level, raised when the chapter is done (D2, RLM-188, RLM-367) | the binding: the seals weigh the strength of everyone on the road, so nobody could grow strong enough to break one by force, and they let a Wayfarer grow once a chapter's trials are passed (both twins' guardians for the twins' shared cap): "The bond on your strength loosens. The seals have weighed you, and they let you grow." |
| Signets are never used up; one signet opens any number of portals (RLM-128) | a seal asks for its signet every time and never takes it: a signet is shown, not paid |
| Unlocks are per player: without their own unlock, a player can neither open nor switch a portal to that realm with its signet, nor pass through an open one (RLM-128) | the seal knows a traveler by their deeds; the Illusioner held the stone signet for months and never got through |
| Portals link like the Nether's, with scaled coordinates, so arrivals stay near a realm's origin (RLM-128) | none needed: texts never explain where a portal leads inside a realm |
| Every entity travels through a realm portal, a player only with the realm's unlock, and a mount or vehicle carrying a player without it stays out; other ways into a realm carry only players (Matěj, 2026-10-20, RLM-154, replacing RLM-128's "only players, for now") | the seals weigh only travelers; beasts, stones and driftwood pass a gate unjudged, but only a traveler the seal knows finds another road into a realm |
| A frame inside a realm opens only back to Overworld, and no portal links two realms (RLM-188) | every gate opens into Overworld, and a gate can only be raised there (Matěj, 2026-10-22) |
| The next signet is crafted from the current realm (RE-9), around a shard its final boss drops on every kill (RLM-395) | the guardian holds the shards of the seals after it, and gives them up every time its trial is passed |
| A dungeon boss returns in every new instance (RLM-35) | none needed: once a boss is defeated in the story, it stays defeated, and the game's repeats need no story reason ([practices](practices.md)) |
| No flying bosses (vision) | every dragon in Realmforge fights on the ground; the reason is written with Netherius's chapter |
| Every realm has its own light (RE-18) | the Gatewrights forged light into every realm they made, and the Void glows violet on Unmade Isles |
| No Nether or End in the game (ADR 0025) | both were lost in the war: the Nether destroyed with its gates, the End reshaped into Unmade Isles; netherite comes from Undervault's forge-stock, and the Ancient merchants still sell the Nether's stone (chapter 2, RLM-241) |

## What the lore leaves open

The outline forces none of these; each is decided elsewhere, and the lore follows whatever is decided:

- **The rest of the story.** The Realmforge Story Outline doc (draft 8) holds the full story: how the council caged
  the founder, Taveth's secret and why he keeps it, chapters 3 to 8 and the finale, with the ending Matěj likes
  (Maren takes the post). It waits for his review; this outline takes in each part as he approves it.
- **The player's way back down from Skyhearth.** The way down is shut to the Ithari since the war (RLM-763); why the
  player can still go down is written with Skyhearth's part of the story.
- **The Lodge's hall** is one unique structure per world in v0.2.0, which Matěj builds (RLM-393, RLM-726); a Lodge
  house in a village may still come with the M4 village overhaul (RLM-139).
- **Friendly NPCs in v0.1.0.** There are none that talk (Matěj, 2026-10-15), and chapters 1 and 2 work without them:
  the quest book speaks.
- **Deepholm and Quagmire.** Their lines above give each a reason to exist; their peoples, guardians and history are
  written with their chapters.
- **Boss mechanics, mob and item names** (W3, W5, A1). The outline gives the bosses and peoples an identity; the
  tasks that build them name and shape them, within the [style guide](style.md#names).
- **The Void realm's gameplay** ([realm design](../design/realms.md#the-void-realm), RLM-95, waiting for Matěj in
  RLM-164): the last seal forged from the main-path signets, malachite gear (the lore says the Void cannot unmake
  malachite, which the proposed set bonus follows) and the fall rule. If he changes one, the lines that tell it
  change with it.

## Decisions

Matěj's answers of 2026-10-13 and 2026-10-14 (RLM-139), and the decisions since, which this version records:

1. **The outline is approved:** the Gatewrights made the realms against the Void; signets open seals; each guardian
   is a trial that holds the shards of the seals after it; the Wayfarers' Lodge sends the player along the road. The
   [style guide](style.md) is approved too.
2. **The names are approved as proposed:** Realmforge, the Gatewrights, the Chain of Seals, the Wayfarers' Lodge,
   Maren Vell, Torva Flintmark, the Cairnfolk, the Hewn, the Unbroken, the Scribe in the Stone and the other
   peoples in the tables (the Scribe became the Stonebound, and the Unbroken Astone, the Unbroken: item 10).
   - **Realm names:** Undervault, Sunwastes, Rimefields, Forgefire and Brink; Overworld stays Overworld (three were
     renamed on 2026-10-15, item 7). Where a player first meets a realm's name (the guide, the arrival title), it
     carries a plain subtitle with its element, such as "Undervault — Stone Realm"; the signet's tooltip dropped it
     on 2026-10-20 and has one line, "Does not consume on use" (RLM-154). The
     [realm design](../design/realms.md) uses these names.
   - **"Maren Vell" stays** (2026-10-14). Said aloud it is "Ma-ren Vell", not Marvel's "Mar-Vell", and "Vell"
     echoes vellum, which suits an archivist.
3. **The finale:** the founder, hollowed out by the Void, is the final antagonist in the Void Cathedral, so the Void
   realm is on the main path (his name and title since 2026-10-22: item 9). Forging the last seal from every
   main-path signet is a gameplay idea for the Void realm design:
   [RLM-95 proposes it](../design/realms.md#the-void-realm), and Matěj decides it in RLM-164. Side realms stay
   optional, so their signets are never part of it.
4. **The level cap lore is used:** texts may say that the seals bind strength and that the bond loosens once every
   trial of a chapter is passed. The rule itself is unchanged.
5. **The Lodge is a voice in the quest book in v0.1.0;** a Lodge house in a village may come with the M4 village
   overhaul.
6. **No Czech texts, ever:** the game is English only ([vision](../vision.md)), so the style guide has no rules for
   other languages.
7. **The v1 realm layout** (Matěj, 2026-10-14 to 2026-10-16, RLM-188):
   - **renames:** the Rimefields became **Everwinter**, the Forgefire **Ashfire**, and the Brink **Unmade Isles**;
   - **no article:** a realm name never takes "the": Overworld, Undervault, Sunwastes, Everwinter, Olympus,
     Prestoria, Quagmire, Ashfire, Unmade Isles;
   - **new realms:** Olympus (the hub, from level 30), Prestoria (prehistoric) and Quagmire (swamp); the forest and
     underwater realms are dropped;
   - **chapters:** a realm is a chapter and the twins share one, so chapter 1 is Overworld (levels 1–10), chapter 2
     Undervault (6–18), and so on to chapter 7, Unmade Isles (48–60). M2 builds chapters 1 and 2 (the story's eight
     chapters since 2026-10-22, item 9, which the game follows since 2026-10-30, item 11, RLM-466);
   - **Ashfire is not the Nether** and is not inspired by it (2026-10-16).
8. **Two later renames and the article in sentences:**
   - **Olympus became Asgard** (Matěj, 2026-10-17, RLM-245), whose king is **Odin**. It opens from about level 15,
     through the Asgard Medallion (named on 2026-10-20, RLM-302), and is the centre of the game, with quests into the
     twins and every later realm (now Skyhearth, Taveth and the Skyhearth Medallion: item 9);
   - **Prestoria became Atlantis** (Matěj, 2026-10-19, RLM-265), a water realm in the same chapter 4 band. The
     prehistoric theme left with it, and the underwater realm RLM-188 dropped came back (now Deepholm: item 9);
   - **the article in sentences** (Matěj, 2026-10-19, RLM-265): a realm's name still has no article, but a sentence
     that refers to the realm takes "the" where it reads naturally, as with the Nether ("Enter the Nether"), and
     every realm's entry quest is titled "Enter the {realm}" ([style guide](style.md#text-types)).
9. **The world of the Story Outline** (Matěj, 2026-10-22, RLM-357 and the Story Outline doc's "Decided so far"):
   - **names:** the race of the Gatewrights and the Wayfarers is the **Ithari**; Asgard became **Skyhearth**, Odin
     **Taveth** and Atlantis **Deepholm**, to drop borrowed mythology; the sphinx stays. The final boss is
     **Elenyor, the Unforger**, historically **the First Gatewright**, which replaces "the First Wright"; Ashfire's
     final boss is **Netherius, the Worldburner**, and his brother **Enderius, the Worldender** is a boss on Unmade
     Isles; Everwinter's is "{name}, the Ice Queen"; Ashfire was **Hearthvale** before Netherius burned it; NPCs and
     bosses are written "Name, the Title" (Edric, the Explorer; Bonnie, the Jeweler);
   - **the world:** the Gatewrights stamp a realm by setting its signet into a gate opened onto the Void; the five
     forged realms stand around Overworld; every realm is one gate from Overworld; keepers are relieved like a
     changing of the guard; Hearthvale became Ashfire and the End Unmade Isles; Skyhearth floated above Hearthvale
     and moved over Overworld, and its platforms reach it from any realm; Maren lives in Skyhearth;
   - **the founder's arc:** first good, then taken by the Void; he destroyed the Nether, went to unmake the End and
     is stuck on Unmade Isles. Taveth is the last of the Gatewright council, hidden until Unmade Isles; the illagers
     are bad on their own and serve nobody;
   - **the structure:** a prologue, then one chapter per main realm, eight in all, with Skyhearth as a mandatory side
     quest from level 15; the twins share level cap 30 (RLM-367).
10. **Chapters 1 and 2** (Matěj, 2026-10-23 to 2026-10-27, RLM-351):
    - **approved:** [chapter 1](chapters/01-the-ominous-tale.md) on 2026-10-24 and
      [chapter 2](chapters/02-the-weight-of-stone.md) on 2026-10-27;
    - **renames:** Heaven's Mirror became **Skyhearth's Mirror** (2026-10-25), the Scribe in the Stone **the
      Stonebound** (2026-10-25), and the Unbroken **Astone, the Unbroken** (2026-10-25), who is she/her and falls once
      and for all in the story (2026-10-27);
    - **new characters and places:** Halcyar, the Dust-Crowned and the Plinth Knights (RLM-451), the Hewn Miners and
      Overseers of the Hewn's Mine (RLM-428, RLM-429), and the Cairnfolk Keykeepers (RLM-448);
    - **the Cairnfolk** were forged with the realm: "Their sole purpose is to mine it, as the Gatewrights forged them
      to" (2026-10-27); **Torva Flintmark** lives only in Skyhearth (2026-10-26);
    - **the Nether** is part of the lore: its gates were destroyed with it, and netherite comes from Undervault's
      forge-stock (2026-10-27).
11. **The game's chapters are the story's eight** (Matěj, 2026-10-30, RLM-466, option 1; he was fine with either
    numbering and left the pick to Claude): the quest book, the guide, the chapter advancements and the story show the
    same numbers. The twins are chapters 3 (Sunwastes) and 4 (Everwinter) under the shared cap 30, so chapter 3's end
    raises no cap; Deepholm is chapter 5, Quagmire 6, Ashfire 7 and Unmade Isles 8. The approved texts of chapters 1
    and 2 keep their "chapter 8" unchanged, and the practices keep "the chapter 8 guard". The design documents, the
    architecture and the roadmap count the eight since RLM-568 (2026-11-03).
12. **Three gaps in the approved chapters are closed** (Matěj, 2026-12-28, RLM-763; the lines are RLM-767's):
    - **the way down is shut:** after the war the council of Skyhearth shut it, and Maren knows neither why it stays shut
      nor why the keepers get no relief;
    - **the founder's official story:** the Lodge believes he fell a hero, closing the gates of the Nether against the
      Void;
    - **one signet per realm:** what glows in a seal gate is the signet's mark. The later signets are shards because every
      signet after the first is bound by whoever earned it (RLM-767).

13. **What players read for a chapter, and the steps of M2:**
    - **the title** is the chapter's title with its level range, never a number or the word "chapter" (Matěj,
      2026-10-20, RLM-334);
    - **"the" before Overworld:** a sentence that refers to it takes "the", as for every realm (Matěj, 2026-10-31,
      RLM-337);
    - **M2 comes in two steps,** v0.1.0 and v0.2.0, and neither is a release by itself (Matěj, 2026-12-27 to
      2026-12-29, RLM-688, [ADR 0086](../decisions/0086-v0-1-0-is-a-step-not-a-release-and-m2-comes-in-two-steps.md)).

## Open questions

None at the moment: the game's chapter numbers (RLM-466) were decided on 2026-10-30, [Decisions](#decisions) item 11.

The Void realm's own questions are the [realm design's](../design/realms.md#open-questions).
