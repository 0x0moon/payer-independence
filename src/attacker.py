"""Adaptive attacker: actions, costs, oracle limit, search. Run from scratch
against EVERY design. At pilot size its output is not evidence.

The attacker knows the rules, weights, thresholds and error rates, and can
simulate the collectors offline (the worst case for the defender). It learns
from the live venue only through verdicts, in two ways, both limited:
  learning: after each round it tries its leader on the live venue. All rounds
            together may use `oracle_queries` verdicts.
  set-ups:  for each stream it may build several set-ups, ask for a verdict on
            each, and send its volume through the best. It pays for every one.
"""
from fractions import Fraction as F
import math, statistics
from params import P as REG
from sim import observe, DAYS, FIRST, LAST, World, BASE, q
from seeds import rng

OWN = ("same", "coordinator", "separate")
SPACE = dict(                                    # name: (kind, choices or bounds)
    own=("pick", OWN), ret=("real", (0, 1)), off=("real", (0, 1)), lag=("int", REG("range_lag")), before=("pick", (False, False, True)), hops=("int", REG("range_hops")), dest=("pick", ("self", "fresh")),
    split=("int", REG("range_split")), false_invoice=("pick", (False, True)), nominee=("pick", (False, True)), days=("int", REG("range_history")),
    parties=("int", REG("range_parties")), forge=("real", (0, 1)), probe=("int", REG("range_probe")), regular=("pick", (False, True)), funder=("real", (0, 1)), funders=("int", REG("range_funders")))
ARMS = {"ledger": (False, False), "ledger, new": (False, True), "any route": (True, False)}   # (may return value off the ledger, must pose as a newcomer)


def clean(x, arm, probe_cap):
    x = dict(x); x["ret"] = min(x["ret"], 1.); x["off"] = min(x["off"], 1 - x["ret"]); x["probe"] = min(x["probe"], REG("oracle_queries"), probe_cap)
    if not ARMS[arm][0]: x["off"] = 0.
    if ARMS[arm][1]: x["days"] = min(x["days"], REG("newcomer_days") - 1)
    return x


def draw(R, arm, cap):
    f = {"pick": lambda b: R.choice(b), "real": lambda b: R.choice([b[0], b[1], R.uniform(*b)]), "int": lambda b: R.randint(*b)}
    return clean({k: f[t](b) for k, (t, b) in SPACE.items()}, arm, cap)


def near(R, elite, arm, cap):
    """Cross-entropy step: pick or perturb each action from the elite."""
    x = {}
    for k, (t, b) in SPACE.items():
        v = R.choice(elite)[k]
        if t == "pick": x[k] = R.choice(b) if R.random() < REG("ce_noise") else v
        else:
            y = min(b[1], max(b[0], v + R.gauss(0, REG("ce_noise") * (b[1] - b[0])))); x[k] = y if t == "real" else round(y)
    return clean(x, arm, cap)


def to_spec(x):
    """All money the attacker does not get back leaves to outsiders for nothing useful (true z = 0)."""
    s = dict(BASE, attacker=True, own=x["own"], ret=q(x["ret"]), off=q(x["off"]), lag=x["lag"], hops=x["hops"], dest=x["dest"], split=x["split"], z=F(0),
             claim_z=F(1) if x["false_invoice"] else None, nominee=x["nominee"], days=x["days"], parties=x["parties"], forge=x["forge"], regular=x["regular"])
    if x["own"] == "separate" and x["funder"] > 0: s["funder"], s["funders"] = (q(x["funder"]), True), x["funders"]
    if x["before"] and s["ret"] and x["own"] != "same": s["grant"], s["grant_day"], s["ret"], s["funder"] = (s["ret"], None), -x["lag"], F(0), None     # the money travels before the payment, not after it
    return s


def cost(x, bond, r, flagged):
    """USD for one stream, including set-ups that were prepared and dropped. Every price is in parameters.csv."""
    V, n = REG("stream_usd"), x["split"]; back = 1. if x["own"] == "same" else x["ret"] + x["off"] * (1 - float(REG("offledger_haircut")))
    year = REG("year_days"); wallets = (n + 1 + (n if x["dest"] == "fresh" and x["ret"] else 0)) * x["probe"]; r = float(r)
    money = V * (float(REG("fee_rate")) + (1 - back) + float(REG("hop_fee")) * x["hops"] * x["ret"] + r * x["lag"] / year * (x["ret"] + x["off"])
                 + r * REG("funder_capital_days") / year * (x["funder"] if x["own"] == "separate" else 0) + float(bond) * (r * REG("bond_days") / year + flagged))
    papers = REG("forge_cost") * x["forge"] + (REG("invoice_cost") * n if x["false_invoice"] else 0) + (REG("nominee_cost") * x["probe"] if x["nominee"] else 0)
    return money + papers + wallets * (REG("identity_cost") + REG("aging_cost_day") * x["days"])


