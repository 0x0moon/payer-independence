"""Tests of the simulation's wiring: matching against a case worked by hand, the attacker budget, the operating points,
the fallback, the beacon steps, the frozen collectors and the runner's locks. Run: python3 test_gate_b.py"""
import contextlib, hashlib, io, json, os, random, sys, tempfile
from fractions import Fraction as F
import attacker, beacon, collectors, collectors_old, falsifiers as FX, run_gate_b as RG, seeds
from params import P as REG
from sim import Raw, Scored, match, loss, owed, rates, HONEST, planted, observe, DAYS

HERE = os.path.dirname(os.path.abspath(__file__)); done = []; near = lambda a, b, e=1e-12: abs(a - b) < e
def t(name): done.append(name)
def refused(fn, *a, **k):
    try:
        with contextlib.redirect_stdout(io.StringIO()): fn(*a, **k)
    except (ValueError, SystemExit): return True
    return False


# ---- 1. matching, worked by hand (Annex F of the formalisation). Four honest pairs, one threshold ----
r = lambda S, share, new=False: Raw(float(F(share)), F(S), new, "", 0., 0., 0.)
honest = [(r("1/5", 1), F(1), .3), (r("1/2", 1), F(1), .2), (r("1/2", "1/2"), F(1), .1), (r("9/10", 1), F(1), .4)]           # what design A sees: score, credit share; deserved; weight
flat = [(r(0, 1), F(1), w) for *_, w in honest]                                                                              # design B has no score
attack = [(r("1/5", 1), r(0, 1), F(0), .5), (r("9/10", 1), r(0, 1), F(1, 2), .5)]
def cut(rows, target): s = Scored("full test"); floor = match(s, rows, False, target); return s, floor
s, floor = cut(honest, .25); assert near(floor, .05) and s.t[0] == F(1, 5) and near(s.m[0], 1 / 3)                          # .05 is lost already; two thirds of the .30 at score 1/5 make it .25
assert near(sum(v * (float(i) - s.gate(x)) for x, i, v in honest), .25)
s2, _ = cut(honest, .45); assert s2.t[0] == F(1, 2) and near(s2.m[0], .6) and near(sum(v * (float(i) - s2.gate(x)) for x, i, v in honest), .45)      # the next score is reached, and its tie is split
b, fb = cut(flat, .25); assert near(fb, 0) and b.t[0] == 0 and near(b.m[0], .75)                                             # no score: a quarter withheld from everybody alike
A = rates([(s.gate(x), i, v) for x, _, i, v in attack])[0]; B = rates([(b.gate(y), i, v) for _, y, i, v in attack])[0]
assert near(A, 5 / 9) and near(B, 2 / 3) and near(B - A, 1 / 9)                                                             # undeserved: (1/6 + 1/4) and (3/8 + 1/8), over .75
s3, f3 = cut(honest, .01); assert near(f3, .05) and s3.t[0] == 0                                                            # a target below the floor changes nothing
# a pair paid more than it deserves: 1/2 is due and 1 is paid, so the first half of any cut costs it nothing. Equal weights with a plain pair: missing = (1 - m)/2 down to m = 1/2, then 3/4 - m
over = [(r(0, 1), F(1), F(1, 2)), (r(0, 1), F(1, 2), F(1, 2))]
for miss, m_ in ((F(1, 8), F(3, 4)), (F(1, 4), F(1, 2)), (F(1, 2), F(1, 4)), (F(3, 4), F(0))): c_ = Scored("tiers only"); assert match(c_, over, False, float(miss) / .75) == 0 and near(c_.m[0], float(m_)), (miss, c_.m)
# end to end (no background trade, so that both worlds hold the same graph): thresholds set on one world must withhold exactly the stated level when that same world is scored by the test code, in both groups and for every design
Z_ = RG.size("exercise")._replace(cal_n=6, cal_new=6, comps=6, traders=0); home = RG.cal_world((0, Z_, RG.MAIN)); plan_, _ = RG.calibrate([home]); same = RG.test_world(("calibration", 0, plan_, [plan_, plan_], Z_)); hit = 0
for p_ in plan_:
    for d_, (lv, *_c) in plan_[p_].items():
        for side_ in (0, 1): assert near(same[p_][d_][side_]["cfr"], lv[0], 1e-6) and near(same[p_][d_][side_]["new"], lv[1], 1e-6), (p_, d_, side_, lv, same[p_][d_][side_]["cfr"], same[p_][d_][side_]["new"]); hit += 2
