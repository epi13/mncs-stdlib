# Gen-10 Native MNCS Standard Library Bootstrap and Verification

`mncs-stdlib` is 100% pure MNCS with zero maintained host-language source, scripts, tests, or generators.

## Consolidated Native Modules

In addition to the existing `library/core/*.mncs`, `library/std/*.mncs`, `library/family/*.mncs`, and `library/jit/*.mncs` modules:

- `library/std/hex.mncs` (`mncs.std.hex.v1`) — hexadecimal nibble/byte encoding & decoding, 128-bit and 256-bit digest formatting (`sha256:<64 hex>`), shared by `mncs-vm` and `mncs-platform`.
- `library/std/checked_arith.mncs` (`mncs.std.checked_arith.v1`) — overflow-checked and saturating `u64`/`i64` arithmetic, division-guard multiplication overflow detection, and KiB/MiB byte scaling.
- `library/std/manifest.mncs` (`mncs.std.manifest.v1`) — profile version compatibility checks, SHA-256 module digest verification, and case-insensitive exact/prefix/fuzzy symbol discovery (replacing `tools/gen_manifest.py` and `tools/stdlib_info.py`).

## Native Verification

Run the native MNCS suites via `mncs-test gen9` (`MNCS_COMPILER_GENERATION=10`):

```bash
export MNCS_COMPILER_CHECKOUT=../mncs-compiler
export MNCS_COMPILER_GENERATION=10
../mncs-test/bin/mncs-test gen9 --dependency library/std/hex.mncs --dependency library/std/checked_arith.mncs tests/native/hex_arith_tests.mncs
../mncs-test/bin/mncs-test gen9 --dependency library/std/encoding.mncs --dependency library/std/sha256.mncs --dependency library/std/hex.mncs --dependency library/std/manifest.mncs tests/native/manifest_symbol_tests.mncs
../mncs-test/bin/mncs-test gen9 --dependency library/std/encoding.mncs --dependency library/std/sha256.mncs --dependency library/std/decimal.mncs --dependency library/std/byte_search.mncs --dependency library/std/platform.mncs tests/native/core_std_vectors_tests.mncs
```

## Minimal Dependency Closure & Standalone ELF

Individual stdlib modules compile to minimal dependency closures without pulling in the entire library. Compiling `mncs.std.manifest.v1::verify_and_query` via Gen-10 (`stage3.elf` -> transitional C11 -> `gcc -O2`) produces a 22,096-byte standalone ELF with 2,280 KiB peak RSS and 0.60 ms/call latency (1,660.8 calls/s).
