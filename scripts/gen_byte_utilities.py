"""Emit byte-utility contracts from explicit input and expected-output vectors."""
import json
from pathlib import Path

MAX = 2**64 - 1
OUT = Path(__file__).resolve().parents[1] / "examples/execution/byte-utilities-corpus.json"


def encode(value, signed=False):
    if isinstance(value, bytes):
        return {"sequence": {"values": [{"byte": {"value": b}} for b in value]}}
    if isinstance(value, bool):
        return {"boolean": {"value": value}}
    return {"integer": {"value": value, "type": {"bits": 64, "signed": signed}}}


def case(name, function, args, expected=True):
    return {
        "id": name,
        "request": {
            "schema_version": "0.1",
            "target": {"module": "examples.byte_utilities", "function": function},
            "arguments": [encode(v, function == "render" and i == 2) for i, v in enumerate(args)],
            "step_budget": 2000000,
        },
        "expected": [encode(expected)],
    }


def vectors():
    for name, args in [
        ("empty", [b"", 0, 0, b"x", 1, 1, True, False, True]),
        ("unsigned", [b"\x80", 0, 1, b"\x7f", 0, 1, True, False, False]),
        ("prefix", [b"a", 0, 1, b"a\0", 0, 2, True, True, False]),
        ("window", [b"xa\0b", 1, 3, b"a\0", 0, 2, True, False, True]),
        ("first-difference", [b"az", 0, 2, b"ba", 0, 2, True, True, False]),
        ("reversed", [b"a", 1, 0, b"", 0, 0, False, False, False]),
        ("past-end", [b"a", 0, 1, b"x", 0, MAX, False, False, False]),
    ]:
        yield case("compare-" + name, "ordered", args)
    for name, data, offset, lines, end, after, hit, valid in [
        ("empty-field", b"", 0, False, 0, 0, False, True),
        ("empty-file", b"", 0, True, 0, 0, False, False),
        ("leading", b",a", 0, False, 0, 1, True, True),
        ("middle", b"a,,b", 2, False, 2, 3, True, True),
        ("trailing", b"a,", 2, False, 2, 2, False, True),
        ("last", b"a,b", 2, False, 3, 3, False, True),
        ("binary", b"\0\xff,", 0, False, 2, 3, True, True),
        ("bad-offset", b"x", MAX, False, 0, 0, False, False),
        ("crlf", b"a\r\nb", 0, True, 1, 3, True, True),
        ("empty-crlf", b"x\n\r\n", 2, True, 2, 4, True, True),
        ("lf", b"\n", 0, True, 0, 1, True, True),
        ("eof", b"\n", 1, True, 1, 1, False, False),
        ("bare-cr", b"x\r", 0, True, 2, 2, False, True),
        ("last-line", b"a\nb", 2, True, 3, 3, False, True),
    ]:
        yield case(name, "span", [data, offset, lines, offset if offset <= len(data) else 0,
                                  end, after, hit, valid])
    for name, data, value, digits, invalid, overflow, ok in [
        ("empty", b"", 0, 0, False, False, False),
        ("zero", b"0", 0, 1, False, False, True),
        ("padded", b"00042", 42, 5, False, False, True),
        ("max", b"18446744073709551615", MAX, 20, False, False, True),
        ("too-large", b"18446744073709551616x", 0, 19, False, True, False),
        ("negative", b"-1", 0, 0, True, False, False),
        ("space", b"1 2", 0, 1, True, False, False),
        ("nul", b"12\0003", 0, 2, True, False, False),
        ("non-ascii", b"\xff", 0, 0, True, False, False),
    ]:
        for split in range(len(data) + 1):
            yield case(f"{name}-{split}", "number", [data, split, value, digits, invalid, overflow, ok])
    for start, end in [(2, 1), (0, 3), (MAX, MAX)]:
        yield case(f"invalid-{start}", "invalid_range", [b"xy", start, end])
    for used in [1022, 1023, 1024, MAX]:
        yield case(f"used-{used}", "capacity", [used, used == 1022])
    yield case("extremes", "render", [b"\xff", MAX, -(2**63)], b"\xff18446744073709551615,-9223372036854775808")
    yield case("zeros", "render", [b"", 0, 0], b"0,0")
    yield case("normalize", "normalize", [b"id,00042,x"], b"id=42")
    yield case("bad-number", "normalize", [b"id,1x"], b"")
    yield case("missing", "normalize", [b"id"], b"")
    yield case("wrapped", "window", [b"b", MAX, 2], False)
    yield case("empty-outside", "window", [b"", 1, 0], False)
    yield case("exact", "window", [b"xab", 1, 2])
    yield case("clamped", "suffix", [b"xab", MAX])
    yield case("short", "suffix", [b"a", MAX], False)


if __name__ == "__main__":
    corpus = {"schema_version": "0.1", "name": "byte-utilities", "cases": list(vectors())}
    OUT.write_text(json.dumps(corpus, indent=1) + "\n", encoding="utf-8")
