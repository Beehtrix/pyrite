"""Empty listings print their own shape under --format json|yaml (#2260).

Five listing commands used to print a sentence and exit 0 when there was
nothing to list, which broke a script parsing the default JSON on a fresh
install. An empty answer is the command's own non-empty shape with an empty
list; only ``--format rich`` keeps the sentence.
"""

from __future__ import annotations

import json

import pytest
import yaml

# (id, argv, the command's own empty shape, the sentence rich still prints)
CASES = [
    ("kb list", ("kb", "list"), {"kbs": []}, "No knowledge bases configured."),
    ("list", ("list",), {"kbs": [], "total": 0}, "No knowledge bases configured."),
    ("pyrite-read list", ("list",), {"kbs": [], "total": 0}, "No knowledge bases configured."),
    ("kb discover", ("kb", "discover"), {"discovered": []}, "No KB configurations found."),
    ("repo list", ("repo", "list"), {"repos": []}, "No repositories configured."),
]
READ_APP = {"pyrite-read list"}


def _run(world, name: str, argv: tuple[str, ...], fmt: str, empty_dir):
    app = None
    if name in READ_APP:
        from pyrite.read_cli import app as read_app

        app = read_app
    # `kb discover` searches the working directory when given no path, which
    # would find this repository's own fixtures.
    extra = (str(empty_dir),) if name == "kb discover" else ()
    return world.cli(*argv, *extra, "--format", fmt, app=app)


@pytest.mark.parametrize(("name", "argv", "payload", "_sentence"), CASES, ids=[c[0] for c in CASES])
@pytest.mark.parametrize("fmt", ["json", "yaml"])
def test_empty_listing_prints_its_own_shape(
    cli_world, tmp_path, name, argv, payload, _sentence, fmt
):
    world = cli_world(kbs=[])
    result = _run(world, name, argv, fmt, tmp_path)
    assert result.exit_code == 0, result.output
    parsed = json.loads(result.stdout) if fmt == "json" else yaml.safe_load(result.stdout)
    assert parsed == payload


@pytest.mark.parametrize(("name", "argv", "_payload", "sentence"), CASES, ids=[c[0] for c in CASES])
def test_empty_listing_rich_keeps_the_sentence(cli_world, tmp_path, name, argv, _payload, sentence):
    world = cli_world(kbs=[])
    result = _run(world, name, argv, "rich", tmp_path)
    assert result.exit_code == 0, result.output
    assert sentence in result.stdout


def test_kb_list_type_filter_prints_the_empty_envelope_and_names_the_filter(cli_world):
    # The world has a generic KB, so this is "none of that type", not "none".
    world = cli_world()

    machine = world.cli("kb", "list", "--type", "research", "--format", "json")
    assert machine.exit_code == 0, machine.output
    assert json.loads(machine.stdout) == {"kbs": []}

    rich = world.cli("kb", "list", "--type", "research", "--format", "rich")
    assert rich.exit_code == 0, rich.output
    assert "No KBs of type 'research'." in rich.stdout
    assert "No knowledge bases configured." not in rich.stdout
