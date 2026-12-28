# Adding a library facility

## Before you write

1. Run `bin/mncs-stdlib manifest` and consult the library catalog.
2. Check `pressures/registry.json`: the gap may already be recorded
   with an owning layer and a workaround policy.
3. Read the namespace rules in `ARCHITECTURE.md` and the honesty
   properties in `library/README.md`.

A facility earns its place by providing reusable semantics, a
meaningful abstraction boundary, or useful architectural pressure.
One-off conveniences, host-service wrappers, and clones of another
language's hierarchy do not belong here.

## The triple

Every module ships three parts atomically:

1. **Source**: `library/<ns>/<name>.mncs`, one module per file.
   Header form:
   ```text
   mncs <lowest-profile-that-fits>;
   // mncs.<ns>.<name> — one-line summary ending in a period.
   // (further contract/backpressure notes as needed)
   module mncs.<ns>.<name>.v1;
   ```
   Total and effect-free unless a capability design exists and is
   declared. Respect namespace imports (`core` ← `std`; `family`/`jit`
   ← `core` only). Never map `UNKNOWN` to `PASS` or delete `FAIL`.
2. **Executable contract**: bounded corpus under
   `examples/execution/` pinning behavior case by case, plus a
   consumer witness under `examples/source/` when the module is
   consumer-facing.
3. **Reproducibility**. Supply independent expected values and review
   the fixture digest in `tests/corpora.json`. Regenerate the bundle and
   manifest using `bin/mncs-stdlib regen unrecorded`. Run the full
   [native checks](../README.md#build-and-verify).

## Checklist

- [ ] Lowest honest profile declared; manifest `requires_profile`
      impact understood.
- [ ] Corpus covers acceptance *and* rejection behavior.
- [ ] `library/README.md` catalog row added (header line feeds it).
- [ ] Bundle + manifest regenerated; freshness tests green.
- [ ] Toolchain tests compile the module (`tests/test_toolchain.py`).
- [ ] Pressures recorded for anything MNCS could not express cleanly.
- [ ] Backend envelope observed (or explicitly `UNKNOWN`), never claimed.
