"""Buy quests (Q1-4, RLM-424) and sell quests (RLM-886), quest XP by level and type (RLM-189) and the quest pipeline's follow-ups (RLM-472).

A buy quest takes coins and gives an item, up to its limit: FTB Quests 26.1.2.9 has no repeat limit (``Quest#readData``
reads only a ``repeat_cooldown``), so the pipeline writes one quest per purchase, each opening with the one before it.
A quest's character XP is never typed: the pipeline computes it from the quest's level and type, and the game lowers it
for a player far above the quest when it pays (``/realmforge xp quest``).
"""

from __future__ import annotations

import itertools
import json
from typing import Any

import pytest
from pydantic import ValidationError

from realmforge_tools.generate.quests import castable_sample, sample_tasks
from realmforge_tools.project import RepoPaths
from realmforge_tools.schema.leveling import KILL_XP, QUEST_XP_BELOW_PLAYER, quest_xp_paid
from realmforge_tools.schema.quest import (
    QUEST_TYPE_FACTORS,
    BuyDef,
    SpellTaskDef,
    code_string,
    object_id,
    purchase_id,
    purchase_ids,
    quest_xp,
)
from realmforge_tools.validate import load_and_validate
from tests.conftest import without_signet_recipe, write
from tests.test_quests import BOOK, FIRST, LANG, LAST, SECOND, add_book, add_quests, book, problems_for

SIGNET = "realmforge:undervault_signet"

# The quest shop's lost signet (realm portal design, "Realm signets"): 50 copper, up to 3 times, after the quest that
# opens the realm.
SHOP = """\
id: lost_signet
chapter: chapter_1
realm: overworld
title: {en_us: A Lost Signet}
description:
  - {en_us: The merchant keeps a spare.}
position: {x: 6, y: 0}
dependencies: [into_the_undervault]
optional: true
buy:
  item: realmforge:undervault_signet
  price: 50
  limit: 3
"""

# The quest that opens Undervault also hands out its signet, once.
GIVES_SIGNET = LAST + "  - type: item\n    item: realmforge:undervault_signet\n"


def code(key: str) -> str:
    return code_string(object_id(key))