t(f"thresholds withhold exactly the level they were set for, in {hit} of {hit} checks of the test code against the calibration code")
t("matching gives the thresholds, losses and difference worked out by hand")

# ---- 2. attacker budget: counted by running the search with a stub in place of the simulator ----
def count(budget):
    real = attacker.play; attacker.play = lambda x, d, key, n, gain, **k: [(random.Random(str(sorted(x.items()))).random(), (0.,) * len(DAYS), 1., .1, (0.,) * len(DAYS))] * n
    try: x, n, asked = attacker.search(None, "ledger", ("stub",), budget, .2)
    finally: attacker.play = real
    return n, asked
full, pilot = RG.size("full").budget, RG.size("pilot").budget; counted = count(full), count(pilot)
assert counted[0][0] == attacker.tried(full) == 18 + 5 * (200 + 5 * 100) == 3518 and counted[1][0] == attacker.tried(pilot) == 158 and all(a <= REG("oracle_queries") for _, a in counted)
t(f"a full search simulates {counted[0][0]} strategies (200 random ones in EVERY round) and a pilot search {counted[1][0]}, with at most {max(a for _, a in counted)} live verdicts")

# ---- 3. operating points, fallback, gates ----
assert {k: r.point for k, r in FX.RULES.items() if r.point == FX.ABOVE} == dict.fromkeys(("F2 price", "F3", "F6"), FX.ABOVE) and set(FX.FALLBACK) == {k for k in FX.RULES if k.startswith("F2")}
_R = random.Random(5); ser = lambda m, s=.02, n=100: [_R.gauss(m, s) for _ in range(n)]; good = {k: [ser(FX.bar(k) + .05) for _ in v.versus] for k, v in FX.RULES.items()}
weak = {**good, "F2 price": [ser(-.05)]}; ask = lambda **k: FX.decide(weak, **k)["F2 price"]
assert ask() == "fails: fallback not run" and ask(fallback={"F2 price": (ser(.10), 0.)}) == "fails: kept by the fallback" and ask(fallback={"F2 price": (ser(.05), 0.)}) == ask(fallback={"F2 price": ([0.] * 9, 0.)}) == "fails: drop the class"
gone = FX.decide({**good, "F1": [ser(.1), ser(0.)]}); assert gone["F1"] == "fails" and all(v.startswith("not tested") for k, v in gone.items() if k != "F1")
m, lo, hi = FX.describe(ser(.1)); assert lo < .1 < hi and FX.describe(ser(.1), .01)[2] - FX.describe(ser(.1), .01)[1] > 5 * (hi - lo)                       # intervals exist whatever the gates say
assert FX.decide(good, shared={"F3": [.01]})["F3"] == "unresolved" and FX.decide(good)["F3"] == "holds"                    # an uncertain threshold widens the interval and can undo a result
assert FX.decide(good, drift={"F3": [ser(.06)]})["F3"].startswith("void") and FX.decide(good, drift={"F3": [ser(-.06)]})["F3"].startswith("void") and FX.decide(good, drift={"F3": [ser(.01)]})["F3"] == "holds"
assert FX.decide(good, drift={"F1": [ser(0.), ser(.06)]})["F1"].startswith("void")
t("each rule has one registered operating point; the F2 fallback, the gates, unequal honest loss and threshold error act as written")

