# STDLIB-P-006 — Generic subrange iteration loses the profile bound

Opened 2026-12-25. Resolved by [Language bb7082c](https://github.com/epi13/mncs-language/commit/bb7082c367a30120eacdcbef7081ed941a56144f).
The [minimal probe](generic-range.mncs) specializes a generic traversal to
64 bytes in profile 0.13. The generic slice failed validation with MNE182
at the iteration domain. An equivalent concrete slice validated.

```bash
"$MNCS_BIN" validate pressures/generic-range.mncs
out=$(mktemp -d)
sed 's/count<N: Nat>/count/;s/up_to N/up_to 64/;s/count<64>/count/' \
  pressures/generic-range.mncs > "$out/concrete.mncs"
"$MNCS_BIN" validate "$out/concrete.mncs"
```

Observed with the Language binary recorded in [STDLIB-P-005](STDLIB-P-005-view-literal.md).

The original and concrete probes now both validate. A subrange retains
its source Nat until specialization checks the defining profile ceiling.
Language regression tests accept 1024 and reject 1025 for a profile
0.13 definition imported by a profile 0.19 caller.

The cursor and decimal parser now iterate the requested subrange
directly. Both 1024-byte zero-filled iteration domains have been removed.
The [byte contracts](../examples/source/byte-search.mncs) exercise a
short literal, an empty suffix, an out-of-bounds offset and a field near
the profile limit. See the [step counts](../README.md#measuring-search-costs).
