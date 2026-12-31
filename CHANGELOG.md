# Changelog

## v0.7 — 2026-12-30 (Gate A: shipped with limitations)

Current formalisation (`docs/formalisation.md`) and code (`src/`).
ADMIT grants credit only, never permission to pay. Three-limb test
(determine / fund / recapture) + circularity chi + scaled credit
v(1-max(chi, f, g)), g(x)=x, no hard cliff. Boundary tests: 195
passing; leakage and maths checks passing in CI.

Known limitations: returns that move off-ledger or through unlinked
wallets are not observed; in pilot, newcomer posing with an unlinked
wallet kept nearly all undeserved credit; most parameters are
invented and await calibration; independent chi verification still
needed. No measured error rate is claimed.

Gate B simulation: pre-freeze run in progress on invented rates;
result will be published either way under `results/` when it lands.

## Earlier versions (summary)

- v0.1 (2026-12-28): reference implementation, 8 attacks; per-class
  evidence floor added after linear score let wash/captive cases pass.
- v0.2-v0.4 (2026-12-29/30): arrangement circularity, scaled credit
  locked over hard cliff, credit-only locked, uncertainty-specific
  margin + graduated limb-(ii) band.
- v0.5-v0.6 (2026-12-30): g(x)=x, clawback taper day 365-730,
  two-year look-back taper, per-controller funders, 10% honest-loss
  cap kept as gate.
- v0.7 (2026-12-30): Gate A ship-with-limitations; Gate B runner,
  beacon verification, cross-arm seeding fix.
