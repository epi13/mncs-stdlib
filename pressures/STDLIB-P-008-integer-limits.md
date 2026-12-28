# Gen-10 reference constant range

The Gen-10 runtime at Language f06513c reports an infrastructure failure
when evaluating the full unsigned 64-bit maximum as a decimal literal or
the magnitude of the signed minimum before casting. The failing case is
`checked_and_saturating_arithmetic` at Stdlib 90eaa0c. The compiler owns
this limitation. Stdlib constructs those same limits with wrapping
subtraction. The native tests still check overflow, saturation, signed
division and addition at the boundaries. Keep this pressure open until
the original literal forms execute successfully.
