# MNCS standard library — module catalog

This tree is the library itself: 75 MNCS modules, semantically
authoritative at the MNCS level. Consumers bind to these modules by
identity and bounded agreement, never by re-implementing the same
helpers ad hoc.

## Layout

```text
library/
  core/         foundational total operations (status lattice, boolean
                algebra, ordering/selection, bounded lineage, bounded
                sequences, byte/mask/vector/partition primitives,
                version envelopes, proof kernel vocabulary,
                image/vision observer pipeline)
  std/          portable abstractions over core: text/JSON, encoding,
                collections, algorithms, numerics, task/scope/channel,
                clock, hashing, terminal parsing, platform vocabulary,
                application/process effects
  family/       family-governance vocabulary, HOSTED TRANSIENTLY
                (see ARCHITECTURE.md; long-term owner undecided)
  jit/          JIT execution vocabulary per RFC 0048, HOSTED
                TRANSIENTLY (may migrate toward compiler/runtime)
  capability/   RESERVED, empty until its language features exist
```

Layering: `core` imports `core` only, acyclic; `std` imports `core`/`std`;
`family`/`jit` import `core` only (plus `jit` internal). Enforced by
`tests/test_modules.py`. One module per file.

## Modules

Profiles are the compatibility unit: each module declares the lowest
source profile it needs. Descriptions are the modules' own header
lines; the manifest (`stdlib-manifest.json`) is the machine-readable
form of this table.

