"""Toolchain slice: compile every module, resolve real consumers.

Needs an mncs binary (MNCS_BIN or a sibling mncs-language checkout).
Skipped with a clear message when no toolchain is present.
"""

import json
import os
import shutil
import subprocess
import sys

import pytest

pytestmark = pytest.mark.toolchain


def test_budget_contract_executes_on_cranelift(root, library_root, mncs_bin, tmp_path):
    result = run_mncs(mncs_bin, [
        "experiment", "run", os.path.join(root, "examples/source/budget-consumer.mncs"),
        "--backend", "cranelift", "--corpus", os.path.join(root, "examples/execution/budget-corpus.json"),
        "--output-dir", str(tmp_path / "budget"),
    ], library_root)
    assert result.returncode == 0, result.stderr
    with open(tmp_path / "budget/result.json", encoding="utf-8") as handle:
        report = json.load(handle)
    assert len(report["cases"]) == 34
    assert all(case["status"] == "returned" and case["expectation_met"] is True
               for case in report["cases"])


def test_json_cursor_strict_contract_executes_on_cranelift(
    root, library_root, mncs_bin, tmp_path
):
    source = os.path.join(root, "examples/source/json-cursor-probe.mncs")
    corpus = os.path.join(root, "examples/execution/json-cursor-corpus.json")
    result = run_mncs(mncs_bin, [
        "experiment", "run", source,
        "--backend", "cranelift", "--corpus", corpus,
        "--output-dir", str(tmp_path / "json-cursor"),
    ], library_root)
    assert result.returncode == 0, result.stderr
    with open(tmp_path / "json-cursor/result.json", encoding="utf-8") as handle:
        report = json.load(handle)
    case_ids = {case["case_id"] for case in report["cases"]}
    assert {
        "reject-trailing-comma",
        "reject-missing-colon",
        "reject-leading-zero",
        "reject-invalid-escape",
        "valid-root-string",
        "valid-root-number",
        "strict-matches-generic-syntax",
    } <= case_ids
    assert all(
        case["status"] == "returned" and case["expectation_met"] is True
        for case in report["cases"]
    )


def run_mncs(mncs_bin, args, library_root, extra_env=None):
    env = dict(os.environ)
    env["MNCS_LIBRARY_PATH"] = library_root
    env.pop("MNCS_STDLIB_BUNDLE", None)
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [mncs_bin, *args],
        capture_output=True,
        text=True,
        env=env,
    )


def test_every_module_validates(root, library_root, mncs_bin, manifest):
    failures = []
    for module in manifest["modules"]:
        path = os.path.join(library_root, module["path"])
        result = run_mncs(mncs_bin, ["validate", path], library_root)
        if result.returncode != 0:
            failures.append(f"{module['name']}: {result.stdout[:300]}")
            continue
        try:
            report = json.loads(result.stdout)
        except ValueError:
            failures.append(f"{module['name']}: non-JSON validate output")
            continue
        if not report.get("valid"):
            failures.append(f"{module['name']}: {report.get('errors')}")
    assert not failures, "\n".join(failures)


def test_canonical_consumer_validates(root, library_root, mncs_bin):
    consumer = os.path.join(root, "examples", "source", "library-consumer.mncs")
    result = run_mncs(mncs_bin, ["validate", consumer], library_root)
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout)["valid"]


def test_namespace_consumer_validates(root, library_root, mncs_bin):
    consumer = os.path.join(
        root, "examples", "source", "profile09-stdlib-namespace-consumer.mncs"
    )
    result = run_mncs(mncs_bin, ["validate", consumer], library_root)
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout)["valid"]


def test_generic_consumer_validates(root, library_root, mncs_bin):
    consumer = os.path.join(root, "examples", "source", "status-generic-consumer.mncs")
    result = run_mncs(mncs_bin, ["validate", consumer], library_root)
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout)["valid"]