def chapter_1(files: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Chapter 1's quests in the book, by their quest book ids."""
    return {quest["id"]: quest for quest in files[f"{BOOK}/chapters/chapter_1.json5"]["quests"]}


def curve(repo: RepoPaths, curve_id: str) -> Any:
    content, _ = load_and_validate(repo)
    return next(entry.model for entry in content.curves if entry.model.id == curve_id)


# ---- Buy quests (Q1-4, RLM-424) ----


def test_a_buy_quest_becomes_a_quest_per_purchase(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, SHOP)
    files = book(repo)
    quests = chapter_1(files)
    opens_the_realm = code("realmforge:quest/into_the_undervault")
    first, second, third = (
        code(f"realmforge:quest/{id_}") for id_ in ("lost_signet", "lost_signet_2", "lost_signet_3")
    )
    assert len(quests) == 3 + 3
    for n, purchase in enumerate((first, second, third)):
        quest = quests[purchase]
        # The coin task consumes: the quest takes the price.
        assert [{k: v for k, v in task.items() if k != "id"} for task in quest["tasks"]] == [
            {
                "type": "item",
                "item": {"id": "realmforge:copper_coin", "count": 1},
                "count": 50,
                "consume_items": True,
            }
        ]
        # The item is its only reward: a purchase gives no character XP.
        assert [{k: v for k, v in reward.items() if k != "id"} for reward in quest["rewards"]] == [
            {"type": "item", "item": {"id": SIGNET, "count": 1}, "count": 1}
        ]
        assert quest["optional"] is True
        assert (quest["x"], quest["y"]) == (6.0 + n, 0.0)
    # The lock: the shop opens with the quest it names. The repeat limit: each later purchase opens with the one
    # before it and shows only then, and nothing follows the third.
    assert quests[first]["dependencies"] == [opens_the_realm]
    assert "hide_until_deps_complete" not in quests[first]
    assert quests[second]["dependencies"] == [first]
    assert quests[third]["dependencies"] == [second]
    assert quests[second]["hide_until_deps_complete"] is quests[third]["hide_until_deps_complete"] is True
    assert not any(third in quest.get("dependencies", []) for quest in quests.values())
    # Every purchase has ids of its own, so FTB Quests keeps each one's progress.
    ids = [quest["tasks"][0]["id"] for quest in (quests[first], quests[second], quests[third])]
    ids += [quest["rewards"][0]["id"] for quest in (quests[first], quests[second], quests[third])]
    assert len(set(ids)) == 6

    texts = files[f"{LANG}/chapters/chapter_1.json5"]
    for n, purchase in enumerate((first, second, third), start=1):
        assert texts[f"quest.{purchase}.title"] == "A Lost Signet"
        description = texts[f"quest.{purchase}.quest_desc"]
        assert description[:2] == ["The merchant keeps a spare.", ""]
        assert json.loads(description[2]) == {"translate": "quest.realmforge.purchase", "with": [n, 3]}
        assert len(description) == 3


def test_a_price_is_paid_in_the_largest_coins(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, SHOP.replace("price: 50", "price: 20250").replace("  limit: 3\n", "  count: 2\n"))
    files = book(repo)
    quests = chapter_1(files)
    assert len(quests) == 3 + 1  # bought once by default
    quest = quests[code("realmforge:quest/lost_signet")]
    assert [(task["item"]["id"], task["count"], task["consume_items"]) for task in quest["tasks"]] == [
        ("realmforge:gold_coin", 2, True),
        ("realmforge:silver_coin", 2, True),
        ("realmforge:copper_coin", 50, True),
    ]
    assert quest["rewards"][0]["count"] == 2
    # Bought once, it says nothing about purchases.
    assert files[f"{LANG}/chapters/chapter_1.json5"][f"quest.{quest['id']}.quest_desc"] == [
        "The merchant keeps a spare."
    ]


def test_the_purchases_of_a_buy_quest_are_its_book_ids(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, SHOP)
    content, _ = load_and_validate(repo)
    shop = next(entry.model for entry in content.quests if entry.model.id == "lost_signet")
    assert purchase_ids(shop) == ["lost_signet", "lost_signet_2", "lost_signet_3"]
    assert [quest.purchase for quest in content.book_quests() if quest.buy is not None] == [1, 2, 3]
    assert all(purchase_ids(entry.model) == [] for entry in content.quests if entry.model.buy is None)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda q: q.replace("optional: true\n", ""), "a quest that buys something is optional"),
        (
            lambda q: q + "tasks:\n  - type: checkmark\n",
            "has no tasks, rewards or xp of its own",
        ),
        (lambda q: q + "xp: 100\n", "has no tasks, rewards or xp of its own"),
        (lambda q: q.replace("undervault_signet", "undervault_signett"), "buy.item: unknown id"),
        (lambda q: q.replace("limit: 3", "limit: 10"), "less than or equal to 9"),
        (lambda q: q.replace("price: 50", "price: 0"), "greater than or equal to 1"),
        # Its second purchase would stand on the quest at x 4.
        (lambda q: q.replace("x: 6, y: 0", "x: 3, y: 0"), "quests of a page stand apart"),
    ],
)
def test_validation_refuses_a_broken_buy_quest(repo: RepoPaths, change: Any, expected: str) -> None:
    add_book(repo)
    add_quests(repo, change(SHOP))
    assert any(expected in p for p in problems_for(repo)), problems_for(repo)