| File | Module | Profile | Contents |
| --- | --- | --- | --- |
| `core/bounds.mncs` | `mncs.core.bounds.v1` | 0.5 | mncs.core.bounds — a second scalar bounds vocabulary used to pressure the Profile 0.9 namespace rules. Its clamp has the same name as the ordering |
| `core/bytes.mncs` | `mncs.core.bytes.v1` | 0.7 | mncs.core.bytes — byte-oriented primitives for fingerprints and encodings. |
| `core/contracts.mncs` | `mncs.core.contracts.v1` | 0.13 | mncs.core.contracts — executable semantic-contract vocabulary. |
| `core/geometry.mncs` | `mncs.core.geometry.v1` | 0.13 | mncs.core.geometry — typed spatial primitives for machine-native layout. |
| `core/identity.mncs` | `mncs.core.identity.v1` | 0.13 | mncs.core.identity — bounded opaque digest values. |
| `core/image.mncs` | `mncs.core.image.v1` | 0.13 | mncs.core.image — bounded grayscale images and deterministic pixel ops. |
| `core/lineage.mncs` | `mncs.core.lineage.v1` | 0.10 | mncs.core.lineage — total parent/child relations for bounded identities. |
| `core/logic.mncs` | `mncs.core.logic.v1` | 0.13 | mncs.core.logic — total boolean algebra helpers. |
| `core/mask.mncs` | `mncs.core.mask.v1` | 0.8 | mncs.core.mask — logical predicate composition over four bounded lanes. |
| `core/numeric.mncs` | `mncs.core.numeric.v1` | 0.8 | mncs.core.numeric — small integer-vector numeric kernels. |
| `core/ordering.mncs` | `mncs.core.ordering.v1` | 0.5 | mncs.core.ordering — comparison-based selection over signed integers. |
| `core/partition.mncs` | `mncs.core.partition.v1` | 0.8 | mncs.core.partition.v1 — bounded weighted integer partitioning. |
| `core/proof_admit.mncs` | `mncs.core.proof_admit.v1` | 0.13 | mncs.core.proof_admit.v1 — authoritative tranche-0.2 proof admission and binding (RFC 0007 hardening pass). |
| `core/proof_check.mncs` | `mncs.core.proof_check.v1` | 0.10 | mncs.core.proof_check.v1 — the MNCS-native RFC 0007 proof kernel (tranche 0.1). |
| `core/proof_dep.mncs` | `mncs.core.proof_dep.v2` | 0.10 | mncs.core.proof_dep.v2 — the MNCS-native RFC 0007 proof kernel, tranche 0.2. |
| `core/proof_term.mncs` | `mncs.core.proof_term.v1` | 0.10 | mncs.core.proof_term.v1 — canonical flat vocabulary for the RFC 0007 proof core. |
| `core/random.mncs` | `mncs.core.random.v1` | 0.6 | mncs.core.random — deterministic byte/integer random streams. |
| `core/result.mncs` | `mncs.core.result.v1` | 0.6 | mncs.core.result — the standard Result shape with a real reason payload. |
| `core/sequences.mncs` | `mncs.core.sequences.v1` | 0.13 | mncs.core.sequences — reusable operations over bounded sequences. |
| `core/status.mncs` | `mncs.core.status.v1` | 0.13 | mncs.core.status — authoritative MNCS status/evidence-dominance lattice. |
| `core/vector.mncs` | `mncs.core.vector.v1` | 0.8 | mncs.core.vector — small, portable integer-vector building blocks. |
| `core/version.mncs` | `mncs.core.version.v1` | 0.6 | mncs.core.version — canonical version identities and compatibility envelopes. |
| `core/vision.mncs` | `mncs.core.vision.v1` | 0.13 | mncs.core.vision — MNCS-native visual observer: pixels to scene graphs. |
| `std/ansi.mncs` | `mncs.std.ansi.v1` | 0.8 | mncs.std.ansi.v1 — bounded ANSI/VT semantic parsing. |
| `std/budget.mncs` | `mncs.std.budget.v1` | 0.6 | Total cumulative resource admission with overflow-safe repeated charges. |
| `std/application.mncs` | `mncs.std.application.v1` | 0.16 | mncs.std.application — the reusable typed application-entry contract. |
| `std/byte_cursor.mncs` | `mncs.std.byte_cursor.v1` | 0.13 | Half-open field and line spans over bounded byte views. |
| `std/byte_search.mncs` | `mncs.std.byte_search.v1` | 0.13 | Overlapping, cross-page Shift-And byte search with optional ASCII folding. |
| `std/byte_writer.mncs` | `mncs.std.byte_writer.v1` | 0.14 | Atomic byte and integer appends for application output. |
| `std/decimal.mncs` | `mncs.std.decimal.v1` | 0.13 | Incremental checked unsigned decimal parsing. |
| `std/channel.mncs` | `mncs.std.channel.v1` | 0.13 | mncs.std.channel — deterministic bounded-channel contracts. |
| `std/checked_arith.mncs` | `mncs.std.checked_arith.v1` | 0.19 | Checked and saturating integer arithmetic. |
| `std/chunk.mncs` | `mncs.std.chunk.v1` | 0.13 | mncs.std.chunk — bounded chunk cursors with cross-chunk span identities. |
| `std/clock.mncs` | `mncs.std.clock.v1` | 0.10 | mncs.std.clock — relational wall-clock comparisons over u64 epoch milliseconds (HARNESS-PRESSURE-005). |
| `std/encoding.mncs` | `mncs.std.encoding.v1` | 0.13 | mncs.std.encoding — canonical big-endian byte encodings for scalar values. |
| `std/fixed.mncs` | `mncs.std.fixed.v1` | 0.6 | mncs.std.fixed — blessed milli-scale decimal scores. |
| `std/fnv1a.mncs` | `mncs.std.fnv1a.v1` | 0.13 | mncs.std.fnv1a — bounded, generic FNV-1a byte folding. |
| `std/hex.mncs` | `mncs.std.hex.v1` | 0.19 | Hexadecimal decoding and digest formatting. |
| `std/json.mncs` | `mncs.std.json.v1` | 0.13 | mncs.std.json — bounded JSON recognition. |
| `std/json_cursor.mncs` | `mncs.std.json_cursor.v1` | 0.10 | Bounded token spans plus strict streaming validation that reuses UTF-8 and escape checks. |
| `std/json_emit.mncs` | `mncs.std.json_emit.v1` | 0.13 | mncs.std.json_emit — bounded canonical JSON emission. |
| `std/json_jcs.mncs` | `mncs.std.json_jcs.v1` | 0.19 | Bounded UTF-16 key ordering, escaping and integer JSON emission. |
| `std/intern_map.mncs` | `mncs.std.intern_map.v1` | 0.13 | Bounded string interning and integer lookup. |
| `std/relation_graph.mncs` | `mncs.std.relation_graph.v1` | 0.13 | Bounded graph traversal, transpose and join. |
| `std/json_projection.mncs` | `mncs.std.json_projection.v1` | 0.13 | mncs.std.json.projection — bounded raw key/value projections. |
| `std/json_stream.mncs` | `mncs.std.json_stream.v1` | 0.13 | mncs.std.json_stream — scalar structural JSON stream state. |
| `std/manifest.mncs` | `mncs.std.manifest.v1` | 0.19 | Digest, profile and symbol matching contracts. |
| `std/platform.mncs` | `mncs.std.platform.v1` | 0.6 | mncs.std.platform — portable finite-domain platform vocabulary. |
| `std/process.mncs` | `mncs.std.process.v1` | 0.19 | mncs.std.process — the reusable typed explicit-argv process effect with bounded multi-chunk stdin and opt-in paged output. |
| `std/relation.mncs` | `mncs.std.relation.v1` | 0.13 | mncs.std.relation — bounded deterministic edge sets with transitive closure. |
| `std/relation_walk.mncs` | `mncs.std.relation_walk.v1` | 0.13 | Incremental bounded reachability state with native visited admission, per-depth frontiers, and explicit 1024-node truncation. |
| `std/scope.mncs` | `mncs.std.scope.v1` | 0.13 | mncs.std.scope — deterministic structured task-scope contracts. |
| `std/sha256.mncs` | `mncs.std.sha256.v1` | 0.14 | mncs.std.sha256 — streaming SHA-256 plus one-shot digest for up to 1024 bytes. |
| `std/simd.mncs` | `mncs.std.simd.v1` | 0.8 | mncs.std.simd — compositional numerical kernels over semantic vectors. |
| `std/sort.mncs` | `mncs.std.sort.v1` | 0.13 | mncs.std.sort — deterministic bounded sort and deduplication. |
| `std/store.mncs` | `mncs.std.store.v1` | 0.13 | mncs.std.store — durable-state transition contracts (index PRESS-013/ 016/017/018, RFC 0026 substrate). |
| `std/task.mncs` | `mncs.std.task.v1` | 0.8 | mncs.std.task — bounded task/cancellation lifecycle seed. |
| `std/text_map.mncs` | `mncs.std.text_map.v1` | 0.13 | mncs.std.text_map.v1 — bounded text-to-code tables. |
| `std/text_scan.mncs` | `mncs.std.text_scan.v1` | 0.13 | mncs.std.text_scan — bounded literal text scanning over byte views. |
| `std/text_utf8.mncs` | `mncs.std.text_utf8.v1` | 0.13 | mncs.std.text_utf8 — bounded UTF-8 validation, scalar stepping, Unicode White_Space classification, versioned full Unicode lowercase over byte views, and a deliberately small case fold. |
| `std/text_view.mncs` | `mncs.std.text_view.v1` | 0.10 | mncs.std.text_view — bounded, host-neutral text references. |
| `std/token_set.mncs` | `mncs.std.token_set.v1` | 0.13 | mncs.std.token_set — deterministic bounded token-set algebra. |
| `std/utf8_primitives.mncs` | `mncs.std.utf8_primitives.v1` | 0.10 | Shared UTF-8 lead, continuation, and range checks for streaming consumers. |
| `std/utf8_scalar.mncs` | `mncs.std.utf8_scalar.v1` | 0.13 | Bounded scalar stepping and Unicode White_Space classification. |
| `family/coherence.mncs` | `mncs.family.coherence.v01` | 0.13 | mncs.family.coherence — the MNCS-native decision core of the family coherence system. |
| `family/journal.mncs` | `mncs.family.journal.v1` | 0.10 | mncs.family.journal.v1 — the MNCS-native decision core for canonical Journal progress events. |
| `family/rfc_status.mncs` | `mncs.family.rfc_status.v1` | 0.10 | mncs.family.rfc_status.v1 — the MNCS-native decision core for RFC status claims. |
| `jit/binding.mncs` | `mncs.jit.binding.v1` | 0.13 | mncs.jit.binding — logical bindings and generational publication for the MNCS-native JIT orchestration layer. |
| `jit/depends.mncs` | `mncs.jit.depends.v1` | 0.13 | mncs.jit.depends — dependency edges and invalidation for the MNCS-native JIT orchestration layer. |
| `jit/lifecycle.mncs` | `mncs.jit.lifecycle.v1` | 0.13 | mncs.jit.lifecycle — provider-neutral executable-artifact lifecycle. |
| `jit/plan.mncs` | `mncs.jit.plan.v1` | 0.13 | mncs.jit.plan — provider-neutral execution planning for the MNCS-native JIT orchestration layer. |
| `jit/profile.mncs` | `mncs.jit.profile.v1` | 0.13 | mncs.jit.profile — execution observations and tiering hooks for the MNCS-native JIT orchestration layer. |
| `jit/proof.mncs` | `mncs.jit.proof.v1` | 0.13 | mncs.jit.proof — proof-aware execution metadata for the MNCS-native JIT orchestration layer. |
| `jit/session.mncs` | `mncs.jit.session.v1` | 0.13 | mncs.jit.session — persistent JIT session state for the MNCS-native JIT orchestration layer. |
| `jit/types.mncs` | `mncs.jit.types.v1` | 0.13 | mncs.jit.types — shared vocabulary for the MNCS-native JIT/execution orchestration layer. |