def test_generic_status_summary_contract_executes_on_cranelift(
    root, library_root, mncs_bin, tmp_path
):
    source = os.path.join(root, "examples/source/status-generic-consumer.mncs")
    corpus = os.path.join(root, "examples/execution/status-summary-consumer-corpus.json")
    result = run_mncs(
        mncs_bin,
        [
            "experiment", "run", source,
            "--backend", "cranelift", "--corpus", corpus,
            "--output-dir", str(tmp_path / "status-summary"),
        ],
        library_root,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with open(tmp_path / "status-summary/result.json", encoding="utf-8") as handle:
        report = json.load(handle)
    assert len(report["cases"]) == 7
    assert all(
        case["status"] == "returned" and case["expectation_met"] is True
        for case in report["cases"]
    )


def test_execution_result_classification_contract_executes_on_cranelift(
    root, library_root, mncs_bin, tmp_path
):
    source = os.path.join(root, "examples/source/status-execution-result-consumer.mncs")
    corpus = os.path.join(root, "examples/execution/status-execution-result-corpus.json")
    result = run_mncs(
        mncs_bin,
        [
            "experiment", "run", source,
            "--backend", "cranelift", "--corpus", corpus,
            "--output-dir", str(tmp_path / "status-execution-result"),
        ],
        library_root,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with open(tmp_path / "status-execution-result/result.json", encoding="utf-8") as handle:
        report = json.load(handle)
    assert len(report["cases"]) == 7
    assert all(
        case["status"] == "returned" and case["expectation_met"] is True
        for case in report["cases"]
    )


def test_text_utf8_whitespace_contract_executes_on_cranelift(
    root, library_root, mncs_bin, tmp_path
):
    source = os.path.join(root, "library", "std", "text_utf8.mncs")
    corpus = os.path.join(root, "examples", "execution", "text-utf8-corpus.json")
    result = run_mncs(
        mncs_bin,
        [
            "experiment", "run", source,
            "--backend", "cranelift", "--corpus", corpus,
            "--output-dir", str(tmp_path / "text-utf8"),
        ],
        library_root,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with open(tmp_path / "text-utf8/result.json", encoding="utf-8") as handle:
        report = json.load(handle)
    whitespace_cases = [
        case for case in report["cases"]
        if case["case_id"].startswith("whitespace-")
    ]
    assert len(whitespace_cases) == 44
    assert all(
        case["status"] == "returned" and case["expectation_met"] is True
        for case in whitespace_cases
    )


def test_text_utf8_unicode_lowercase_contract_executes_on_cranelift(
    root, library_root, mncs_bin, tmp_path
):
    source = os.path.join(root, "library", "std", "text_utf8.mncs")
    corpus = os.path.join(root, "examples", "execution", "text-utf8-lowercase-corpus.json")
    result = run_mncs(
        mncs_bin,
        [
            "experiment", "run", source,
            "--backend", "cranelift", "--corpus", corpus,
            "--output-dir", str(tmp_path / "text-utf8-lowercase"),
        ],
        library_root,
    )
    result_path = tmp_path / "text-utf8-lowercase/result.json"
    report = json.loads(result_path.read_text(encoding="utf-8")) if result_path.exists() else {}
    cases = report.get("cases", [])
    failures = [
        {
            "case_id": case["case_id"],
            "status": case["status"],
            "returned": case.get("returned"),
            "expected": case.get("expected"),
        }
        for case in cases
        if case["status"] != "returned" or case["expectation_met"] is not True
    ]
    assert result.returncode == 0 and len(cases) == 12 and not failures, (
        f"exit={result.returncode}, status={report.get('status')}, "
        f"failures={failures}, stderr={result.stderr[-2000:]}"
    )
    assert report.get("status") == "UNKNOWN"
    assert report["compiler_study"]["compilation_status"] == "completed_with_unresolved_obligations"
    assert report["compiler_study"]["unresolved_obligations"]
    assert report["translation_validations"]
    assert all(
        validation["judgement"] == "PASS"
        for validation in report["translation_validations"]
    )


def test_text_utf8_unicode_tables_are_reproducible(root, tmp_path):
    rustc = shutil.which("rustc")
    if rustc is None:
        pytest.skip("rustc is required to verify generated Unicode tables")
    generator = tmp_path / "generate-unicode-lowercase"
    compiled = subprocess.run(
        [rustc, "--edition=2021", "tools/generate_unicode_lowercase.rs", "-o", str(generator)],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert compiled.returncode == 0, compiled.stderr
    checked = subprocess.run(
        [str(generator), "--check"], cwd=root, capture_output=True, text=True
    )
    assert checked.returncode == 0, checked.stderr


def test_sort_contract_executes_on_cranelift(root, library_root, mncs_bin, tmp_path):
    source = os.path.join(root, "library", "std", "sort.mncs")
    corpus = os.path.join(root, "examples", "execution", "sort-corpus.json")
    result = run_mncs(
        mncs_bin,
        [
            "experiment", "run", source,
            "--backend", "cranelift", "--corpus", corpus,
            "--output-dir", str(tmp_path / "sort"),
        ],
        library_root,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with open(tmp_path / "sort/result.json", encoding="utf-8") as handle:
        report = json.load(handle)
    cases = {case["case_id"]: case for case in report["cases"]}
    assert {
        "sort-dedup", "sort-reverse", "sort-saturated-window", "sort-edges", "sort-window64"
    } <= cases.keys()
    assert all(
        case["status"] == "returned" and case["expectation_met"] is True
        for case in cases.values()
    )


def test_relation_walk_contract_executes_on_cranelift(
    root, library_root, mncs_bin, tmp_path
):
    source = os.path.join(root, "examples/source/relation-walk-consumer.mncs")
    corpus = os.path.join(root, "examples/execution/relation-walk-corpus.json")
    result = run_mncs(
        mncs_bin,
        [
            "experiment", "run", source,
            "--backend", "cranelift", "--corpus", corpus,
            "--output-dir", str(tmp_path / "relation-walk"),
        ],
        library_root,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with open(tmp_path / "relation-walk/result.json", encoding="utf-8") as handle:
        report = json.load(handle)
    cases = {case["case_id"]: case for case in report["cases"]}
    assert {
        "duplicate-cycle-depth-frontier",
        "result-budget-truncation",
        "full-1024-node-frontier-capacity",
        "invalid-code-fails-closed",
        "empty-depth-still-resets-frontier",
    } <= cases.keys()
    assert all(
        case["status"] == "returned" and case["expectation_met"] is True
        for case in cases.values()
    )


def test_missing_library_fails_closed(root, mncs_bin):
    consumer = os.path.join(root, "examples", "source", "library-consumer.mncs")
    env = dict(os.environ)
    env.pop("MNCS_LIBRARY_PATH", None)
    env.pop("MNCS_STDLIB_BUNDLE", None)
    env["MNCS_STDLIB_ROOT"] = ""
    result = subprocess.run(
        [mncs_bin, "validate", consumer],
        capture_output=True,
        text=True,
        env=env,
    )
    combined = result.stdout + result.stderr
    assert result.returncode != 0, "import must fail without any library root"
    assert "MNE173" in combined, combined[:500]


def test_bundle_verify_roundtrip(root, mncs_bin):
    bundle = os.path.join(root, "dist", "stdlib-bundle.json")
    result = subprocess.run(
        [mncs_bin, "bundle", "verify", bundle],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("filename", ["library-consumer.mncs", "byte-utilities.mncs", "byte-search.mncs"])
def test_bundle_only_resolution(root, mncs_bin, filename):
    # No filesystem root at all: the pin alone must satisfy the import.
    consumer = os.path.join(root, "examples", "source", filename)
    env = dict(os.environ)
    env.pop("MNCS_LIBRARY_PATH", None)
    env["MNCS_STDLIB_ROOT"] = ""
    env["MNCS_STDLIB_BUNDLE"] = os.path.join(root, "dist", "stdlib-bundle.json")
    result = subprocess.run(
        [mncs_bin, "validate", consumer],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["valid"]


@pytest.mark.parametrize("module,count", [
    ("intern_map", 2), ("relation_graph", 4), ("json_jcs", 32),
])
def test_bounded_execution_cases(root, library_root, mncs_bin, tmp_path, module, count):
    """Behavioral parity only. Unresolved proof obligations remain UNKNOWN."""
    output = tmp_path / module
    corpus = module.replace("_", "-") + "-corpus.json"
    result = run_mncs(mncs_bin, [
        "experiment", "run", os.path.join(library_root, "std", module + ".mncs"),
        "--backend", "research-bytecode", "--corpus",
        os.path.join(root, "examples/execution", corpus),
        "--output-dir", str(output),
    ], library_root)
    assert result.returncode == 0, result.stderr
    report = json.loads((output / "result.json").read_text(encoding="utf-8"))
    assert report["status"] in ("PASS", "UNKNOWN")
    assert len(report["cases"]) == count
    assert all(row["status"] == "returned" and row["expectation_met"] is True
               for row in report["cases"])


@pytest.mark.parametrize("backend", ["research-bytecode", "cranelift"])
@pytest.mark.parametrize("source,name,count", [
    ("examples/source/byte-utilities.mncs", "byte-utilities", 104),
    ("examples/source/byte-search.mncs", "byte-search", 75),
    ("library/std/text_scan.mncs", "text-scan", 32),
    ("examples/source/byte-search.mncs", "search-widths", 128),
])
def test_byte_utility_contracts(root, library_root, mncs_bin, tmp_path, backend, source, name, count):
    output = tmp_path / backend
    if name == "search-widths":
        corpus = str(tmp_path / "search-widths.json")
        subprocess.run([sys.executable, os.path.join(root, "scripts/gen_byte_search.py"),
                        "--widths-output", corpus], check=True)
    else:
        corpus = os.path.join(root, "examples/execution", name + "-corpus.json")
    result = run_mncs(mncs_bin, [
        "experiment", "run", os.path.join(root, source),
        "--backend", backend, "--corpus", corpus, "--output-dir", str(output),
    ], library_root)
    assert result.returncode == 0, (result.stderr or result.stdout)[-2000:]
    report = json.loads((output / "result.json").read_text(encoding="utf-8"))
    with open(corpus, encoding="utf-8") as handle:
        expected = {case["id"] for case in json.load(handle)["cases"]}
    assert len(expected) == len(report["cases"]) == count
    assert {case["case_id"] for case in report["cases"]} == expected
    assert report["status"] in ("PASS", "UNKNOWN")
    assert not [case["case_id"] for case in report["cases"]
                if case["status"] != "returned" or case["expectation_met"] is not True]
