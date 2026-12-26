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


def test_batch_preserves_individual_answers_and_order(root):
    terms = ("put", "parse_u64", "no_such_function_42", "put")
    pages = json.loads(query(root, *terms).stdout)
    assert [page.pop("term") for page in pages] == list(terms)
    assert pages == [json.loads(query(root, term).stdout) for term in terms]


def test_ranked_words_and_signature_filters(root):
    page = json.loads(query(root, "writer byte put", "--match", "words",
                            "--namespace", "std", "--signature", "result: ByteWriter").stdout)
    assert page["hits"][0]["name"] == "put"
    assert all(row["module"] == "mncs.std.byte_writer.v1" for row in page["hits"])
    exact = json.loads(query(root, "PUT", "--match", "exact").stdout)
    assert exact["hits"] and all(row["name"] == "put" for row in exact["hits"])
    prefix = json.loads(query(root, "put", "--match", "prefix", "--limit", "2").stdout)
    assert len(prefix["hits"]) == 2
    assert prefix["total"] > exact["total"]
    assert all(row["name"].startswith("put") for row in prefix["hits"])


def test_type_discovery_and_profile_closure(root):
    page = json.loads(query(root, "BytePattern", "--kind", "record").stdout)
    assert page["hits"][0]["kind"] == "record"
    page = json.loads(query(root, "ProcessStatus", "--kind", "all").stdout)
    assert page["hits"][0]["kind"] == "enum"
    # lineage declares 0.10 but needs identity at 0.13.
    args = ("classify", "--module", "mncs.core.lineage.v1", "--max-profile")
    assert json.loads(query(root, *args, "0.10").stdout)["total"] == 0
    assert json.loads(query(root, *args, "0.13").stdout)["total"] == 1


def test_symbol_options_fail_closed(root):
    for args in [("--limit", "0"), ("--limit", "26"), ("--max-profile", "xyz"),
                 ("--kind", "missing"), ("put",) * 32]:
        result = query(root, "put", *args)
        assert result.returncode == 2 and not result.stdout


def test_unicode_comments_and_stale_batch(tmp_path):
    import hashlib

    library = tmp_path / "library"
    library.mkdir()
    path = library / "sample.mncs"
    path.write_text("mncs 0.13;\nmodule mncs.std.sample.v1;\n// fn bogus() {\n"
                    "  fn Straße( // { comment\n    a: u64\n) -> (result: u64) { return a; }\n")
    module = {"name": "mncs.std.sample.v1", "profile": "0.13", "path": path.name,
              "content_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (tmp_path / "stdlib-manifest.json").write_text(json.dumps({"modules": [module]}))
    page, empty = json.loads(query(tmp_path, "STRASSE", "bogus").stdout)
    hit, = page["hits"]
    assert hit["line"] == 4 and empty["total"] == 0
    assert hit["signature"] == "fn Straße( a: u64 ) -> (result: u64)"
    path.write_text(path.read_text().replace("Straße", "Straßa"))
    stale = query(tmp_path, "absent", "missing")
    assert stale.returncode != 0 and not stale.stdout and "differs" in stale.stderr


def test_fuzzy_matches_at_most_one_edit(root):
    terms = ("parse_u64", "parSe_u6", "parse_u644", "parxe_u64", "pasre_u64", "pxrxe_u64")
    pages = json.loads(query(root, *terms, "--match", "fuzzy", "--module", "mncs.std.decimal.v1").stdout)
    for page in pages[:-1]:
        assert [hit["name"] for hit in page["hits"]] == ["parse_u64"]
    assert pages[-1]["total"] == 0