def test_a_purchase_cannot_take_another_quests_id(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(
        repo,
        SHOP,
        FIRST.replace("id: first_steps", "id: lost_signet_2").replace("x: 0, y: 0", "x: 0, y: 5"),
    )
    problems = problems_for(repo)
    assert any(
        "lost_signet.yaml: buy.limit" in p and "lost_signet_2 is another quest's id" in p for p in problems
    ), problems


def test_a_price_needs_coins(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, SHOP)
    for coin in ("copper", "silver", "gold", "platinum"):
        (repo.content / "items" / f"{coin}_coin.yaml").unlink()
    assert any("our coins cannot pay 50 exactly" in p for p in problems_for(repo))


def test_a_quest_needs_a_task_unless_it_buys(repo: RepoPaths) -> None:
    add_quests(
        repo, FIRST.replace("tasks:\n  - type: checkmark\n    title: {en_us: I am ready}\n", ""), SECOND, LAST
    )
    assert any("a quest needs at least one task" in p for p in problems_for(repo))


# ---- Purchases without a limit, rising prices, free first purchases and sales (RLM-886) ----

COINS = {"copper_coin": 1, "silver_coin": 100, "gold_coin": 10_000, "platinum_coin": 1_000_000}

SALE = """\
id: rotten_flesh
chapter: chapter_1
realm: overworld
title: {en_us: Rotten Flesh}
position: {x: 0, y: 6}
optional: true
sell:
  item: minecraft:rotten_flesh
  count: 64
  pays: 110
"""


def shop(buy: str) -> str:
    """SHOP with the lines ``buy`` in place of its price and limit."""
    lines = "".join(f"  {line}\n" for line in buy.splitlines())
    return SHOP.replace("  price: 50\n  limit: 3\n", lines)


def purchases(files: dict[str, Any], quest_id: str = "lost_signet") -> list[dict[str, Any]]:
    """The purchases of a buy quest in the book, in order."""
    quests, found = chapter_1(files), []
    while (key := code(f"realmforge:quest/{purchase_id(quest_id, len(found) + 1)}")) in quests:
        found.append(quests[key])
    return found


def cost(quest: dict[str, Any]) -> int:
    """What the quest's coin tasks take, in copper."""
    assert all(task["consume_items"] for task in quest["tasks"])
    return sum(COINS[task["item"]["id"].split(":")[1]] * task["count"] for task in quest["tasks"])


def generated_line(files: dict[str, Any], quest: dict[str, Any]) -> list[Any]:
    """The generated text components of a quest's description."""
    lines = files[f"{LANG}/chapters/chapter_1.json5"][f"quest.{quest['id']}.quest_desc"]
    return [json.loads(line) for line in lines if line.startswith("{")]


def test_a_purchase_without_a_limit_is_one_repeatable_quest(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, shop("price: 50\nlimit: unlimited"))
    files = book(repo)
    (quest,) = purchases(files)
    assert quest["can_repeat"] is True
    assert cost(quest) == 50
    assert quest["rewards"][0]["item"]["id"] == SIGNET
    assert quest["dependencies"] == [code("realmforge:quest/into_the_undervault")]
    # No number: there is no last purchase.
    assert generated_line(files, quest) == []


def test_a_rising_price_ends_in_a_repeatable_purchase_at_its_cap(repo: RepoPaths) -> None:
    """The ticket's example: 5 silver, doubled 17 times to 6,553 gold 60 silver, then 99 platinum every time."""
    add_book(repo)
    add_quests(repo, shop("price: 500\nprice_factor: 2\nprice_cap: 99000000\nlimit: unlimited"))
    files = book(repo)
    bought = purchases(files)
    assert [cost(quest) for quest in bought] == [500 * 2**n for n in range(18)] + [99_000_000]
    assert cost(bought[17]) == 65_536_000
    assert [quest.get("can_repeat", False) for quest in bought] == [False] * 18 + [True]
    for before, quest in itertools.pairwise(bought):
        assert quest["dependencies"] == [before["id"]]
        assert quest["hide_until_deps_complete"] is True
    assert all(generated_line(files, quest) == [] for quest in bought)


def test_a_rising_price_with_a_limit(repo: RepoPaths) -> None:
    add_book(repo)
    # 102.01 and 103.0301 go to the nearest copper; the factor is the written 1.01, not the float beside it.
    add_quests(repo, shop("price: 100\nprice_factor: 1.01\nlimit: 4"))
    files = book(repo)
    bought = purchases(files)
    assert [cost(quest) for quest in bought] == [100, 101, 102, 103]
    assert not any("can_repeat" in quest for quest in bought)
    assert [line["with"] for quest in bought for line in generated_line(files, quest)] == [
        [1, 4],
        [2, 4],
        [3, 4],
        [4, 4],
    ]
    add_quests(repo, shop("price: 5\nprice_factor: 1.5\nprice_cap: 10\nlimit: 4"))
    # 7.5 rounds up, 11.25 and 16.875 are capped.
    assert [cost(quest) for quest in purchases(book(repo))] == [5, 8, 10, 10]


def test_a_price_may_take_three_kinds_of_coins(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, shop("price: 1024000"))
    (quest,) = purchases(book(repo))
    assert [(task["item"]["id"], task["count"]) for task in quest["tasks"]] == [
        ("realmforge:platinum_coin", 1),
        ("realmforge:gold_coin", 2),
        ("realmforge:silver_coin", 40),
    ]


def test_a_free_first_purchase_comes_before_the_paid_ones(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, shop("price: 50\nprice_factor: 2\nlimit: 2\nfirst_free: true"))
    files = book(repo)
    free, *paid = purchases(files)
    assert [task["type"] for task in free["tasks"]] == ["checkmark"]
    assert free["rewards"][0]["item"]["id"] == SIGNET
    assert "can_repeat" not in free
    assert generated_line(files, free) == [{"translate": "quest.realmforge.purchase_free"}]
    # It counts neither towards the limit nor for the price.
    assert [cost(quest) for quest in paid] == [50, 100]
    assert paid[0]["dependencies"] == [free["id"]]
    assert [line["with"] for quest in paid for line in generated_line(files, quest)] == [[1, 2], [2, 2]]

    add_quests(repo, shop("price: 50\nlimit: unlimited\nfirst_free: true"))
    free, paid_again = purchases(book(repo))
    assert "can_repeat" not in free
    assert paid_again["can_repeat"] is True


def test_a_sale_takes_items_and_pays_coins_every_time(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, SALE)
    files = book(repo)
    quest = chapter_1(files)[code("realmforge:quest/rotten_flesh")]
    assert quest["can_repeat"] is quest["optional"] is True
    assert [{k: v for k, v in task.items() if k != "id"} for task in quest["tasks"]] == [
        {
            "type": "item",
            "item": {"id": "minecraft:rotten_flesh", "count": 1},
            "count": 64,
            "consume_items": True,
        }
    ]
    # The coins, largest first, and no character XP.
    assert [(reward["item"]["id"], reward["count"]) for reward in quest["rewards"]] == [
        ("realmforge:silver_coin", 1),
        ("realmforge:copper_coin", 10),
    ]
    assert generated_line(files, quest) == [
        {
            "translate": "quest.realmforge.sale",
            "with": [
                64,
                {"translate": "item.minecraft.rotten_flesh"},
                [
                    "",
                    ["1 ", {"translate": "item.realmforge.silver_coin"}],
                    ", ",
                    ["10 ", {"translate": "item.realmforge.copper_coin.plural"}],
                ],
            ],
        }
    ]


@pytest.mark.parametrize(
    ("buy", "expected"),
    [
        ("price: 50\nlimit: forever", "buy.limit"),
        ("price: 50\nprice_factor: 0.5", "greater than or equal to 1"),
        (
            "price: 50\nprice_factor: 2\nlimit: unlimited",
            "a price that rises without a limit needs a price_cap",
        ),
        ("price: 50\nprice_cap: 100", "price_cap limits a rising price"),
        ("price: 50\nprice_factor: 2\nprice_cap: 40", "price_cap 40 is below the price 50"),
        (
            "price: 100\nprice_factor: 1.01\nprice_cap: 1000\nlimit: unlimited",
            "needs more than 24 quests in the book",
        ),
        ("price: 2000000000\nprice_factor: 2\nlimit: 2", "the last purchase would cost more than"),
    ],
)
def test_validation_refuses_a_price_that_does_not_add_up(repo: RepoPaths, buy: str, expected: str) -> None:
    add_book(repo)
    add_quests(repo, shop(buy))
    assert any(expected in p for p in problems_for(repo)), problems_for(repo)


def test_the_free_purchase_counts_towards_the_longest_chain() -> None:
    # 1, 2, 4, ... 2^23: 24 prices, as many as the book may hold.
    chain = {"item": SIGNET, "price": 1, "price_factor": 2.0, "price_cap": 2**23, "limit": "unlimited"}
    assert BuyDef.model_validate(chain).quest_count() == 24
    with pytest.raises(ValidationError, match="needs more than 24 quests"):
        BuyDef.model_validate({**chain, "first_free": True})
    with pytest.raises(ValidationError, match="needs more than 24 quests"):
        BuyDef.model_validate({**chain, "price_cap": 2**24})


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda q: q.replace("optional: true\n", ""), "a quest that sells something is optional"),
        (lambda q: q + "tasks:\n  - type: checkmark\n", "has no tasks, rewards or xp of its own"),
        (lambda q: q + "xp: 0\n", "has no tasks, rewards or xp of its own"),
        (lambda q: q + "repeatable: true\n", "a repeatable quest"),
        (lambda q: q + "buy: {item: minecraft:bread, price: 5}\n", "a quest buys or sells, never both"),
        (lambda q: q.replace("rotten_flesh\n  count", "rotten_flash\n  count"), "sell.item: unknown id"),
        (
            lambda q: q.replace("minecraft:rotten_flesh", "realmforge:copper_coin"),
            "sell.item: realmforge:copper_coin is a coin",
        ),
        (lambda q: q.replace("pays: 110", "pays: 0"), "greater than or equal to 1"),
    ],
)
def test_validation_refuses_a_broken_sell_quest(repo: RepoPaths, change: Any, expected: str) -> None:
    add_book(repo)
    add_quests(repo, change(SALE))
    assert any(expected in p for p in problems_for(repo)), problems_for(repo)


