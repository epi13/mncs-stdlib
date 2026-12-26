"""Pinned function discovery for native consumers."""

import json
import shutil
import subprocess
import sys
from pathlib import Path


def query(root, *args):
    return subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parents[1] / "tools/stdlib_info.py"),
         "--root", str(root), "--json", "symbols", *args],
        text=True, capture_output=True,
    )


def test_generic_and_multiline_declarations(root):
    for term, module in [("PARSE_U64", "mncs.std.decimal.v1"),
                         ("byte_view_builder64_push", "mncs.core.sequences.v1")]:
        result = query(root, term, "--module", module)
        assert result.returncode == 0, result.stderr
        hit, = json.loads(result.stdout)["hits"]
        source = (Path(root) / hit["path"]).read_text().splitlines()
        assert source[hit["line"] - 1].startswith("fn " + term.lower())
        assert hit["module"] == module
        assert "->" in hit["signature"] and "{" not in hit["signature"]


def test_bounded_pages_and_exact_first(root):
    first = json.loads(query(root, "").stdout)
    second = json.loads(query(root, "", "--offset", "25").stdout)
    assert first["total"] == second["total"] > 50
    assert len(first["hits"]) == len(second["hits"]) == 25
    assert not any(hit in second["hits"] for hit in first["hits"])
    assert json.loads(query(root, "put").stdout)["hits"][0]["name"] == "put"
    assert query(root, "", "--offset", "-1").returncode != 0


def test_stale_source_cannot_supply_symbols(root, tmp_path):
    shutil.copy(Path(root) / "stdlib-manifest.json", tmp_path)
    path = tmp_path / "library/std/decimal.mncs"
    path.parent.mkdir(parents=True)
    path.write_text("fn stale() {}")
    result = query(tmp_path, "stale", "--module", "mncs.std.decimal.v1")
    assert result.returncode != 0 and not result.stdout
    assert "differs from the manifest" in result.stderr
