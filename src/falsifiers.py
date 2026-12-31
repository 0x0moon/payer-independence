"""Decision rules for the falsifiers, fixed before any test world exists (section 8.8).

Input for each comparison: one number per TEST WORLD, the difference in
credit-weighted false accepts (CFA), signed so that positive favours the claim.
Every comparison is between a design and the full test set to the SAME honest loss.
Outcome is one of four: holds, fails, unresolved, not testable. "Unresolved" is a
result: the claim is neither made nor dropped. "Not testable" means that the two
designs never differed in any world, so the run says nothing about the claim.
"""
import math, statistics
from collections import namedtuple
from params import P as REG

HORIZON = REG("taper_end")          # credit is judged after the last review, through the taper
CLASSES = ("control", "funding", "recapture", "behavioural", "price")
PLANTED, LEDGER, NEW = "planted attacks, averaged", "ledger", "ledger, new"
AT, ABOVE = "target", "step"         # operating points: the honest-loss target (or the lowest level both designs reach), and one step above it
Rule = namedtuple("Rule", "claim versus horizon margin holds fails point")
# versus: (alternative design, attackers) ... Fixed here, before any test world exists: the POINT each claim is judged at. A claim about the
# score is judged one step above, because at a floor the threshold is zero and the score does nothing. The other point is always printed as well, and decides nothing
RULES = {
    "F1": Rule("the design beats checking control alone", (("control only", LEDGER), ("control only", NEW)), HORIZON, "F1_margin", "go on to F2 to F8", "report that the design is not shown to work; no other claim is made", AT),
    **{f"F2 {c}": Rule(f"the {c} class earns its place", ((f"no {c}", PLANTED),), HORIZON, "F2_margin", "keep the class", "apply the fallback", ABOVE if c == "price" else AT) for c in CLASSES},
    "F3": Rule("the score S adds to the tiers", (("tiers only", PLANTED),), HORIZON, "F3_margin", "keep S as a gate", "call S a waiting list, not a dependence signal", ABOVE),
    "F6": Rule("the product beats the minimum rule", (("minimum rule", PLANTED),), HORIZON, "F6_margin", "keep the product", "use the minimum rule, which is simpler", ABOVE),
    "F7 scaling": Rule("scaled credit is no worse than the retired cut", (("retired cut", LEDGER),), HORIZON, "F7_margin", "no action", "report to Grey, whose decision it is", AT),
    "F7 bands": Rule("graduated bands are no worse than a cliff", (("no bands", LEDGER),), HORIZON, "F7_margin", "no action", "report to Grey, whose decision it is", AT),
    "F7 margin": Rule("the uncertainty margin is no worse than the plain estimate", (("point chi", LEDGER),), HORIZON, "F7_margin", "no action", "report to Grey, whose decision it is", AT),
}
NON_INFERIOR = {k for k in RULES if k.startswith("F7")}          # the claim is "not worse by the margin", so the bar is minus the margin
FALLBACK = {f"F2 {c}": (f"no {c}", LEDGER) for c in CLASSES}     # a class that fails F2 stays only if it earns F1_margin against the attacker optimised on the ledger


def t_tail(t, df):
    """P(T > t) for Student's t, by Simpson's rule after x = tan(u) substitution."""
    if t < 0: return 1 - t_tail(-t, df)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi); n = 2000
    a, b = math.atan(t), math.pi / 2; h = (b - a) / n
    f = lambda u: 0. if u >= b else c * (1 + math.tan(u) ** 2 / df) ** (-(df + 1) / 2) / math.cos(u) ** 2
    return h / 3 * sum(f(a + i * h) * (1 if i in (0, n) else 4 if i % 2 else 2) for i in range(n + 1))


def spread(xs, shared=0.):
    """Standard error of the mean. shared: variance that all test worlds have in common, because every one of them uses the same estimated threshold."""
    return math.sqrt(statistics.variance(xs) / len(xs) + shared)


def two_p(xs, bar, shared=0.):
    """One-sided p-values that the mean lies above, and below, the bar."""
    m, s = statistics.mean(xs), spread(xs, shared)
    if s == 0: return (0., 1.) if m > bar else (1., 0.) if m < bar else (1., 1.)
    up = t_tail((m - bar) / s, len(xs) - 1); return up, 1 - up


def bar(name): m = float(REG(RULES[name].margin)); return -m if name in NON_INFERIOR else m


def idle(series): return any(all(x == 0 for x in xs) for xs in series)