def test_a_sale_needs_coins_to_pay_with(repo: RepoPaths) -> None:
    add_book(repo)
    add_quests(repo, SALE)
    for coin in COINS:
        (repo.content / "items" / f"{coin}.yaml").unlink()
    assert any("sell.pays: our coins cannot pay 110 exactly" in p for p in problems_for(repo))


@pytest.mark.parametrize(
    ("buy", "allowed"),
    [
        # A sale pays 110 for 64, so 32 must cost more than 55.
        ("count: 32\nprice: 56", True),
        ("count: 32\nprice: 55", False),
        ("count: 32\nprice: 54\nlimit: unlimited", False),
        # The lowest price counts, not the highest, and the free purchase not at all.
        ("count: 32\nprice: 30\nprice_factor: 9\nlimit: 3", False),
        ("count: 32\nprice: 56\nfirst_free: true", True),
    ],
)
def test_nothing_is_bought_for_less_than_it_sells_for(repo: RepoPaths, buy: str, allowed: bool) -> None:
    add_book(repo)
    add_quests(repo, SALE, shop(buy).replace(SIGNET, "minecraft:rotten_flesh"))
    if allowed:
        load_and_validate(repo)
        return
    problems = problems_for(repo)
    assert any(
        "rotten_flesh.yaml: sell.pays" in p and "'rotten_flesh' pays 110" in p and "'lost_signet' asks" in p
        for p in problems
    ), problems


