# Payer Independence — the Admission Predicate

Can economic independence between payer and payee be established
reproducibly enough to become an admission predicate?

Identity checks verify who an agent is. This research asks whether
the two sides of a payment are actually two sides: no single
beneficial controller can **determine** both sides, **fund** both
sides, or **recapture** the value, within a stated window and cost
bound.

![System design: how a payment earns credit](docs/architecture.svg)

## Design commitments

- **ADMIT grants credit only, never permission to pay.** Anyone may
  transact; counted volume, reputation and rewards scale with how
  non-circular the payment is.
- **Scaled credit, no cliff.** Credit is `v(1 − max(χ, f, g))`,
  where χ measures circularity — there is no threshold to sit just
  under.
- **Three limbs, one test.** Determine / fund / recapture, plus χ,
  plus a stated honest-party error rate: a gate that reads "unknown"
  as "guilty" strangles honest newcomers, so the false-reject rate
  is part of the design, not a footnote.

## Status

Formalisation **v0.7 shipped with limitations** (Gate A,
30 December 2026). The full design is in
[`docs/formalisation.md`](docs/formalisation.md); version history in
[`CHANGELOG.md`](CHANGELOG.md); reference implementation and tests
in [`src/`](src/) (195 boundary tests, leakage and maths checks run
in CI on every push).

Known limitations, stated plainly: returns that move off-ledger or
through unlinked wallets are not observed; most parameters are
invented and await calibration; independent verification of χ is
still needed. **No measured error rate is claimed.**

The larger simulation (Gate B) was stopped on 1 January 2027 before
its design was frozen, so it produced no result. The pilot figures
in the formalisation are exploratory, on invented rates, and the
adaptive-attacker result is a failure: an attacker posing as a
newcomer kept almost all undeserved credit. A research note
reporting the definition and the failure is in preparation.

## Open questions — critique welcome

Arrangement-circularity definition, attacker model, and
false-reject calibration. Attacks this design misses are the most
useful contribution.

## How to cite

See [`CITATION.cff`](CITATION.cff). Please cite as: Grey (0x0moon), *Payer Independence: economic independence between payer
and payee as an admission predicate*, v0.7, 2026.
https://github.com/0x0moon/payer-independence

## Licence

Code in `src/` is licensed under Apache-2.0 (see `LICENSE` and
`NOTICE`). Documentation and diagram (`docs/`, this README) are
licensed under CC BY 4.0 — reuse with attribution.

© 2026 Grey (0x0moon).
