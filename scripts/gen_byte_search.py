"""Generate split-page contracts from explicit search outcomes."""
import argparse
import json
from pathlib import Path
import random

from gen_byte_utilities import MAX, OUT, encode


def case(name, function, args, expected=True, budget=200000):
    return {
        "id": name,
        "request": {
            "schema_version": "0.1",
            "target": {"module": "examples.byte_search", "function": function},
            "arguments": [encode(v) for v in args],
            "step_budget": budget,
        },
        "expected": [encode(expected, signed=function == "literal")],
    }


def vectors():
    for name, pattern, data, folded, first, count in [
        ("empty-input", b"a", b"", False, 0, 0),
        ("overlap", b"aba", b"zababa", False, 1, 2),
        ("repeat", b"aa", b"aaaaa", False, 0, 4),
        ("binary", b"\x00\xff", b"\xff\x00\xff\x00\xff", False, 1, 2),
        ("exact", b"aBc", b"Abc aBc", False, 4, 1),
        ("fold", b"aBc", b"Abc aBc", True, 0, 2),
        ("fold-binary", b"\xc0A", b"\xe0a\xc0a", True, 2, 1),
        ("short", b"abcd", b"abc", False, 0, 0),
        ("one", b"x", b"YxXx", True, 1, 3),
        ("fallback", b"aab", b"aaaab", False, 2, 1),
    ]:
        for i in range(len(data) + 1):
            yield case(f"{name}-{i}", "stream", [pattern, data[:i], data[i:], folded, first, count])
    yield case("high-bit", "stream", [b"z"*64, b"x"+b"z"*63, b"zz", False, 1, 2])
    yield case("all-bytes", "stream", [b"\x7f\x80", bytes(range(128)), bytes(range(128, 256)), False, 127, 1])
    yield case("empty-pattern", "rejected", [b"", 0, 0])
    yield case("counter-overflow", "rejected", [b"A", MAX, 1])
    yield case("invalid-count", "rejected", [b"A", 2, 3])
    yield case("three-pages", "long_stream", [b"ABCD"])
    yield case("literal-ranges", "literal_ranges", [])
    # Budgets guard against rescanning the entire input for a short span.
    yield case("late-range", "late_range", [], budget=2000)
    for name, data, live, size, expected in [
        ("clamp", b"xabcd", MAX, 4, 1),
        ("hidden", b"xabcd", 4, 4, -1),
        ("overlong", b"abcdx", 5, MAX, -1),
        ("empty-view", b"", 0, 0, -1),
        ("empty-needle", b"x", 0, 0, 0),
        ("single", b"xax", 3, 1, 1),
        ("pair", b"aaab", 4, 2, 2),
        ("interior", b"axcdabcd", 8, 4, 4),
        ("first", b"abcdabcd", 8, 4, 0),
        ("last", b"x"*60+b"abcd", 64, 4, 60),
        ("absent", b"x"*64, 64, 4, -1),
    ]:
        yield case("find-" + name, "literal", [data, live, size], expected, budget=5000)


def widths():
    """Differential checks at every bit position, including the high bit."""
    rng = random.Random(1225)
    for width in range(1, 65):
        pattern = rng.randbytes(width)
        for folded in (True, False):
            first = pattern.swapcase() if folded else pattern
            raw = rng.randbytes(13) + first + rng.randbytes(9) + pattern
            data = raw.lower() if folded else raw
            key = pattern.lower() if folded else pattern
            hits = [i for i in range(len(data)) if data.startswith(key, i)]
            split = rng.randint(max(0, len(raw) - 128), min(len(raw), 128))
            yield case(f"binary-{width}-{folded}", "stream",
                       [pattern, raw[:split], raw[split:], folded, hits[0], len(hits)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--widths-output", type=Path,
                        help="emit the larger all-widths oracle in a temporary test directory")
    args = parser.parse_args()
    if args.widths_output:
        path, name, cases = args.widths_output, "search-widths", widths()
    else:
        path, name, cases = OUT.with_name("byte-search-corpus.json"), "byte-search", vectors()
    corpus = {"schema_version": "0.1", "name": name, "cases": list(cases)}
    path.write_text(json.dumps(corpus, indent=1) + "\n", encoding="utf-8")
