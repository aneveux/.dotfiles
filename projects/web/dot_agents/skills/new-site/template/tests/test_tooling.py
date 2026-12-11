"""Tool configuration in step with the pins of mise.toml."""

from __future__ import annotations

import json
import re
import tomllib

from conftest import ROOT


def test_biome_schema_matches_the_pinned_biome() -> None:
    # biome ci only notes a schema of another version: after `mise upgrade --bump`, run `biome migrate`.
    pinned = tomllib.loads((ROOT / "mise.toml").read_text(encoding="utf-8"))["tools"]["biome"]
    schema = json.loads((ROOT / "biome.json").read_text(encoding="utf-8"))["$schema"]
    found = re.search(r"/schemas/([^/]+)/schema\.json$", schema)
    assert found, f"biome.json's $schema {schema} names no version"
    assert found.group(1) == pinned, f"biome.json's $schema is {schema}, mise.toml pins biome {pinned}"
