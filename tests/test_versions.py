import json
import tomllib
from pathlib import Path

from homeassistant.components import infrared

ROOT = Path(__file__).parent.parent


def _development_group():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return pyproject["dependency-groups"]["dev"]


def test_home_assistant_version_is_the_same_everywhere():
    minimum = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))[
        "homeassistant"
    ]
    development = _development_group()
    assert f"homeassistant=={minimum}" in development
    assert f"pytest-homeassistant[bluetooth]=={minimum}" in development


def test_infrared_protocols_is_the_version_home_assistant_installs():
    manifest = Path(infrared.__file__).parent / "manifest.json"
    [requirement] = json.loads(manifest.read_text(encoding="utf-8"))["requirements"]
    assert requirement in _development_group()