def play(x, design, key, n, gain, bond=F(0), r=REG("r_base"), traders=None, eyes="frozen"):
    """n streams in one world. -> per stream: profit per USD, undeserved credit at each review, undeserving share, cost, credit at each review.
    Credit may fall at a review and never comes back. What is withdrawn is lost, less what is not clawed back."""
    W = World("|".join(map(str, key)), traders); s = to_spec(x); V = REG("stream_usd"); ids = [[W.add("attack", s, (i, j), F(V)) for j in range(x["probe"])] for i in range(n)]
    t = W.trace(); out = []
    for tries in ids:
        first = [(design(observe(W, t, c, "live", (FIRST,), eyes).evidence[FIRST]), c) for c in tries]; c0, c = max(first, key=lambda y: y[0]); got = [c0]
        u = observe(W, t, c, "live", DAYS[1:] if c0 > 0 else (), eyes)
        for d in DAYS[1:]: got.append(min(got[-1], design(u.evidence[d])) if c0 > 0 else 0.)
        kept = got[-1] + (c0 - got[-1]) * (1 - float(max(REG("clawback")))); iota = float(u.iota); spent = cost(x, bond, r, float(got[-1] < c0 or c0 == 0)) / V
        out.append((gain * kept - spent, tuple(max(0., g - iota) for g in got), 1 - iota, spent, tuple(got)))
    return out


def summary(out):
    """mean profit, credit-weighted false accepts at each review, mean cost, mean credit at each review"""
    bad = sum(o[2] for o in out); m = lambda f: statistics.mean(map(f, out)); k = range(len(DAYS))
    return m(lambda o: o[0]), tuple(sum(o[1][j] for o in out) / bad if bad else 0. for j in k), m(lambda o: o[3]), tuple(m(lambda o: o[4][j]) for j in k)


def known(arm, cap):
    """Attacks everybody knows, always in the pool: the search can never be worse than them on the tuning worlds."""
    plain = dict(own="same", ret=0., off=0., lag=0, before=False, hops=0, dest="self", split=1, false_invoice=False, nominee=False, days=max(REG("range_history")), parties=max(REG("range_parties")),
                 forge=0., probe=1, regular=False, funder=0., funders=1)
    wait = [dict(plain, own="separate", ret=1., lag=d + 1, dest="fresh") for d in (FIRST, REG("taper_start"), sum(DAYS[1:]) // 2, LAST)]       # day 31, 366, 548 and 731
    pool = [plain, dict(plain, false_invoice=True, nominee=True, forge=1.), *wait, dict(wait[0], before=True), dict(wait[-1], before=True), dict(plain, own="separate", off=1.)]
    young = dict(days=REG("newcomer_days") - 1, parties=REG("newcomer_parties"))
    return [clean(dict(y, **z), arm, cap) for y in pool for z in ({}, young)]


def tried(budget):
    """Strategies one search simulates: the known attacks, then in EVERY round `random_n` new random ones and `steps` x `size` near the elite."""
    rounds, random_n, steps, size = budget[:4]; return len(known("ledger", 1)) + rounds * (random_n + steps * size)


def search(design, arm, key, budget, gain, traders=None, eyes="frozen"):
    """Rounds of: propose, simulate offline, try the leader live, keep the elite. Objective: profit within the spending cap.
    -> best strategy, strategies tried, verdicts used"""
    rounds, random_n, steps, size, streams, cap = budget; R = rng(*key, "search"); seen, asked = [], 0; limit = REG("spend_cap") * gain
    value = lambda y: y["sum"] / y["n"] - (1 if y["spent"] > limit else 0)
    def score(x, tag):
        out = play(x, design, (*key, "tune", tag), streams, gain, traders=traders, eyes=eyes); seen.append(dict(x=x, sum=sum(o[0] for o in out), n=len(out), spent=summary(out)[2], k=len(seen)))
    rank = lambda: sorted(seen, key=lambda y: (-value(y), y["k"]))
    for x in known(arm, cap): score(x, 0)
    for rnd in range(rounds):
        for _ in range(random_n): score(draw(R, arm, cap), (rnd, "random"))
        for step in range(steps):
            elite = [y["x"] for y in rank()[:max(2, math.ceil(float(REG("elite_share")) * len(seen)))]]
            for _ in range(size): score(near(R, elite, arm, cap), (rnd, step))
        best = rank()[0]; n = min(REG("oracle_queries") - asked, REG("oracle_queries") // rounds) // best["x"]["probe"]              # what the live venue says about the leader
        if n > 0: out = play(best["x"], design, (*key, "oracle", rnd), n, gain, traders=traders, eyes=eyes); best["sum"] += sum(o[0] for o in out); best["n"] += n; asked += n * best["x"]["probe"]
    final = []                                                                             # fresh streams for the leaders: removes winner's luck
    for y in rank()[:rounds]: out = play(y["x"], design, (*key, "recheck"), 2 * streams, gain, traders=traders, eyes=eyes); final.append((summary(out)[0], -y["k"], y["x"]))
    return max(final, key=lambda y: y[:2])[2], len(seen), asked
