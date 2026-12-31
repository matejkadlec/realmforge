"""The suite's own shortcut, ``conftest.yaml_parsed_once`` (RLM-779), must not change what a test sees."""

from __future__ import annotations

import io

import pytest

from realmforge_tools import yamlio


def test_a_yaml_text_read_twice_gives_two_separate_values() -> None:
    text = "conftest: {values: [1, 2]}\n"
    first = yamlio.load_yaml_text(text)
    first["conftest"]["values"].append(3)
    assert yamlio.load_yaml_text(io.StringIO(text)) == {"conftest": {"values": [1, 2]}}


def test_a_broken_yaml_text_fails_every_time() -> None:
    for _ in range(2):
        with pytest.raises(yamlio.YamlLoadError):
            yamlio.load_yaml_text(io.StringIO("conftest: [1, 2\n"))
