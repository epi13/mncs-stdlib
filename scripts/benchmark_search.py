"""Measure verified native steps and compare individual vs batched symbol queries.

Run from a checkout with MNCS_BIN set. Pass --library PATH to measure the
same workload against another stdlib library directory. Timings include
Python startup and verification. The native step counts are backend-specific.
"""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

from gen_byte_utilities import case

ROOT = Path(__file__).resolve().parents[1]
TERMS = ["parse_u64", "put", "", "nonexisting", "valid", "find", "ok", "start"]


def corpus():
    cases = [
        case("late-field", "field", [b"x" * 1018 + b"foo,b!", 1018], 1021),
        case("short-number", "number", [b"x" * 1018 + b"000123", 1018], 123),
        case("whole-number", "number", [b"123", 0], 123),
        case("early", "find", [b"abcd" + b"z" * 60, b"abcd"], True),
        case("miss", "find", [b"z" * 64, b"abcd"], False),
        case("late", "find", [b"z" * 60 + b"abcd", b"abcd"], True),
        case("partial", "find", [b"a" * 64, b"abcd"], False),
    ]
    for item in cases:
        item["request"]["target"]["module"] = "examples.search_cost"
    return {"schema_version": "0.1", "name": "search-cost", "cases": cases}


def native_cost(binary, library):
    env = dict(os.environ, MNCS_LIBRARY_PATH=str(library.resolve()))
    env.pop("MNCS_STDLIB_BUNDLE", None)
    env.pop("MNCS_STDLIB_ROOT", None)
    inputs = corpus()
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "inputs.json"
        path.write_text(json.dumps(inputs), encoding="utf-8")
        out = Path(temp) / "report"
        subprocess.run([
            binary, "experiment", "run", ROOT / "examples/source/search-cost.mncs",
            "--backend", "research-bytecode", "--corpus", path, "--output-dir", out,
        ], check=True, env=env, stdout=subprocess.DEVNULL)
        report = json.loads((out / "result.json").read_text(encoding="utf-8"))
    rows = report["cases"]
    if (report["status"] not in ("PASS", "UNKNOWN")
            or sorted(r["case_id"] for r in rows) != sorted(c["id"] for c in inputs["cases"])
            or any(r["status"] != "returned" or r["expectation_met"] is not True for r in rows)):
        raise SystemExit("native results do not match the benchmark contracts")
    return {"status": report["status"], "steps": {r["case_id"]: r["steps"] for r in rows}}


def time_queries(repeats):
    def query(*terms):
        return json.loads(subprocess.check_output([
            sys.executable, ROOT / "tools/stdlib_info.py", "--json", "symbols", *terms,
        ]))

    def separate():
        return [{"term": term, **query(term)} for term in TERMS]

    methods = {"separate": separate, "batch": lambda: query(*TERMS)}
    samples = {name: [] for name in methods}
    expected = separate()
    for i in range(repeats):
        for name in (list(methods) if i % 2 == 0 else list(reversed(methods))):
            start = time.perf_counter_ns()
            actual = methods[name]()
            elapsed_ms = (time.perf_counter_ns() - start) / 1e6
            if actual != expected:
                raise SystemExit(f"{name} results changed during timing")
            samples[name].append(elapsed_ms)
    return {name: round(statistics.median(values), 2) for name, values in samples.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, default=ROOT / "library")
    parser.add_argument("--repeats", type=int, default=5, help="use zero to skip CLI timing")
    args = parser.parse_args()
    if args.repeats < 0:
        parser.error("--repeats must be nonnegative")
    binary = os.environ.get("MNCS_BIN", ROOT.parent / "mncs-language/target/release/mncs")
    result = {"native": native_cost(binary, args.library)}
    if args.repeats:
        result["symbol_queries_median_ms"] = time_queries(args.repeats)
    print(json.dumps(result, indent=2))