## Namespace pressure (by design)

`core/ordering.mncs` and `core/bounds.mncs` intentionally export
overlapping `clamp_i64` names. `examples/source/profile09-stdlib-namespace-consumer.mncs`
imports both with aliases, proving the consumer retains two
declaring-module identities without relying on import discovery order.

## Key substrates

- **Bounded data**: `core/sequences.v1` + `core/bytes.v1` are the
  standard vocabulary (folds, membership, counting, option-shaped
  access, byte primitives, folding fingerprint); `std/encoding.v1`
  adds canonical big-endian encodings with executable round-trip laws.
- **Text**: borrowed spans (`std/text_view.v1`), never hidden
  allocation; bounded scanning (`std/text_scan.v1`), UTF-8 validation
  (`std/text_utf8.v1`), tables (`std/text_map.v1`).
- **JSON**: incremental bounded scanner (`std/json.v1`), structural stream
  (`std/json_stream.v1`), raw projections (`std/json_projection.v1`),
  typed cursor and span-bearing token events (`std/json_cursor.v1`),
  canonical emission (`std/json_emit.v1`). `StrictCursor` fuses token events
  with grammar validation and skips rescanning validated string contents. The
  cursor never builds a DOM; unknown keys outside its fixed matcher window
  stay structurally valid.
