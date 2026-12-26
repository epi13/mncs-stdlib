# STDLIB-P-004 — Generic view source rejected by copy_span

Opened 2026-12-25. Owner is mncs-language, semantic validation.
Status is open. Language checkout observed at 71ef63d.

From the stdlib root run the following with the release Language CLI.

```bash
"$MNCS_BIN" validate pressures/generic-copy.mncs
sed 's/copy<N: Nat>/copy/;s/up_to N/up_to 8/;s/copy<8>/copy/' pressures/generic-copy.mncs > /tmp/stdlib-concrete-copy.mncs
"$MNCS_BIN" validate /tmp/stdlib-concrete-copy.mncs
```

The [generic probe](generic-copy.mncs) instantiates an eight-byte view and
checks the destination bound. Validation reports MNB147 on operand 2.
The concrete control validates. The Language profile 0.14 contract allows
a view source with an exact destination. No execution claim follows from
either validation result.

The application writer uses a concrete 1024-byte view. Consumers with
larger pages must first select an application-sized window. Preserve the
range checks and exact bytes when generalizing. Close when both forms
validate and execute equivalently on empty, short and full views.

Upstream filing is deferred because the current Environment session grants
writes to mncs-stdlib only. Route this probe with the next Language intake.
