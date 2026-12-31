"""Designs, matching on honest loss, and scoring. The world is in world.py, the
collectors and the adjudicator in collectors.py, the random streams in seeds.py."""
from collections import namedtuple
from fractions import Fraction as F
import predicate as M
from predicate import Policy, _evaluate, ADMIT
from labels import label
from params import P as REG
from seeds import rng
from world import World, spec, HONEST, ATTACKS, STRESS, BASE, q
from collectors import collect, adjudicate
import collectors_old

FIRST, FULL_DAY, LAST = REG("window_fwd"), REG("taper_start"), REG("taper_end")          # verdict, last day at full weight, day nothing more is withdrawn
DAYS = (FIRST, FULL_DAY, LAST)
DESIGNS = {
    "full test": {}, "minimum rule": dict(core_rule="min"), "control only": dict(off=("funding", "recapture", "behavioural", "price")),
    "tiers only": dict(gate=False), "no control": dict(off=("control",)), "no funding": dict(off=("funding",)), "no recapture": dict(off=("recapture",)),
    "no behavioural": dict(off=("behavioural",)), "no price": dict(off=("price",)), "retired cut": dict(credit_rule="cut"), "no bands": dict(bands=False),
    "point chi": dict(margin=False), "merged records": dict(merge_records=True)}
Unit = namedtuple("Unit", "stratum value iota evidence")                                 # evidence: day -> Case
STANDARD = Policy(); chi_of = lambda case: M.chi_values(case, STANDARD)                  # no design changes how chi itself is computed
Raw = namedtuple("Raw", "share S new why recoverable margin lineage")


EYES = {"frozen": collect, "old rule": collectors_old.collect}                           # the collectors that count, and the rule they replaced (sensitivity arm)


def observe(world, t, claim, seed, days=DAYS, eyes="frozen"):
    c = world.components[claim]; key = f"{seed}|{world.seed}|collectors"
    ev = {d: adjudicate(EYES[eyes](t, claim, d, key), lambda ty: c.drawer.get(ty, 0.), f"{key}|judge|{claim}") for d in days}
    return Unit(c.stratum, c.value, label(c.hidden, LAST)["iota"], ev)


def planted(seed, w, strata, per, traders=None):
    """One world with `per` components of every stratum, all in one transfer graph."""
    W = World(f"{seed}|{w}", traders)
    for s in strata:
        mix = [n for n, k in zip(REG("split_sizes"), REG("split_mix")) for _ in range(k)] if s == "split round trip" and per == sum(REG("split_mix")) else None       # large splits exist at full size only
        for i in range(per): x = spec(s, rng(seed, w, s, i, "spec")); W.add(s, dict(x, split=mix[i]) if mix else x, (s, i))
    return W


class Scored:
    """A design with a threshold for established pairs and one for newcomers. All pairs exactly at a threshold are paid the same fraction `mix`.
    A design that does not use the score sees the same score for everybody, so it can only reach a higher
    honest loss by withholding from everybody alike. That is the fair rival to a threshold on S."""
    def __init__(self, name, tau=F(0), tau_new=F(0), mix=1, mix_new=1):
        self.name, self.pol = name, Policy(**{**DESIGNS[name], "tau": F(0), "tau_new": F(0)}); self.t = (tau, tau_new); self.m = (mix, mix_new)
    def raw(self, case, chi=None):
        r = _evaluate(case, self.pol, chi); x = r["chi"] or (F(0),) * len(DAYS); worst = max(x[-1], r["f"], r["g"])
        why = "" if r["share"] == 1 else "tier" if r["verdict"] in (M.REJECT, M.PRESUMED_DEPENDENT) else "coverage" if r["verdict"] != ADMIT else "f" if r["f"] == worst else "g" if r["g"] == worst and x[-1] < worst else "chi"
        return Raw(float(r["share"]), r["S"] if self.pol["gate"] else F(0), r["newcomer"], why, float(r["recoverable"]), float(r["margin"]), float(r["lineage_loss"]))
    def gate(self, r):
        tau, mix = self.t[r.new], self.m[r.new]
        return 0. if r.S < tau else r.share * (float(mix) if r.S == tau else 1)
    def __call__(self, case): return self.gate(self.raw(case))


def weights(units):
    """Equal weight for every class, and within a class by dollars. Fixed before any test: real shares replace it when the honest frame gives them."""
    tot = {}
    for u in units: tot[u.stratum] = tot.get(u.stratum, F(0)) + u.value
    return [float(u.value / tot[u.stratum]) for u in units]


def per_pair(units):
    n = {}
    for u in units: n[u.stratum] = n.get(u.stratum, 0) + 1
    return [1 / n[u.stratum] for u in units]


def rates(rows):
    """rows: (credit share, deserved share, value). -> credit-weighted false accept, false reject"""
    over = sum(v * max(0, c - float(i)) for c, i, v in rows); under = sum(v * max(0, float(i) - c) for c, i, v in rows)
    bad, good = sum(v * (1 - float(i)) for _, i, v in rows), sum(v * float(i) for _, i, v in rows)
    return (over / bad if bad else 0.), (under / good if good else 0.)


def loss(rows, k=1): return sum(max(0., float(i) - k * r.share) * float(v) for r, i, v in rows)
def owed(rows): return sum(float(i) * float(v) for _, i, v in rows)


def part_paid(rows, target):
    """The fraction m of their credit that pairs at the threshold are all paid, so that exactly `target` honest credit is missing.
    A pair paid more than it deserves loses nothing at first, so the loss bends at m = deserved / paid. It is not a straight line in m."""
    at = sorted(((min(1., float(i) / r.share), r.share * float(v), float(i) * float(v)) for r, i, v in rows if r.share > 0), reverse=True); missing = sum(float(i) * float(v) for r, i, v in rows if r.share <= 0); slope = 0.
    for j, (m, paid, due) in enumerate(at):
        slope += paid; missing += due; low = at[j + 1][0] if j + 1 < len(at) else 0.                 # for low <= x <= m the loss is missing - x * slope
        if missing - low * slope >= target: return min(m, max(low, (missing - target) / slope))
    return 0.


def match(scored, rows, new, target):
    """Raise the threshold of one group until honest credit withheld reaches the target. rows: (Raw, iota, weight). -> loss with no threshold"""
    rows = sorted((x for x in rows if x[0].new == new), key=lambda x: x[0].S); good = owed(rows); floor = loss(rows) / good
    if target is None or floor >= target: return floor
    lost, k = floor * good, 0
    while k < len(rows):
        S = rows[k][0].S; tie = [x for x in rows if x[0].S == S]; step = loss(tie, 0) - loss(tie)
        if lost + step >= target * good:
            t, m = list(scored.t), list(scored.m); t[new], m[new] = S, part_paid(tie, loss(tie) + target * good - lost) if step else 1; scored.t, scored.m = tuple(t), tuple(m); return floor
        lost += step; k += len(tie)
    return floor