@pytest.mark.parametrize(
    ("target", "allowed"),
    [
        (SALE, False),
        (shop("price: 50\nlimit: unlimited"), False),
        # Their first purchase is done for good.
        (shop("price: 50\nlimit: unlimited\nfirst_free: true"), True),
        (shop("price: 50\nprice_factor: 2\nprice_cap: 100\nlimit: unlimited"), True),
    ],
)
def test_no_quest_waits_for_a_trade_that_starts_over(repo: RepoPaths, target: str, allowed: bool) -> None:
    add_book(repo)
    waited_for = target.split("\n", 1)[0].removeprefix("id: ")
    waiting = FIRST.replace("id: first_steps", "id: after_the_shop").replace("x: 0, y: 0", "x: 0, y: 9")
    add_quests(repo, target, waiting + f"dependencies: [{waited_for}]\n")
    if allowed:
        load_and_validate(repo)
    else:
        assert any(f"{waited_for!r} is repeatable" in p for p in problems_for(repo)), problems_for(repo)


def test_an_unlimited_purchase_is_a_signets_renewable_source(repo: RepoPaths) -> None:
    without_signet_recipe(repo)
    add_quests(repo, FIRST, SECOND, GIVES_SIGNET, shop("price: 50\nlimit: unlimited"))
    load_and_validate(repo)


# ---- The signet source check (RLM-424; realm portal design, "Data") ----


def test_a_signet_given_once_needs_a_renewable_source(repo: RepoPaths) -> None:
    without_signet_recipe(repo)
    add_quests(repo, FIRST, SECOND, GIVES_SIGNET)
    problems = problems_for(repo)
    assert any(
        "into_the_undervault.yaml: rewards.1.item" in p
        and f"{SIGNET}, the signet of the realm 'stone', comes only from a quest's reward" in p
        for p in problems
    ), problems


def test_the_shop_is_a_signets_renewable_source(repo: RepoPaths) -> None:
    without_signet_recipe(repo)
    add_quests(repo, FIRST, SECOND, GIVES_SIGNET, SHOP)
    load_and_validate(repo)


def test_a_recipe_is_a_signets_renewable_source(repo: RepoPaths) -> None:
    """The Signet of the Undervault's own recipe (RLM-824) is the source, and without it the check refuses the quest."""
    add_quests(repo, FIRST, SECOND, GIVES_SIGNET)
    load_and_validate(repo)