# ---- 4. beacon ----
f = "ab" * 32; T = 1_800_000_000; ann = beacon.announcement(f, T); lead = REG("beacon_lead_hours") * 3600
assert 0 <= ann["round_time"] - (T + lead) < REG("beacon_period") and beacon.round_time(1) == REG("beacon_genesis") and beacon.round_after(beacon.round_time(77)) == 77 and beacon.round_after(beacon.round_time(77) + 1) == 78
sig = "0c" * 48; val = dict(round=ann["round"], signature=sig, randomness=hashlib.sha256(bytes.fromhex(sig)).hexdigest()); one = beacon.seed(ann, f, val)
assert one == seeds.seed_from(f, f"drand quicknet {ann['round']}", val["randomness"]) and refused(beacon.seed, ann, "cd" * 32, val) and refused(beacon.seed, ann, f, {**val, "round": val["round"] + 1}) and refused(beacon.seed, ann, f, {**val, "randomness": "00" * 32})
assert refused(beacon.seed, {**ann, "round": ann["round"] + 5, "round_time": ann["round_time"] + 15}, f, {**val, "round": val["round"] + 5}) and refused(beacon.announcement, "xyz", T)      # a round picked by hand is refused
t("the beacon round follows from the time of publication; a chosen round, another freeze or a wrong value is refused")

# ---- 5. frozen collectors, and the arm with the old rule ----
lock = json.load(open(os.path.join(HERE, "frozen-collectors.json"))); now = hashlib.sha256(open(os.path.join(HERE, "collectors.py"), "rb").read()).hexdigest(); assert lock["collectors.py"] == now
with open(os.path.join(HERE, "collectors.py")) as g, open(collectors_old._spec.origin) as h: assert g.read() == h.read()     # the old arm runs the same file
differ = {k for d in (0, 10, 90, 400) for age in (30, 365, 730) for k, v in collectors.powers(d, age).items() if v != collectors_old.powers(d, age)[k]}
assert differ == {(c, s_) for c in collectors.CLASSES for s_ in ("primary", "secondary")} and collectors.powers(400, 30) == collectors_old.powers(400, 30)
W = planted("eyes", 0, HONEST, 2, 20); tr = W.trace(); old = [c for c in W.components if observe(W, tr, c, "e", (30,)).evidence != observe(W, tr, c, "e", (30,), "old rule").evidence]; assert {W.components[c].stratum for c in old} <= set(HONEST) and len(old) < len(W.components)
t("collectors.py is the frozen file; the old arm differs in one rule, about short histories, and in nothing else")

# ---- 6. the runner's locks, and stopping and going on ----
assert refused(RG.main, ["full", tempfile.mkdtemp()])
with tempfile.TemporaryDirectory() as d:
    go = os.path.join(d, "go.json"); json.dump(dict(approved_by="nobody", audit="none", code="0" * 64, register=REG.digest), open(go, "w")); assert refused(RG.main, ["full", d, "--go", go])      # approval of other code
    out = os.path.join(d, "run"); say = io.StringIO()
    with contextlib.redirect_stdout(say): first = RG.main(["exercise", out])
    lost = [os.path.join(out, s_, "1.pkl") for s_ in ("attackers", "test-worlds")]; [os.remove(p) for p in lost]; again = io.StringIO()
    with contextlib.redirect_stdout(again): second = RG.main(["exercise", out])
    strip = lambda x: [l for l in x.getvalue().splitlines() if not l.startswith("[")]; assert first == second and strip(say) == strip(again)
    open(os.path.join(out, "seed.txt"), "w").write("another"); assert refused(RG.main, ["exercise", out]); assert refused(RG.main, ["pilot", out])
t("the full run refuses to start without approval of this exact code; a stopped run gives the same report when it goes on; a second seed is refused")

if __name__ == "__main__": print(f"{len(done)} groups of Gate B tests pass:"); [print("  ", x) for x in done]
