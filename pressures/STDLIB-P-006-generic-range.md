# STDLIB-P-006 — Generic subrange iteration loses the profile bound

Opened 2026-12-25. Status is open. Owner is mncs-language, elaboration.
The [minimal probe](generic-range.mncs) specializes a generic traversal to
64 bytes in profile 0.13. The generic slice fails validation with MNE182
at the iteration domain. An equivalent concrete slice validates.

```bash
"$MNCS_BIN" validate pressures/generic-range.mncs
out=$(mktemp -d)
sed 's/count<N: Nat>/count/;s/up_to N/up_to 64/;s/count<64>/count/' \
  pressures/generic-range.mncs > "$out/concrete.mncs"
"$MNCS_BIN" validate "$out/concrete.mncs"
```

Observed with the Language binary recorded in [STDLIB-P-005](STDLIB-P-005-view-literal.md).
The cursor and decimal parser use an exact 1024-byte zero sequence as
the iteration domain and index the original input directly. This keeps
the existing profile ceiling and avoids revisiting the prefix. The cost
is an extra fixed local whose storage optimization depends on the backend.
Replace it with direct generic slice traversal when the probe validates
and the byte utility contracts still execute within their budgets.

Upstream filing is deferred because this Environment session only grants
writes to mncs-stdlib. Route the probe to Language for bound propagation.