def test_a_bosss_guaranteed_drop_is_a_signets_renewable_source(repo: RepoPaths) -> None:
    without_signet_recipe(repo)
    add_quests(repo, FIRST, SECOND, GIVES_SIGNET)
    boss = repo.content / "mobs" / "astone.yaml"
    shard = "  - {item: realmforge:ice_signet_shard}\n"
    text = boss.read_text(encoding="utf-8")
    assert shard in text
    # A drop that may fail is no source to count on.
    boss.write_text(
        text.replace(shard, shard + f"  - {{item: {SIGNET}, chance_percent: 50}}\n"), encoding="utf-8"
    )
    assert any("comes only from a quest's reward" in p for p in problems_for(repo))
    boss.write_text(text.replace(shard, shard + f"  - {{item: {SIGNET}}}\n"), encoding="utf-8")
    load_and_validate(repo)


def test_a_signet_no_quest_gives_is_not_checked_yet(repo: RepoPaths) -> None:
    """The check starts with the quest that gives the signet: without one, a signet needs no source at all (realm
    portal design)."""
    without_signet_recipe(repo)
    add_book(repo)
    load_and_validate(repo)


# ---- Quest XP by level and type (RLM-189) ----


def test_quest_xp_follows_the_quests_level_and_type(repo: RepoPaths) -> None:
    kill_xp = curve(repo, KILL_XP)
    # Matěj's table for a standard quest (2026-10-15): (10 + 0.25 x level) kills of 45 + 5 x level, to the nearest 10.
    standard = {1: 510, 10: 1190, 20: 2180, 30: 3410, 40: 4900, 50: 6640, 60: 8630}
    assert {level: quest_xp(kill_xp, level, "standard") for level in standard} == standard
    assert QUEST_TYPE_FACTORS == {"small": 0.5, "standard": 1.0, "main": 1.5, "dungeon": 2.0, "finale": 4.0}
    # The type scales the XP before the rounding: a finale gives 4 times a standard quest's 512.5 at level 1.
    assert {type_: quest_xp(kill_xp, 1, type_) for type_ in QUEST_TYPE_FACTORS} == {
        "small": 260,
        "standard": 510,
        "main": 770,
        "dungeon": 1030,
        "finale": 2050,
    }
    assert quest_xp(kill_xp, 60, "finale") == 34500


@pytest.mark.parametrize(
    ("change", "command"),
    [
        (lambda q: q, "/realmforge xp quest {p} 1020 8"),
        (lambda q: q + "type: finale\n", "/realmforge xp quest {p} 4080 8"),
        (lambda q: q + "type: small\n", "/realmforge xp quest {p} 510 8"),
        # The override, for a special quest: the amount as written, still lowered for a player far above level 8.
        (lambda q: q + "type: finale\nxp: 123\n", "/realmforge xp quest {p} 123 8"),
        (lambda q: q + "xp: 0\n", None),
    ],
)
def test_a_quests_xp_reward_is_computed_or_overridden(
    repo: RepoPaths, change: Any, command: str | None
) -> None:
    add_quests(repo, FIRST, SECOND, change(LAST))
    quest = chapter_1(book(repo))[code("realmforge:quest/into_the_undervault")]
    commands = [reward["command"] for reward in quest["rewards"] if reward["type"] == "command"]
    assert commands == ([] if command is None else [command])


def test_a_quest_without_a_level_gives_xp_only_through_its_override(repo: RepoPaths) -> None:
    add_quests(repo, FIRST.replace("xp: 500\n", ""), SECOND, LAST)
    first = chapter_1(book(repo))[code("realmforge:quest/first_steps")]
    assert first["rewards"] == []
    add_quests(repo, FIRST)
    first = chapter_1(book(repo))[code("realmforge:quest/first_steps")]
    # Without a level there is nothing to compare the player's with: the plain command pays it in full.
    assert [reward["command"] for reward in first["rewards"]] == ["/realmforge xp add {p} 500"]


def test_character_xp_is_never_written_as_a_reward(repo: RepoPaths) -> None:
    add_quests(repo, FIRST + "rewards:\n  - type: xp\n    amount: 500\n", SECOND, LAST)
    assert any("character XP is no reward to write" in p for p in problems_for(repo))
    # Nor may another reward take its key, which would cost the XP reward its id.
    add_quests(
        repo, FIRST + "rewards:\n  - type: item\n    item: minecraft:bread\n    key: xp\n", SECOND, LAST
    )
    assert any("the reward key 'xp' is taken" in p for p in problems_for(repo))


