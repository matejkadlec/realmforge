"""``rf gametest-log``: data loading errors in the GameTest server's log fail the run."""

from __future__ import annotations

from pathlib import Path

from realmforge_tools.cli import main
from realmforge_tools.gamelog import GAMETEST_ALLOWED_ERRORS, gametest_problems
from tests.conftest import write

PASSED = (
    "[12Oct2026 09:54:15.072] [Server thread/INFO] [net.minecraft.gametest.framework.GameTestServer/]: "
    "All 15 required tests passed :)\n"
)
HARMLESS = """\
[12Oct2026 09:49:40.203] [main/ERROR] [net.minecraft.server.dedicated.Settings/]: Failed to load properties from file: server.properties
java.nio.file.NoSuchFileException: server.properties
[12Oct2026 09:49:40.439] [Yggdrasil Key Fetcher/ERROR] [com.mojang.authlib.yggdrasil.YggdrasilServicesKeyInfo/]: Failed to request yggdrasil public key
[12Oct2026 09:49:40.500] [main/WARN] [net.minecraft.commands.Commands/]: Ambiguity between arguments [teleport, location] and [teleport, destination]
"""
BROKEN_RECIPE = (
    "[12Oct2026 09:50:00.000] [Worker-Main-1/ERROR] [net.minecraft.world.item.crafting.RecipeManager/]: "
    "Parsing error loading recipe realmforge:sword\n"
    "com.google.gson.JsonParseException: No key ingredients\n"
)
LOOT_WARNING = (
    "[12Oct2026 09:50:01.000] [Server thread/WARN] [net.minecraft.server.ReloadableServerRegistries/]: "
    "Found loot table element validation problem in realmforge:chests/x: Missing element\n"
)


def test_clean_log_with_known_harmless_errors_passes() -> None:
    assert gametest_problems(HARMLESS + PASSED) == []


def test_data_loading_error_fails_with_its_line_and_trace() -> None:
    (problem,) = gametest_problems(HARMLESS + BROKEN_RECIPE + PASSED)
    assert problem.startswith(
        "latest.log:5: [ERROR] net.minecraft.world.item.crafting.RecipeManager: Parsing error"
    )
    assert "No key ingredients" in problem


def test_loot_validation_warning_fails() -> None:
    (problem,) = gametest_problems(LOOT_WARNING + PASSED)
    assert "[WARN] net.minecraft.server.ReloadableServerRegistries: Found loot table element" in problem


def test_an_extra_gem_bonus_apotheosis_refused_fails() -> None:
    """RLM-547: Apotheosis only warns when it refuses an extra gem bonus of ours, and the gem goes without it."""
    refused = (
        "[12Oct2026 09:50:02.000] [Server thread/WARN] [apotheosis/]: Failed to apply extra gem bonus for class "
        "realmforge.wand to gem apotheosis:core/ballast.\n"
    )
    (problem,) = gametest_problems(refused + PASSED)
    assert "[WARN] apotheosis: Failed to apply extra gem bonus for class realmforge.wand" in problem


def test_problems_come_in_log_order() -> None:
    problems = gametest_problems(LOOT_WARNING + BROKEN_RECIPE + PASSED)
    assert [p.split(":")[1] for p in problems] == ["1", "2"]


def test_log_of_an_unfinished_run_fails() -> None:
    (problem,) = gametest_problems(HARMLESS)
    assert "no 'All N required tests passed' line" in problem


def test_only_dungeons_enhanceds_two_chain_tables_may_fail_to_load() -> None:
    line = (
        "[31Dec2026 20:23:17.750] [Worker-Main-3/ERROR] "
        "[net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener/]: Couldn't parse data file "
        "'dungeons_enhanced:chests/{table}' from 'dungeons_enhanced:loot_table/chests/{table}.json': "
        "DataResult.Error['Unknown registry key in ResourceKey[minecraft:root / minecraft:item]: minecraft:{item}': "
        "Optional[Optional[net.minecraft.world.level.storage.loot.LootTable@a0d20e9]]]\n"
    )
    known = line.format(table="ice_pit/armory", item="chain")
    known += line.format(table="monster_maze/prison", item="chain")
    assert gametest_problems(known + PASSED) == []
    assert len(gametest_problems(line.format(table="large_dungeon", item="chain") + PASSED)) == 1
    assert len(gametest_problems(line.format(table="ice_pit/armory", item="grass") + PASSED)) == 1


def test_every_allowlist_entry_has_a_reason() -> None:
    assert all(reason.strip() for _pattern, reason in GAMETEST_ALLOWED_ERRORS)


