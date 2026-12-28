"""Validation warnings (RLM-627): `rf validate` and `rf gen` print them and still exit with 0, and the Claude Code hook
passes them on. The one warning so far is decision D4's rough guide (test_class_kits.py, test_frost_tree.py)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from realmforge_tools import cli
from realmforge_tools.problems import Problem, ValidationFailed
from realmforge_tools.project import REPO_ROOT, RepoPaths

HOOK = REPO_ROOT / ".claude" / "hooks" / "validate-content.sh"


@pytest.fixture
def crowded(repo: RepoPaths, monkeypatch: pytest.MonkeyPatch) -> RepoPaths:
    """A checkout whose Arms tree has a fifth active spell in chapter 1's rows, and so a
    ninth by the end of chapter 2, for the commands to run in."""
    warrior = repo.content / "classes" / "warrior.yaml"
    text = warrior.read_text(encoding="utf-8")
    fifth = text.replace("realmforge:deep_wounds, row: 2", "realmforge:will_to_survive, row: 2")
    assert fifth != text
    warrior.write_text(fifth, encoding="utf-8")
    monkeypatch.setattr(cli, "RepoPaths", lambda: repo)
    return repo


@pytest.mark.parametrize("command", ["validate", "gen"])
def test_a_warning_is_printed_and_fails_nothing(
    crowded: RepoPaths, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    assert cli.main([command]) == 0
    err = capsys.readouterr().err
    assert "Content warnings (2, none fails the validation):\n  content/classes/warrior.yaml: " in err
    assert "the rough guide is 4" in err


def test_an_error_beside_a_warning_still_fails(
    crowded: RepoPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    mage = crowded.content / "classes" / "mage.yaml"
    mage.write_text(mage.read_text(encoding="utf-8").replace("realmforge:cone_of_cold", "realmforge:no_such"))
    assert cli.main(["validate"]) == 1
    err = capsys.readouterr().err
    assert "Content validation failed (2 problem(s)):" in err  # the missing spell also leaves a row shut
    assert "realmforge:no_such is not a spell of content/spells/" in err
    assert "Content warnings (2, none fails the validation):" in err


def test_a_failure_keeps_errors_and_warnings_apart() -> None:
    error, warning = Problem("b.yaml", "", "broken"), Problem("a.yaml", "", "unusual", warning=True)
    failed = ValidationFailed([warning, error])
    assert failed.problems == [error]
    assert failed.warnings == [warning]
    assert str(failed) == "b.yaml: broken"


def _hook(tmp_path: Path, output: str, code: int) -> subprocess.CompletedProcess[str]:
    """Runs the real hook after an edit in content/, with a uv on the PATH that prints ``output`` as `rf validate`."""
    stubs = tmp_path / "bin"
    stubs.mkdir()
    (tmp_path / "output.txt").write_text(output, encoding="utf-8")
    uv = stubs / "uv"
    uv.write_text(f'#!/usr/bin/env bash\ncat "{tmp_path}/output.txt"\nexit {code}\n', encoding="utf-8")
    uv.chmod(0o755)
    edit = json.dumps({"tool_input": {"file_path": f"{tmp_path}/content/classes/warrior.yaml"}})
    env = {
        **os.environ,
        "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}",
        "CLAUDE_PROJECT_DIR": str(tmp_path),
    }
    return subprocess.run(
        ["bash", str(HOOK)], input=edit, env=env, capture_output=True, encoding="utf-8", check=False
    )


def test_the_hook_hands_claude_the_warnings(tmp_path: Path) -> None:
    heading = "Content warnings (1, none fails the validation):"
    warning = '  content/classes/warrior.yaml: 5 active spells; "the rough guide" is 4 (Matěj)'
    result = _hook(tmp_path, f"{heading}\n{warning}\nContent OK: 3 item(s).\n", 0)
    assert result.returncode == 0
    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": f"{heading}\n{warning}"}
    }


def test_the_hook_says_nothing_without_warnings(tmp_path: Path) -> None:
    result = _hook(tmp_path, "Content OK: 3 item(s).\n", 0)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_the_hook_still_fails_on_errors(tmp_path: Path) -> None:
    result = _hook(tmp_path, "Content validation failed (1 problem(s)):\n  a.yaml: broken\n", 1)
    assert result.returncode == 2
    assert "a.yaml: broken" in result.stderr