def test_a_quest_far_below_the_player_pays_less(repo: RepoPaths) -> None:
    below = curve(repo, QUEST_XP_BELOW_PLAYER)
    paid = {player: quest_xp_paid(below, 1000, 10, player, 1.0) for player in (5, 10, 14, 15, 16, 17, 18, 40)}
    # Full XP up to 4 levels above the quest, then 75, 50 and 25 %, and 10 % from 8 above: never nothing.
    assert paid == {5: 1000, 10: 1000, 14: 1000, 15: 750, 16: 500, 17: 250, 18: 100, 40: 100}
    # The player's XP multiplier applies after the reduction.
    assert quest_xp_paid(below, 1000, 10, 15, 1.5) == 1125


def test_the_quest_xp_curve_is_needed_and_never_negative(repo: RepoPaths) -> None:
    path = repo.content / "curves" / "quest_xp_below_player.yaml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("value: 0.1", "value: -0.1"), encoding="utf-8")
    assert any("is below 0" in p for p in problems_for(repo))
    path.unlink()
    assert any(
        "quest_xp_below_player.yaml" in p and "leveling needs this curve" in p for p in problems_for(repo)
    )


# ---- The follow-ups of the quest pipeline's review (RLM-472) ----


SHOUT = """\
id: {id}
name: {{en_us: Sample Shout}}
description: {{en_us: A shout.}}
school: realmforge:physical
scales_with: attack_damage
targeting: {{type: realmforge:self}}
cast: {cast}
{cost}effects:
  - type: realmforge:heal
    amount: 1
"""


def test_the_sample_spell_stays_one_a_bare_caster_casts_at_once(repo: RepoPaths) -> None:
    """The QA GameTest casts the sample with mana alone and expects it to go off at once: a self-targeted rage shout
    or a self channel that sorts first must not become the sample."""
    content, _ = load_and_validate(repo)
    before = dict(sample_tasks(content))["quest_task/spell"]
    assert isinstance(before, SpellTaskDef)
    write(
        repo.content / "spells" / "aaa_rage_shout.yaml",
        SHOUT.format(
            id="aaa_rage_shout",
            cast="{type: instant}",
            cost="cost: {resource: realmforge:rage, amount: 10}\n",
        ),
    )
    write(
        repo.content / "spells" / "aab_self_channel.yaml",
        SHOUT.format(
            id="aab_self_channel", cast="{type: channel, duration_seconds: 4, interval_seconds: 0.5}", cost=""
        ),
    )
    # A spell that only a kill opens is refused to a caster who just logged in (SpellCaster: NO_WINDOW).
    write(
        repo.content / "spells" / "aab_windowed_shout.yaml",
        SHOUT.format(
            id="aab_windowed_shout",
            cast="{type: instant}",
            cost="window: {duration_seconds: 20, opened_by: [kill]}\n",
        ),
    )
    # A swing starts at once but lands at its hit moment: the game begins it instead of casting it (SpellCast#instant).
    write(
        repo.content / "spells" / "aab_swung_shout.yaml",
        SHOUT.format(id="aab_swung_shout", cast="{type: instant, animation_seconds: 0.5}", cost=""),
    )
    content, _ = load_and_validate(repo)
    spells = {f"realmforge:{entry.model.id}": entry.model for entry in content.spells}
    for refused in ("aaa_rage_shout", "aab_self_channel", "aab_windowed_shout", "aab_swung_shout"):
        assert not castable_sample(spells[f"realmforge:{refused}"]), refused
    after = dict(sample_tasks(content))["quest_task/spell"]
    assert isinstance(after, SpellTaskDef)
    assert after.spell == before.spell
    sample = spells[after.spell]
    assert sample.targeting.type == "realmforge:self"
    assert sample.cast.type == "instant" and sample.cast.animation_seconds is None
    assert sample.cost is None or sample.cost.resource == "realmforge:mana"
    assert not sample.requires and not sample.npc_only and sample.is_cast
    assert sample.window is None
    # A free instant self spell that sorts first does become the sample: the choice is by what it needs, not by name.
    write(
        repo.content / "spells" / "aac_free_shout.yaml",
        SHOUT.format(id="aac_free_shout", cast="{type: instant}", cost=""),
    )
    content, _ = load_and_validate(repo)
    assert dict(sample_tasks(content))["quest_task/spell"].spell == "realmforge:aac_free_shout"
