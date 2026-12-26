#!/usr/bin/env python3
"""Generate the byte-exact RFC 8785 Canonical JSON (JCS) corpus for mncs.std.json_jcs.v1.

Expected outputs are computed by an independent pure-Python RFC 8785 oracle
(RFC 8785 §3.2.2.2 string escaping, §3.2.3 UTF-16 code-unit sorting, canonical
integers, and strict UTF-8 / container / capacity failure checks).
Run from the repository root:

    python3 scripts/gen_json_jcs_corpus.py
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "examples", "execution")

MODULE = "mncs.std.json_jcs.v1"

REC_KEY_CMP = (
    f"mncs:0.2:record-type:{MODULE}::KeyCompareOut"
    "::order%3Ai64%3Bvalid%3Abool%3B"
)
REC_PROBE = (
    f"mncs:0.2:record-type:{MODULE}::JcsProbeOut"
    "::closed%3Abool%3Blen%3Au64%3Bok%3Abool%3Bprefix%3A%5Bbyte%3B%20256%5D%3B"
)
REC_EMITTED = (
    f"mncs:0.2:record-type:{MODULE}::JcsEmitted"
    "::closed%3Abool%3Blen%3Au64%3Bok%3Abool%3B"
)
REC_FIELD = (
    f"mncs:0.2:record-type:{MODULE}::JcsField"
    "::bool_val%3Abool%3Bint_val%3Ai64%3Bkey%3A%5Bbyte%3B%2064%5D"
    "%3Bkey_len%3Au64%3Bkind%3Au64%3Buint_val%3Au64"
    "%3Bval_bytes%3A%5Bbyte%3B%20128%5D%3Bval_len%3Au64%3B"
)


# --- Independent Python RFC 8785 JCS oracle ---

def jcs_escape_string(s: str) -> bytes:
    """RFC 8785 §3.2.2.2 canonical string serialization."""
    out = bytearray(b'"')
    for ch in s:
        cp = ord(ch)
        if cp == 0x08:
            out.extend(b'\\b')
        elif cp == 0x09:
            out.extend(b'\\t')
        elif cp == 0x0A:
            out.extend(b'\\n')
        elif cp == 0x0C:
            out.extend(b'\\f')
        elif cp == 0x0D:
            out.extend(b'\\r')
        elif cp == 0x22:
            out.extend(b'\\"')
        elif cp == 0x5C:
            out.extend(b'\\\\')
        elif cp < 0x20:
            out.extend(f"\\u{cp:04x}".encode("ascii"))
        else:
            out.extend(ch.encode("utf-8"))
    out.append(ord('"'))
    return bytes(out)


def jcs_utf16_sort_key(s: str) -> bytes:
    """RFC 8785 §3.2.3 UTF-16BE code-unit sort key."""
    return s.encode("utf-16-be")


def jcs_compare_utf16(a_bytes: bytes, b_bytes: bytes):
    try:
        a = a_bytes.decode("utf-8")
        b = b_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return (0, False)
    ka = jcs_utf16_sort_key(a)
    kb = jcs_utf16_sort_key(b)
    if ka < kb:
        return (-1, True)
    if ka > kb:
        return (1, True)
    return (0, True)


def jcs_serialize_object(entries) -> bytes:
    """entries: list of (key_str, kind, value) where kind in null/bool/int/uint/str/raw."""
    sorted_entries = sorted(entries, key=lambda item: jcs_utf16_sort_key(item[0]))
    keys = [k for k, _, _ in sorted_entries]
    assert len(keys) == len(set(keys)), "duplicate keys"
    parts = []
    for k, kind, val in sorted_entries:
        kb = jcs_escape_string(k)
        if kind == "null":
            vb = b"null"
        elif kind == "bool":
            vb = b"true" if val else b"false"
        elif kind == "int":
            vb = str(val).encode("ascii")
        elif kind == "uint":
            vb = str(val).encode("ascii")
        elif kind == "str":
            vb = jcs_escape_string(val)
        elif kind == "raw":
            vb = val
        else:
            raise ValueError(kind)
        parts.append(kb + b":" + vb)
    return b"{" + b",".join(parts) + b"}"


# --- MNCS JSON value builders ---

def byte_val(v):
    return {"byte": {"value": v}}


def u64_val(v):
    return {"integer": {"value": v, "type": {"bits": 64, "signed": False}}}


def i64_val(v):
    return {"integer": {"value": v, "type": {"bits": 64, "signed": True}}}


def bool_val(v):
    return {"boolean": {"value": v}}


def exact_bytes(data: bytes, width: int):
    assert len(data) <= width, (len(data), width)
    return {
        "sequence": {
            "values": [byte_val(b) for b in data] + [byte_val(0)] * (width - len(data))
        }
    }


def make_field(key_bytes: bytes, kind: str, value=None, key_len_override=None):
    kind_code = {"null": 0, "bool": 1, "int": 2, "uint": 3, "str": 4, "raw": 5}[kind]
    bval = bool(value) if kind == "bool" else False
    ival = int(value) if kind == "int" else 0
    uval = int(value) if kind == "uint" else 0
    if kind == "str":
        vbytes = value.encode("utf-8") if isinstance(value, str) else value
    elif kind == "raw":
        vbytes = value
    else:
        vbytes = b""
    klen = len(key_bytes) if key_len_override is None else key_len_override
    return {
        "record": {
            "type_identity": REC_FIELD,
            "name": "JcsField",
            "fields": [
                ["bool_val", bool_val(bval)],
                ["int_val", i64_val(ival)],
                ["key", exact_bytes(key_bytes, 64)],
                ["key_len", u64_val(klen)],
                ["kind", u64_val(kind_code)],
                ["uint_val", u64_val(uval)],
                ["val_bytes", exact_bytes(vbytes, 128)],
                ["val_len", u64_val(len(vbytes))],
            ],
        }
    }


def pad_fields(fields, width):
    blank = make_field(b"", "null")
    assert len(fields) <= width
    return {"sequence": {"values": list(fields) + [blank] * (width - len(fields))}}


def expect_key_cmp(order: int, valid: bool):
    return {
        "record": {
            "type_identity": REC_KEY_CMP,
            "name": "KeyCompareOut",
            "fields": [
                ["order", i64_val(order)],
                ["valid", bool_val(valid)],
            ],
        }
    }


def expect_probe(expected: bytes, closed=True, ok=True, length=None):
    actual_len = len(expected) if length is None else length
    prefix = expected[:256]
    return {
        "record": {
            "type_identity": REC_PROBE,
            "name": "JcsProbeOut",
            "fields": [
                ["closed", bool_val(closed)],
                ["len", u64_val(actual_len)],
                ["ok", bool_val(ok)],
                ["prefix", exact_bytes(prefix, 256)],
            ],
        }
    }


def expect_emitted(length: int, closed: bool, ok: bool):
    return {
        "record": {
            "type_identity": REC_EMITTED,
            "name": "JcsEmitted",
            "fields": [
                ["closed", bool_val(closed)],
                ["len", u64_val(length)],
                ["ok", bool_val(ok)],
            ],
        }
    }


def case(case_id, function, arguments, expected, step_budget=8_000_000):
    return {
        "id": case_id,
        "request": {
            "schema_version": "0.1",
            "target": {"module": MODULE, "function": function},
            "arguments": list(arguments),
            "step_budget": step_budget,
        },
        "expected": [expected],
    }


cases = []

# 1. RFC 8785 §3.2.2.2 string escaping cases
escape_vectors = [
    ("escape-controls-named", '\b\t\n\f\r"\\/'),
    ("escape-controls-hex", "\x00\x01\x07\x0b\x0e\x1f"),
    ("escape-utf8-verbatim", "café € 中文 😀 \x7f /ok"),
    ("escape-empty", ""),
]
for cid, text in escape_vectors:
    raw = text.encode("utf-8")
    expected_bytes = jcs_escape_string(text)
    cases.append(
        case(
            cid,
            "candidate_escape_string",
            [exact_bytes(raw, 64), u64_val(len(raw))],
            expect_probe(expected_bytes, closed=True, ok=True),
        )
    )

# Invalid UTF-8 strings must fail closed (ok = false)
invalid_utf8_vectors = [
    ("reject-invalid-utf8-continuation", b"\x80abc"),
    ("reject-invalid-utf8-overlong", b"\xc0\xaf"),
    ("reject-invalid-utf8-surrogate", b"\xed\xa0\x80"),
    ("reject-invalid-utf8-truncated", b"\xe2\x82"),
    ("reject-invalid-utf8-above-max", b"\xf4\x90\x80\x80"),
]
for cid, raw in invalid_utf8_vectors:
    cases.append(
        case(
            cid,
            "candidate_escape_string",
            [exact_bytes(raw, 64), u64_val(len(raw))],
            expect_probe(b"", closed=False, ok=False, length=0),
        )
    )

# 2. RFC 8785 §3.2.3 UTF-16 key comparator (including UTF-16 vs UTF-8 divergence!)
cmp_vectors = [
    ("cmp-ascii-lt", b"alpha", b"beta"),
    ("cmp-prefix-lt", b"abc", b"abcd"),
    ("cmp-equal-utf8", "café😀".encode("utf-8"), "café😀".encode("utf-8")),
    # CRITICAL RFC 8785 test: U+1F600 (UTF-16 0xD83D 0xDE00) < U+E000 (UTF-16 0xE000)
    # even though in UTF-8 bytes 0xEE 0x80 0x80 < 0xF0 0x9F 0x98 0x80!
    ("cmp-utf16-emoji-before-e000", "😀".encode("utf-8"), "\ue000".encode("utf-8")),
    ("cmp-utf16-e000-after-emoji", "\ue000".encode("utf-8"), "😀".encode("utf-8")),
    ("cmp-utf16-d7ff-before-emoji", "\ud7ff".encode("utf-8"), "😀".encode("utf-8")),
    ("cmp-utf16-supplementary-low-surrogate", "😀".encode("utf-8"), "😁".encode("utf-8")),
    ("cmp-utf16-max-unicode-before-ffff", "\U0010ffff".encode("utf-8"), "\uffff".encode("utf-8")),
    ("cmp-invalid-utf8-key", b"\xed\xa0\x80", b"a"),
]
for cid, a_raw, b_raw in cmp_vectors:
    exp_order, exp_valid = jcs_compare_utf16(a_raw, b_raw)
    cases.append(
        case(
            cid,
            "candidate_compare_utf16",
            [exact_bytes(a_raw, 64), u64_val(len(a_raw)), exact_bytes(b_raw, 64), u64_val(len(b_raw))],
            expect_key_cmp(exp_order, exp_valid),
        )
    )

# 3. RFC 8785 §3.2.3 sorted object emission (including RFC 8785 Section 3.2.3 test keys!)
rfc8785_entries = [
    ("\ue000", "int", 1),
    ("😀", "str", "grin"),
    ("\ud7ff", "bool", True),
    ("\uffff", "null", None),
    ("\r", "uint", 18446744073709551615),
    ("€", "int", -42),
    ("\x80", "bool", False),
    ("1", "str", 'a"b\\c\n\t\x00'),
]
rfc8785_fields = [make_field(k.encode("utf-8"), kind, val) for k, kind, val in rfc8785_entries]
rfc8785_expected = jcs_serialize_object(rfc8785_entries)
cases.append(
    case(
        "sorted-object-rfc8785-utf16-order",
        "candidate_emit_sorted",
        [pad_fields(rfc8785_fields, 8), u64_val(len(rfc8785_fields))],
        expect_probe(rfc8785_expected, closed=True, ok=True),
    )
)

# Empty object
cases.append(
    case(
        "sorted-object-empty",
        "candidate_emit_sorted",
        [pad_fields([], 8), u64_val(0)],
        expect_probe(b"{}", closed=True, ok=True),
    )
)

# Duplicate key rejection
dup_fields = [
    make_field(b"beta", "int", 1),
    make_field(b"alpha", "int", 2),
    make_field(b"beta", "int", 3),
]
cases.append(
    case(
        "sorted-object-reject-duplicate-key",
        "candidate_emit_sorted",
        [pad_fields(dup_fields, 8), u64_val(3)],
        expect_probe(b"", closed=False, ok=False, length=0),
    )
)

# Invalid UTF-8 key rejection in sorted object
bad_key_fields = [
    make_field(b"good", "int", 1),
    make_field(b"\xffbad", "int", 2),
]
cases.append(
    case(
        "sorted-object-reject-invalid-utf8-key",
        "candidate_emit_sorted",
        [pad_fields(bad_key_fields, 8), u64_val(2)],
        expect_probe(b"", closed=False, ok=False, length=0),
    )
)

# Nested sorted object inside outer sorted object
inner_entries = [("z", "bool", False), ("a", "int", -7), ("m", "str", "hi\n")]
inner_bytes = jcs_serialize_object(inner_entries)
outer_entries = [
    ("version", "uint", 2),
    ("alpha", "null", None),
    ("nested", "raw", inner_bytes),
]
outer_expected = jcs_serialize_object(outer_entries)
cases.append(
    case(
        "nested-sorted-object",
        "candidate_nested_sorted",
        [
            pad_fields([make_field(k.encode("utf-8"), kind, val) for k, kind, val in inner_entries], 4),
            u64_val(len(inner_entries)),
            pad_fields([
                make_field(b"version", "uint", 2),
                make_field(b"alpha", "null", None),
            ], 4),
            u64_val(2),
            exact_bytes(b"nested", 64),
            u64_val(6),
        ],
        expect_probe(outer_expected, closed=True, ok=True),
    )
)

# 4. Canonical integers including i64::MIN, i64::MAX, u64::MAX, and -0 -> 0
cases.append(
    case(
        "canonical-integers-extremes-and-neg-zero",
        "candidate_ints",
        [i64_val(-9223372036854775808), i64_val(9223372036854775807), u64_val(18446744073709551615), bool_val(True)],
        expect_probe(b"[-9223372036854775808,9223372036854775807,18446744073709551615,0]", closed=True, ok=True),
    )
)
cases.append(
    case(
        "canonical-integers-zero-neg-one",
        "candidate_ints",
        [i64_val(0), i64_val(-1), u64_val(0), bool_val(False)],
        expect_probe(b"[0,-1,0,0]", closed=True, ok=True),
    )
)

# 5. Scalable 4096-byte capacity (>1024 bytes succeeds; >4096 bytes fails closed)
chunk64 = b"x" * 64
# 20 items: '[' + 20 * 66 + 19 commas + ']' = 1341 bytes (> 1024, fits in 4096)
cases.append(
    case(
        "capacity-above-1024-succeeds",
        "candidate_large_capacity",
        [exact_bytes(chunk64, 64), u64_val(20)],
        expect_emitted(1 + 20 * 66 + 19 + 1, closed=True, ok=True),
        step_budget=8_000_000,
    )
)
# 62 items: 1 + 62*66 + 61 + 1 = 4155 > 4096 -> fails closed (len stops at 4096, ok = false)
cases.append(
    case(
        "capacity-above-4096-fails-closed",
        "candidate_large_capacity",
        [exact_bytes(chunk64, 64), u64_val(62)],
        expect_emitted(4096, closed=False, ok=False),
        step_budget=8_000_000,
    )
)

# 6. Container state machine failure modes
for mode, name in [
    (0, "error-stray-end-object"),
    (1, "error-mismatched-object-end-array"),
    (2, "error-dangling-key"),
    (3, "error-key-in-array"),
    (4, "error-two-root-values"),
]:
    if mode == 0:
        exp_len = 0
        exp_closed = False
    elif mode == 1:
        exp_len = 1
        exp_closed = False
    elif mode == 2:
        exp_len = 5
        exp_closed = False
    elif mode == 3:
        exp_len = 1
        exp_closed = False
    else:
        exp_len = 1
        exp_closed = True
    cases.append(
        case(
            name,
            "candidate_container_errors",
            [u64_val(mode)],
            expect_emitted(exp_len, closed=exp_closed, ok=False),
        )
    )

corpus = {"schema_version": "0.1", "name": "json-jcs", "cases": cases}

with open(os.path.join(OUT, "json-jcs-corpus.json"), "w", encoding="utf-8") as handle:
    json.dump(corpus, handle, indent=1)
    handle.write("\n")

print(f"wrote {len(cases)} json-jcs cases")