- **Branchless vectors/masks**: `core/vector.v1` + `core/mask.v1`
  (no physical SIMD width named); `std/simd.v1` adds an
  affine/ReLU/reduction kernel with visible intent.
- **Concurrency vocabulary**: `std/task.v1` (lifecycle seed),
  `std/scope.v1` (accounting), `std/channel.v1` (protocol). No
  threads, no preemption — deterministic contracts only.
- **Proof**: `core/proof_term.v1` + `core/proof_check.v1` (tranche-0.1
  kernel) + `core/proof_admit.v1` + `core/proof_dep.v2` (tranche-0.2
  admission). Dependent application/motives and open terms stay
  `UNKNOWN`, never `PASS`.
- **Effects with explicit authority**: `std/clock.v1` (relational
  comparisons under `--grant-time`), `std/process.v1` (explicit-argv
  process effect), `std/application.v1` (typed entry context).
  Importing never grants authority.

## Contracts and honesty properties

- Every operation is total and effect-free unless a capability design
  exists and is declared.
- The status lattice only weakens claims: nothing maps `UNKNOWN` to
  `PASS` or deletes `FAIL`. The negative fixture
  `examples/source/library-core-status-wrong.mncs` proves the corpus
  discriminates an UNKNOWN-laundering mutant on exactly that cell.
- `core.status.classify_execution_result` treats a nonzero process exit as
  `FAIL`, accepts a structured result only after a zero exit, and leaves a
  missing exit or missing structured result as `UNKNOWN`. A successful
  command alone never establishes `PASS`.
- `ordering` deliberately avoids contract clauses: current profiles
  cannot discharge contract-evidence obligations from source.
  Preconditions are documented in comments instead.
- `partition.v1` owns weighted allocation arithmetic; consumers
  (e.g. `mncs-tui`) do not copy its quotient/remainder logic.
- `ansi.v1` owns terminal sequence meaning but not terminal I/O;
  applications map its generic events at their own boundary.

## Backend envelope

Backend agreement is observed per corpus execution, not promised per
module. Corpora under `examples/execution/` execute on reference,
research-bytecode, portable-WASM, C11, LLVM, and Cranelift paths via
the language conformance harnesses; envelope facts
(`SUPPORTED`/`UNSUPPORTED`/`UNKNOWN`) are recorded per execution, and
exact-cost obligations remain `UNKNOWN` where the profiles cannot
discharge them. See `docs/compatibility.md`.