def test_cli_exit_codes(tmp_path: Path, capsys) -> None:
    clean = write(tmp_path / "clean.log", HARMLESS + PASSED)
    broken = write(tmp_path / "broken.log", BROKEN_RECIPE + PASSED)
    assert main(["gametest-log", "--log", str(clean)]) == 0
    assert main(["gametest-log", "--log", str(broken)]) == 1
    assert main(["gametest-log", "--log", str(tmp_path / "missing.log")]) == 1
    output = capsys.readouterr().out
    assert "OK" in output and "FAIL" in output and "does not exist" in output


def test_only_the_gone_template_tests_failed_build_is_allowed() -> None:
    line = (
        "[15Oct2026 22:15:38.106] [Server thread/ERROR] [io.github.matejkadlec.realmforge.dungeon.instance."
        "InstanceManager/]: Instance plot 3 failed to build (Place[room=1, slice=BoundingBox{minX=3087, minY=64, "
        "minZ=6, maxX=3087, maxY=65, maxZ=8}]): unknown room template TEMPLATE; releasing it\n"
        "java.lang.IllegalArgumentException: unknown room template TEMPLATE\n"
    )
    assert gametest_problems(line.replace("TEMPLATE", "realmforge_qa:gametest/gone") + PASSED) == []
    assert gametest_problems(line.replace("TEMPLATE", "realmforge_qa:gametest/portal_gone") + PASSED) == []
    assert (
        gametest_problems(line.replace("TEMPLATE", "realmforge_qa:gametest/gone_beside_a_good_plot") + PASSED)
        == []
    )
    (other,) = gametest_problems(line.replace("TEMPLATE", "realmforge_qa:gametest/gone_too") + PASSED)
    assert "unknown room template realmforge_qa:gametest/gone_too" in other
    (problem,) = gametest_problems(line.replace("TEMPLATE", "realmforge:rooms/stone/hall") + PASSED)
    assert "unknown room template realmforge:rooms/stone/hall" in problem


def test_an_error_page_from_the_key_service_is_allowed_and_no_other() -> None:
    line = (
        "[15Oct2026 13:31:02.512] [Yggdrasil Key Fetcher/ERROR] [com.mojang.authlib.minecraft.client."
        "MinecraftClient/]: Got an error with a html body connecting to https://api.minecraftservices.com"
        "/publickeys: <!DOCTYPE html PUBLIC '-//W3C//DTD XHTML 1.0 Transitional//EN' "
        "'http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd'>\n"
        "<html xmlns='http://www.w3.org/1999/xhtml'>\n"
    )
    assert gametest_problems(line + PASSED) == []
    (problem,) = gametest_problems(line.replace("/publickeys", "/minecraft/profile") + PASSED)
    assert "/minecraft/profile" in problem


def test_only_third_party_onlyin_warnings_are_allowed() -> None:
    def onlyin(message: str) -> str:
        return (
            "[19Oct2026 21:39:51.000] [main/ERROR] [net.neoforged.neoforge.common.OnlyInWarningsHandler/]: "
            f"{message}\n"
        )

    third_party = onlyin(
        "The mod jadeaddons uses the @OnlyIn annotation; the runtime member-stripping behaviour of this annotation"
        " is no longer present, which may lead to issues if that behaviour was relied upon"
    ) + onlyin(
        "@OnlyIn used on method snownee.jadeaddons.create.CreatePlugin.registerClient(Lsnownee/jade/api/X;)V"
    )
    assert gametest_problems(third_party + PASSED) == []
    ours = onlyin(
        "The mod realmforge_qa uses the @OnlyIn annotation; the runtime member-stripping behaviour of this annotation"
        " is no longer present, which may lead to issues if that behaviour was relied upon"
    ) + onlyin("@OnlyIn used on class io.github.matejkadlec.realmforge.client.SomeScreen")
    assert len(gametest_problems(ours + PASSED)) == 2


def test_only_the_removed_talents_attachment_may_be_skipped() -> None:
    line = (
        "[24Nov2026 12:00:00.000] [Server thread/ERROR] [net.neoforged.neoforge.attachment.AttachmentHolder/]: "
        "Encountered unknown or non-serializable data attachment KEY. Skipping.\n"
    )
    assert gametest_problems(line.replace("KEY", "realmforge:talents") + PASSED) == []
    (problem,) = gametest_problems(line.replace("KEY", "realmforge:spellbook") + PASSED)
    assert "data attachment realmforge:spellbook" in problem
