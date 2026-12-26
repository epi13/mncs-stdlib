# STDLIB-P-005 — Cranelift reports zero length for a one-byte view literal

Opened 2026-12-25. Resolved by [Language bb7082c](https://github.com/epi13/mncs-language/commit/bb7082c367a30120eacdcbef7081ed941a56144f).
The native and portable WASM backends emitted a storage offset without
the live view length. The repair preserves the existing view descriptor.

The [minimal consumer](view-literal.mncs) returns the length of the same
single byte via two constructions. Run both with [the same corpus](view-literal.json).

```bash
out=$(mktemp -d)
for backend in mncs-research-bytecode mncs-cranelift mncs-c11 mncs-llvm-ir mncs-portable-wasm-mvp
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

The follow-up reproduced the same failure on C11, LLVM IR and portable
WASM. With the repair, all five backends returned 1 for both cases.
The overall experiment result remained `UNKNOWN` on each backend.

The [search consumer](../examples/source/byte-search.mncs) now passes
empty, single-byte and multi-byte literals directly to `feed`. Regression
cases check a match across page boundaries, invalid state and counter
overflow, and a short literal with unused capacity.