## Consumer binding

Consumers bind through elaboration-time linking with a host resolver:
filesystem roots (`MNCS_LIBRARY_PATH`, `MNCS_STDLIB_ROOT`, or the
toolchain default) for development, the bundle pin
(`dist/stdlib-bundle.json`) for distribution. The minimal witness is
`examples/source/library-consumer.mncs`. See `docs/bundle.md`.

## Experimental bounded kernels

The intern map, relation graph and integer JSON writer have 38 executable
research-bytecode examples. Their returned values match the corpus. Proof
obligations remain UNKNOWN. The writer accepts already-canonical raw fragments
from its caller. It does not implement general floating-point serialization.

At the recorded eight-million-step budget the portable WASM experiments
exhaust fuel on both full tables and the oversized JSON case. The C11 arena
exhausts on the two large JSON cases. Use these as resource regressions when
changing aggregate lowering. Do not rely on these kernels for signed production
payloads until their required execution profile and obligations are verified.

### Process capture contract

Use `capture` from `mncs.std.process.v1` for output beyond the single
observation window. Check the exit and truncation fields independently.
The executable example generates a 4096-byte input page and binary tail
in MNCS, then repeats with a shorter capture budget. From the Stdlib root
the returned boolean must be true.

```bash
../mncs-language/target/release/mncs call examples/source/process-capture.mncs \
  --module examples.process_capture --function contract --library library \
  --args examples/execution/process-capture.json --grant-process process_capability=/usr/bin/cat
```

### Byte-oriented applications

Use [Language bb7082c](https://github.com/epi13/mncs-language/commit/bb7082c367a30120eacdcbef7081ed941a56144f)
or a later build with the bounded-view fixes. Older compilers may reject
generic subranges with MNE182 or MNE188, or read a nonempty literal as an
empty page. The cursor and decimal modules still use profile 0.13.

The [consumer](../examples/source/byte-utilities.mncs) uses half-open
byte ranges throughout. No operation validates Unicode or interprets
quoted CSV fields.

* `byte_cursor.field(data, offset, delimiter)` returns the first field at
  the offset. Read `[start, end)` only when `valid`. Continue at
  `next_offset` only when `terminated` is true. A final delimiter leaves
  one empty field. `line` treats EOF as no line, removes CR immediately
  before LF and preserves a bare CR. Each call scans from the supplied
  offset to the end of the view.
* `decimal.parse_u64` accepts one or more ASCII digits, including leading
  zeros. Check `accepted` before reading the value. For separate pages,
  use `begin` once and pass the state through `extend` for each range.
  Only the supplied range is traversed. The first error sticks. `digits`
  counts the good prefix and `overflow` distinguishes overflow from invalid
  syntax or bounds.
* `byte_writer.open` starts a 1024-byte output for either application
  stream. Use `put`, `append`, `append_span`, `put_u64` and `put_i64`.
  Failed appends leave prior bytes intact and clear `ok` permanently.
  Check `ok` before publishing. `finish` returns an empty view on failure
  or the exact live bytes on success.

### Choosing a byte search

Use `text_scan.find` for one literal in a window up to 64 bytes. It tests
only possible starting positions and checks the first and last bytes
before inspecting an interior. It returns the first offset or -1.

Use [byte_search](std/byte_search.mncs) for repeated searches, overlapping
matches or paged input. Prepare a nonempty pattern of at most 64 bytes.
The 256-entry table costs 2 KiB of mask storage. Each byte advances all
candidate prefixes with one table lookup. Matching is byte-exact unless
ASCII folding is requested. Non-ASCII bytes are always literal.

Start with `begin()` and pass the returned state to `feed` for each page
of up to 1024 bytes. Keep the same pattern. Empty pages preserve partial
matches. A fresh state lets another stream reuse the table. Check `valid`
before reading `count`, and read the absolute zero-based `first` only for
nonzero counts. Empty patterns and position overflow invalidate the stream.
For example, searching for `aba` across `zab` and `aba` finds offsets 1
and 3. See the [executable example](../examples/source/byte-search.mncs).

Run the native byte contract with Gen-10.

```bash
bin/mncs-stdlib test-core-std-vectors
```
