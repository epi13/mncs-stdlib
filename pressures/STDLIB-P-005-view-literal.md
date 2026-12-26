# STDLIB-P-005 — Cranelift reports zero length for a one-byte view literal

Opened 2026-12-25. Status is open. Owner is mncs-language, Cranelift
backend. Classification is a backend disagreement. Root cause is unknown.

The [minimal consumer](view-literal.mncs) returns the length of the same
single byte via two constructions. Run both with [the same corpus](view-literal.json).

```bash
out=$(mktemp -d)
for backend in research-bytecode cranelift
do
  "$MNCS_BIN" experiment run pressures/view-literal.mncs --backend "$backend" \
    --corpus pressures/view-literal.json --output-dir "$out/$backend"
done
```

| Backend | Literal length | Slice length | Overall result |
| --- | ---: | ---: | --- |
| research-bytecode | 1 | 1 | UNKNOWN |
| cranelift | 0 | 1 | FAIL |

Observed with Language CLI SHA-256
`af6feddbdae6271fac5fa73556a19e636f0c77e2b8bbf55cac83e1c75c6ea264`.
The search consumer uses exact storage with explicit slices for local
pages. This costs an extra binding and requires an explicit live range.
A zero-length page can silently drop a match or bypass the position
overflow check. Keep this failing probe separate from the passing
slice-based consumer until both constructions return 1 on both backends.

Upstream filing is deferred because this Environment session only grants
writes to mncs-stdlib. Route the two probe files to Language with the
observed backend results.
