"""Sample sizes, decision rules and world capacity for the full simulation. Run: python3 power_calc.py
Unit: an independent COMPONENT (all parties linked by owner, funder or coordinator)."""
import contextlib, io, math
from statistics import NormalDist
from params import P as REG
import falsifiers as FX
from sim import HONEST, ATTACKS, STRESS, planted

N = NormalDist(); Z = N.inv_cdf(1 - float(1 - REG("confidence")) / 2); ZP = N.inv_cdf(float(REG("power"))); PCT = 100
icc, psi = float(REG("icc")), float(REG("discordance")); W, M = REG("test_worlds"), REG("test_components")
DOLLARS = math.exp(REG("value_sd") ** 2)                        # weighting by lognormal dollars costs this factor in sample size (Kish)
deff = lambda m, rho=icc: 1 + (m - 1) * rho
eff = lambda w, m, rho=icc: w * m / deff(m, rho)
half = lambda p, n: Z * math.sqrt(p * (1 - p) / n)
def mde(var): return (Z + ZP) * math.sqrt(var)
def averaged(w, m, n, shared, s=psi, k=DOLLARS):
    """Variance of a difference averaged over n strata. shared: do the strata of one world move together?"""
    return s * ((1 - icc) * k / (w * m * n) + icc * k / (w if shared else w * n))
def beta_quantile(k, n, conf):
    """Upper `conf` quantile of the true failure rate of a threshold set at the k-th smallest of n independent scores."""
    tail = lambda p: sum(math.exp(math.lgamma(n + 1) - math.lgamma(j + 1) - math.lgamma(n - j + 1) + (j * math.log(p) if j else 0) + (n - j) * math.log1p(-p)) for j in range(k))
    lo, hi = 1e-9, 1 - 1e-9                                     # P(true rate <= p) = P(Bin(n, p) >= k)
    for _ in range(80):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if 1 - tail(mid) < conf else (lo, mid)
    return hi
def strict_rank(n, a, conf): return max((j for j in range(1, int(a * (n + 1)) + 1) if beta_quantile(j, n, conf) <= a), default=0)


def main(quiet=False):
    with contextlib.redirect_stdout(io.StringIO()) if quiet else contextlib.nullcontext():
        n = len(ATTACKS); fam = len(FX.RULES) - 1; Z2 = N.inv_cdf(1 - float(1 - REG("confidence")) / 2 / fam); rows = ((100, "v0.5"), (W, "now"))
        print(f"design effect {deff(M):.2f}; weighting by dollars divides the sample by {DOLLARS:.2f}\n{'':52}" + "".join(f"{f'{w} worlds ({t})':>20}" for w, t in rows))
        show = lambda text, f: print(f"{text:52}" + "".join(f"{f(w):20.2f}" for w, _ in rows))
        show("effective components per stratum, each once", lambda w: eff(w, M)); show("the same, weighted by dollars", lambda w: eff(w, M) / DOLLARS)
        show("smallest detectable difference, one stratum (points)", lambda w: PCT * mde(psi * DOLLARS / eff(w, M)))
        show(f"averaged over {n} attacks, strata independent", lambda w: PCT * mde(averaged(w, M, n, False))); show("averaged, strata of a world move together", lambda w: PCT * mde(averaged(w, M, n, True)))
        print(f"half-width for one stratum at a 5% rate {PCT * half(.05, eff(W, M) / DOLLARS):.2f} points, at 50% {PCT * half(.5, eff(W, M) / DOLLARS):.2f}")
        print(f"\nafter F1, {fam} comparisons share the 5% error (Holm; the strictest first step is used here). The worse case, strata moving together, is used throughout\n{'rule':16}{'judged on':>20}{'bar':>6}   P(right call) if the true effect is this many points beyond the bar")
        pa = float(REG("adaptive_discordance"))
        for f in FX.RULES:
            near = FX.RULES[f][1][0][1] == FX.PLANTED; z = Z if f == "F1" else Z2; gaps = (.5, 1, 2) if near else (2, 3, 5)
            sd = lambda w: math.sqrt(averaged(w, M, n, True) if near else pa / eff(w, REG("adaptive_components")))
            print(f"{f:16}{'planted attacks' if near else 'adaptive attacker':>20}{PCT * FX.bar(f):5.0f}p" + "".join(f"   {g}p: {N.cdf(g / PCT / sd(100) - z):.2f} -> {N.cdf(g / PCT / sd(W) - z):.2f}" for g in gaps))
        print("each pair of numbers: 100 worlds -> now")
        sd = math.sqrt(pa / eff(W, REG("adaptive_components"))); print("\nF1 needs BOTH attacker arms to pass, so its power is joint. Chance of the right call if each arm really beats the bar by\n" + "\n".join(
            f"  {g} points: one arm {p:.2f}; both arms, if unrelated {p * p:.2f}; at the very least {max(0., 2 * p - 1):.2f}" for g in (2, 3, 5) for p in (N.cdf(g / PCT / sd - Z),)))
        cw, a, conf = REG("calibration_worlds"), float(REG("alpha_component")), float(REG("tau_confidence")); k, kt = int(a * (cw + 1)), strict_rank(cw, a, conf)
        print(f"\ncalibration: {cw} worlds of {REG('calibration_components')} honest components. Only ONE random component of each world enters the guarantee, because the others are not independent of it."
              f"\n  average guarantee: rank {k}; that one threshold may really miss up to {beta_quantile(k, cw, conf):.3f} with {conf:.0%} confidence\n  guarantee for the deployed threshold: rank {kt}, which misses at most {beta_quantile(kt, cw, conf):.4f}. With 20 worlds: {'none exists' if not strict_rank(20, a, conf) else strict_rank(20, a, conf)}. Fewest worlds: {math.ceil(math.log(1 - conf) / math.log(1 - a))}")
        # room in a world, counted from generated components
        names = HONEST + ATTACKS + STRESS; who, wal = {}, {}; seen = planted("capacity", 0, names, REG("pilot_components"), traders=0); extra = {}
        for c in seen.components.values(): o = c.hidden.owner; who[c.stratum] = max(who.get(c.stratum, 0), len(set(o.values()) | {"p", "q"})); wal[c.stratum] = max(wal.get(c.stratum, 0), len(o)); extra[c.stratum] = extra.get(c.stratum, 0) + len(o)
        hops, sizes, mix = max(REG("hops")), REG("split_sizes"), REG("split_mix"); assert sum(mix) == M
        split = sum(s * m * (2 + hops) + m for s, m in zip(sizes, mix)); principals = M * sum(who.values()); wallets = M * sum(v for c, v in wal.items() if c != "split round trip") + split
        print(f"\nstrata {len(names)}: {len(HONEST)} honest, {len(ATTACKS)} attacks, {len(STRESS)} stress; test components per world {M * len(names)}")
        print(f"principals used at most {principals} of {REG('world_principals')}; wallets at most {wallets} of {REG('world_wallets')}, of which split round trips {split}")
        assert principals < REG("world_principals") and wallets < REG("world_wallets")
        print("adaptive streams:", W * REG("adaptive_components"), "for each design and arm\ncomponents: tuning", REG("tuning_worlds") * M * len(names), "| calibration", 2 * cw * REG("calibration_components"), "| test", W * M * len(names))


if __name__ == "__main__": main()