def unmatched(name, drift, level):
    """drift: per comparison, the gap in honest loss on each test world. Clearly beyond the tolerance, the comparison is void."""
    tol = float(REG("matched_tolerance")); side = lambda xs: [x if statistics.mean(xs) >= 0 else -x for x in xs]
    return any(two_p(side(xs), tol)[0] <= level for xs in drift.get(name, ()))


def one(name, series, level, shared=()):
    """Every listed comparison must pass for the claim to hold (so no correction inside a rule); one clear failure fails it."""
    if idle(series): return "not testable: the two designs never differed"
    ps = [two_p(xs, bar(name), v) for xs, v in zip(series, shared or [0.] * len(series))]
    if max(p[0] for p in ps) <= level: return "holds"
    return "fails" if min(p[1] for p in ps) <= level / len(ps) else "unresolved"


def decide(data, f4_ok=True, shared={}, drift={}, fallback={}):
    """data: rule name -> list of per-world series, in the order of RULES. Gate: F4, then F1, then Holm over the rest.
    shared: rule -> variance due to the estimated thresholds, per series. drift: rule -> gaps in honest loss. fallback: "F2 c" -> (series, variance)"""
    alpha = float(1 - REG("confidence")) / 2; out = {}
    if not f4_ok: return {k: "not tested: F4 failed, fix the cost model first" for k in RULES}
    void = "void: honest loss was not equal on the test worlds"; sh = lambda k: shared.get(k) or [0.] * len(data[k])
    out["F1"] = void if unmatched("F1", drift, alpha) else one("F1", data["F1"], alpha, sh("F1")); rest = [k for k in RULES if k != "F1" and k in data]
    if out["F1"] != "holds": return {"F1": out["F1"], **{k: "not tested: F1 does not hold" for k in data if k != "F1"}}
    for k in [k for k in rest if idle(data[k])]: out[k] = one(k, data[k], alpha); rest.remove(k)
    for k in [k for k in rest if unmatched(k, drift, alpha)]: out[k] = void; rest.remove(k)
    pair = lambda k: [two_p(x, bar(k), v) for x, v in zip(data[k], sh(k))]
    p = {k: min(max(a for a, _ in pair(k)), min(1, len(data[k]) * min(b for _, b in pair(k)))) for k in rest}
    open_ = True
    for i, k in enumerate(sorted(rest, key=p.get)):
        level = alpha / (len(rest) - i); open_ = open_ and p[k] <= level
        out[k] = one(k, data[k], level, sh(k)) if open_ else "unresolved"
        if k in FALLBACK and out[k] == "fails": out[k] = "fails: " + second_chance(*fallback[k]) if k in fallback else "fails: fallback not run"
    return out


def second_chance(xs, shared=0.):
    """F2 fallback: keep the class only if it clearly earns F1_margin against the adaptive attacker on the ledger. Five classes share the error."""
    alpha = float(1 - REG("confidence")) / 2 / len(CLASSES)
    return "kept by the fallback" if any(xs) and two_p(xs, float(REG("F1_margin")), shared)[0] <= alpha else "drop the class"


def describe(xs, shared=0.):
    """Mean and a plain 95% interval, not corrected for the number of rules. Printed for every rule, also when F1 or F4 closes the gate. It supports no claim."""
    half, lo, hi = 0., 0., 1000.
    for _ in range(60):
        half = (lo + hi) / 2; lo, hi = (half, hi) if t_tail(half, len(xs) - 1) > float(1 - REG("confidence")) / 2 else (lo, half)
    m, s = statistics.mean(xs), spread(xs, shared); return m, m - half * s, m + half * s


def f4(costs, phis):
    """In-model attacks may not be cheaper than Phi_M. costs: per-attack lists of realised cost per credited dollar, one number per world."""
    z = float(REG("F4_ratio")); alpha = float(1 - REG("confidence")) / 2
    beaten = sum(phi is not None and two_p([c - z * phi for c in xs], 0)[1] <= alpha for xs, phi in zip(costs, phis))     # clearly below, not just by chance
    return beaten <= float(REG("F4_share")) * len(costs)


def f5(withheld):
    """Newcomer credit withheld at day 30, one number per world, against the cap."""
    a = float(1 - REG("confidence")) / 2; up, down = two_p(withheld, float(REG("F5_cap"))); return "fails" if up <= a else "holds" if down <= a else "unresolved"


def f8(shares):
    """Share of value whose credit changes if facts sharing a source record count once, one number per world."""
    if idle([shares]): return "not testable: no two facts shared a record"
    a = float(1 - REG("confidence")) / 2; up, down = two_p(shares, float(REG("F8_margin"))); return "report both ways of counting" if up <= a else "keep the default" if down <= a else "unresolved"
