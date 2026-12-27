# STDLIB-P-007 · C11 cannot lower a granted wall-clock read

Open on 2026-12-26. The owning layer is the mncs-compiler C11 backend.

Run the following from mncs-stdlib with the release compiler.

```sh
mncs-gen10 compile pressures/clock-read.mncs --target mncs-c11 --emit backend --output-dir /tmp/mncs-clock-probe
```

CGC301 and CGC302 report an unsupported host call. No C11 backend
artifact is produced. The capability declaration alone cannot authorize
clock access. The backend needs explicit grant handling and an effect
provider contract before a native application can observe time directly.

Alaska-Duck-Hunt uses the existing SDL provider to sample Unix seconds.
The application and mncs.std.clock.v1 now own Gregorian conversion,
calendar bounds and date validation. The live runtime still needs its
host clock dependency. The research-bytecode clock-scan corpus with
a ticker grant returns all 24 expected values and effects. Its overall
status is UNKNOWN due to unresolved obligations.
