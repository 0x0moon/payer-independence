"""Gate B: the whole protocol of section 8, from calibration to the decision rules, in one program.

  python3 run_gate_b.py pilot OUT                               small, on tuning seeds. Never evidence
  python3 run_gate_b.py full OUT --go GO.json                   up to the freeze, then stops
  python3 run_gate_b.py full OUT --go GO.json --beacon V.json   test worlds and report, once

Every finished job is saved in OUT, so a stopped run goes on where it was. OUT belongs to
one version of the code, the register and the size: anything else is refused. The full
run needs GO.json, written by a person after the audit, naming the exact code and
register: {"approved_by": ..., "audit": ..., "code": ..., "register": ...}. It also needs
OUT/announcement.json (see beacon.py), published before the beacon value existed.
Every rate is invented [INV-21]. Do not quote any output as evidence.
"""
import argparse, json, math, os, pickle, random, statistics as st, time
from collections import namedtuple
from concurrent.futures import ProcessPoolExecutor
import beacon, falsifiers as FX
from predicate import CODE_HASH, _evaluate, phi_M, band
from attacker import play, search, summary, tried, ARMS
from power_calc import strict_rank
from seeds import freeze, seed_from
from sim import *

FULL = "full test"; OTHERS = tuple(d for d in DESIGNS if d != FULL); T0, STEP = FX.AT, FX.ABOVE; MAIN, OLD = "frozen", "old rule"
GAIN = float(max(REG("g_v"))); EST = tuple(c for c in HONEST if c != "newcomer"); LAG_FAST = max(REG("lag_fast"))      # GAIN: the richest attacker in the register
Size = namedtuple("Size", "cal cal_n cal_new worlds comps traders budget streams boots boot_worlds")
def size(name):
    g = lambda *ns: tuple(REG(n) for n in ns)
    if name == "pilot": return Size(*g("pilot_calibration", "pilot_cal_components", "pilot_cal_new", "pilot_worlds", "pilot_components", "pilot_traders"), g("pilot_rounds", "pilot_random", "pilot_ce_steps", "pilot_ce_size", "pilot_streams", "pilot_probe_cap"), *g("pilot_test_streams", "pilot_boot", "pilot_boot_worlds"))
    if name == "full": return Size(*g("calibration_worlds", "cal_components", "calibration_components", "test_worlds", "test_components", "full_traders"), (*g("adapt_rounds", "search_random", "search_ce_steps", "search_ce_size", "search_streams"), max(REG("range_probe"))), *g("adaptive_components", "boot_draws", "boot_worlds"))
    return Size(3, 1, 2, 2, 2, 20, (1, 1, 1, 1, 2, 1), 2, 2, 2)                       # "exercise": only to touch every line in the tests
def t_crit(n): return next(x / 1000 for x in range(1000, 20000) if FX.t_tail(x / 1000, n - 1) <= float(1 - REG("confidence")))      # one-sided
def upper(xs): return st.mean(xs) + t_crit(len(xs)) * st.stdev(xs) / len(xs) ** .5


# ---------- saved jobs ----------
class Store:
    """One folder per run. A job is a file; a file that exists is not computed again."""
    def __init__(self, out, scale):
        self.out = out; os.makedirs(out, exist_ok=True); me = dict(code=CODE_HASH, register=REG.digest, scale=scale); p = os.path.join(out, "identity.json")
        if os.path.exists(p) and json.load(open(p)) != me: raise SystemExit("this folder holds a run of other code, another register or another size")
        json.dump(me, open(p, "w")); self.clock = {}
    def path(self, stage, i): return os.path.join(self.out, stage, f"{i}.pkl")
    def run(self, ex, stage, fn, items):
        os.makedirs(os.path.join(self.out, stage), exist_ok=True); t = time.time(); todo = [(fn, x, self.path(stage, i)) for i, x in enumerate(items) if not os.path.exists(self.path(stage, i))]
        for _ in ex.map(job, todo): pass
        self.clock[stage] = (time.time() - t, len(todo)); print(f"[{stage}: {len(items)} jobs, {len(items) - len(todo)} already saved, {time.time() - t:.0f} s]", flush=True)
        return [pickle.load(open(self.path(stage, i), "rb")) for i in range(len(items))]


def job(a):
    fn, x, path = a; t = time.process_time(); y = fn(x)
    with open(path + ".part", "wb") as f: pickle.dump(y, f)
    os.replace(path + ".part", path); return time.process_time() - t


# ---------- calibration and matching ----------
def cal_world(a):
    """One calibration world: for every honest component its class, value, deserved share, and what each design sees at day 30."""
    w, Z, eyes = a; W = planted("calibration", w, HONEST, Z.cal_n, Z.traders)
    for i in range(Z.cal_new - Z.cal_n): W.add("newcomer", spec("newcomer", rng("calibration", w, "extra", i)), ("extra", i))
    t = W.trace(); us = [observe(W, t, c, "calibration", (FIRST,), eyes) for c in W.components]; k = REG("retired_influence_start"), REG("retired_influence_cut")
    chi = [chi_of(u.evidence[FIRST]) for u in us]; raws = {d: [Scored(d).raw(u.evidence[FIRST], x) for u, x in zip(us, chi)] for d in DESIGNS}; old = []
    for u, r in zip(us, raws[FULL]):                            # what the v0.5 stake band would have paid on the same evidence
        x = max((f.upper for f in u.evidence[FIRST].findings if f.ftype == "influence_both"), default=F(0)); old.append(r._replace(share=min(r.share, float(1 - band(x, *k)))))
    facts_ = [[f for f, tier, gone in _evaluate(u.evidence[FIRST], STANDARD, x)["facts"] if tier == "presumptive" and not gone] for u, x in zip(us, chi)]
    return dict(u=[Unit(u.stratum, u.value, u.iota, None) for u in us], raws=raws, old=old, facts=facts_)


def rows(cal, pick, w=weights): us = [u for c in cal for u in c["u"]]; return list(zip((r for c in cal for r in pick(c)), (u.iota for u in us), w(us)))
def side(R, new): return [x for x in R if x[0].new == new]
def floors(cal, pick, w=weights): R = rows(cal, pick, w); return [loss(side(R, k)) / owed(side(R, k)) for k in (False, True)]


def calibrate(cal, designs=tuple(DESIGNS)):
    """Design d and the full test are set to withhold the same honest credit: the target, or the lowest level both can reach
    if that is higher. A second point lies one step above, where the score is in use. -> {point: {design: (levels, its settings, the full test's)}}, floors"""
    R = {d: rows(cal, lambda c: c["raws"][d]) for d in {*designs, FULL}}; floor = {d: [match(Scored(d), R[d], k, None) for k in (False, True)] for d in R}
    def at(d, level):
        s = Scored(d); [match(s, R[d], bool(k), level[k]) for k in (0, 1)]; return (d, *s.t, *s.m)
    def pair(d, up): lv = [max(float(REG("total_honest_target")), floor[d][k], floor[FULL][k]) + up for k in (0, 1)]; return lv, at(d, lv), at(FULL, lv)
    return {p: {d: pair(d, up) for d in designs} for p, up in ((T0, 0.), (STEP, float(REG("matched_step"))))}, floor


def resample(a):
    """The thresholds again, from calibration worlds drawn with replacement: how far would tau have moved with other luck?"""
    b, paths, designs = a; R = rng("tuning", "resample", b); cal = [pickle.load(open(R.choice(paths), "rb")) for _ in paths]; return calibrate(cal, designs)[0]


def deployed(cal):
    """The threshold that would really be deployed (6.1): one random component per world, k-th smallest. -> per group: (k, tau or None)"""
    out = []; k = strict_rank(len(cal), float(REG("alpha_component")), float(REG("tau_confidence")))
    for new in (False, True):
        xs = sorted(rng("calibration", w, "deployed", new).choice([r.S for r in c["raws"][FULL] if r.new == new]) for w, c in enumerate(cal)); out.append((k, float(xs[k - 1]) if k else None))
    return out


# ---------- test worlds and attackers ----------
def outcomes(raw, cfg):
    """Credit standing at each review for every component. What is withdrawn never comes back."""
    s = Scored(*cfg); got = []
    for rs in raw[cfg[0]]:
        c = [s.gate(r) for r in rs]; [c.__setitem__(j, min(c[j - 1], c[j])) for j in range(1, len(c))]; got.append(c)
    return got


def test_world(a):
    seed, w, plan, boots, Z = a; W = planted(seed, w, HONEST + ATTACKS + STRESS, Z.comps, Z.traders); t = W.trace(); us = [observe(W, t, c, seed) for c in W.components]; wt, pp = weights(us), per_pair(us); J = range(len(DAYS))
    chi = [[chi_of(u.evidence[x]) for x in DAYS] for u in us]; raw = {d: [[s.raw(u.evidence[x], c) for x, c in zip(DAYS, cs)] for u, cs in zip(us, chi)] for d in DESIGNS for s in (Scored(d),)}; out = {}
    young = [r[0].new for r in raw[FULL]]                       # a group is what the TEST sees as new, here and in calibration. A payee with one customer is in it
    pick = lambda got, ns, j, z, new=None: [(g[j], u.iota, x) for g, u, x, y in zip(got, us, z, young) if u.stratum in ns and new in (None, y)]; bad = lambda cfg: rates(pick(outcomes(raw, cfg), ATTACKS, -1, wt))[0]
    def run(cfg):
        g = outcomes(raw, cfg); return dict(cfa=[rates(pick(g, ATTACKS, j, wt))[0] for j in J], cfr=rates(pick(g, HONEST, 0, wt, False))[1], new=rates(pick(g, HONEST, 0, wt, True))[1], pair=rates(pick(g, HONEST, 0, pp, False))[1],
                    case={c: (sum(float(i) * x for _, i, x in pick(g, (c,), 0, wt)), rates(pick(g, (c,), 0, wt))[1], *(rates(pick(g, (c,), j, wt))[0] for j in J)) for c in HONEST + ATTACKS + STRESS})
    for p in plan: out[p] = {d: (run(mine), run(full)) for d, (_, mine, full) in plan[p].items()}
    near = [(k, r.point, r.versus[0][0]) for k, r in FX.RULES.items() if r.versus[0][1] == FX.PLANTED]
    out["boot"] = {k: [bad(b[p][d][1]) - bad(b[p][d][2]) for b in boots] for k, p, d in near}; out["spread"] = {}
    for k, p, d in near:                                       # per attack stratum: count, mean and variance of the difference in undeserved credit. Feeds the pilot's correlation and discordance
        x, y = outcomes(raw, plan[p][d][1]), outcomes(raw, plan[p][d][2])
        for c in ATTACKS: ds = [max(0., g[-1] - float(u.iota)) - max(0., h[-1] - float(u.iota)) for g, h, u in zip(x, y, us) if u.stratum == c]; out["spread"][k, c] = (len(ds), st.mean(ds), st.variance(ds) if len(ds) > 1 else 0.)
    out["merge"] = sum(x * r[0].lineage for x, r in zip(wt, raw[FULL])) / sum(wt); return out


def tune(a): cfg, arm, eyes, budget = a; return search(Scored(*cfg), arm, ("tuning", "attack", cfg[0], arm, *([] if eyes == MAIN else [eyes])), budget, GAIN, eyes=eyes)
def attack(a): cfg, arm, eyes, x, seed, w, n = a; return summary(play(x, Scored(*cfg), (seed, "adaptive", cfg[0], arm, w), n, GAIN, eyes=eyes))


def in_model(a):
    """F4: attacks that obey every assumption of M. Detection is estimated on tuning streams, cost is measured on test streams."""
    lag, cfg, seed, Z = a; s = Scored(*cfg); r = REG("r_base")
    x = dict(own="separate", ret=1., off=0., lag=lag, before=False, hops=0, dest="fresh", split=1, false_invoice=False, nominee=False, days=max(REG("history_established")), parties=max(REG("parties_established")), forge=0., probe=1, regular=False, funder=0., funders=1)
    many = lambda k, n: [o[4][-1] for o in play(x, s, k, n, GAIN)]; n = min(Z.streams, REG("pilot_test_streams")); xs = many(("tuning", "model", lag), 2 * n * min(Z.worlds, 2 * n))
    est = min(1., upper(xs)); series = [st.mean(many((seed, "model", lag, w), n)) for w in range(Z.worlds)]; c = float(r * F(lag, REG("year_days")))      # the upper end, so that Phi_M is not beaten by an error in its own estimate
    phi = phi_M([lag], lambda l: 1 - q(est), f=F(0), r=r, z=F(0), bond=F(0), carry_days=0, pi_struct=F(0)); return lag, est, st.mean(series), float(phi[0]) if phi else None, [c / k if k else c * REG("oracle_queries") for k in series]


def duels():
    """Every comparison that needs an attacker: (label, alternative design, arm, operating point). The F2 fallbacks are searched BEFORE the freeze, so none can be added later."""
    return [(k, d, arm, r.point) for k, r in FX.RULES.items() for d, arm in r.versus if arm != FX.PLANTED] + [("fallback " + k, d, arm, FX.RULES[k].point) for k, (d, arm) in FX.FALLBACK.items()]


def common(boot):
    """Variance of a mean effect across resamples of the calibration worlds: error that all test worlds share."""
    return st.variance(boot) if len(boot) > 1 else 0.


# ---------- the run ----------
def before(ex, S, Z):
    """Everything up to the freeze."""
    cal = S.run(ex, "calibrate", cal_world, [(w, Z, MAIN) for w in range(Z.cal)]); plan, floor = calibrate(cal); oldcal = S.run(ex, "calibrate-old-rule", cal_world, [(w, Z, OLD) for w in range(Z.cal)]); oldplan, oldfloor = calibrate(oldcal, ("control only",))
    boots = S.run(ex, "resample", resample, [(b, [S.path("calibrate", i) for i in range(Z.cal)], OTHERS) for b in range(Z.boots)]); full = plan[T0][OTHERS[0]][2]
    full = calibrate(cal, (FULL,))[0][T0][FULL][1]; need = {(full, arm, MAIN): None for arm in ARMS}
    for _, d, arm, p in duels(): need[plan[p][d][1], arm, MAIN] = need[plan[p][d][2], arm, MAIN] = None
    for d, arm in FX.RULES["F1"].versus: need[oldplan[T0][d][1], arm, OLD] = need[oldplan[T0][d][2], arm, OLD] = None
    jobs = list(need); found = dict(zip(jobs, S.run(ex, "attackers", tune, [(*j, Z.budget) for j in jobs])))
    settings = dict(plan=plan, full=full, old=oldplan, boots=boots, size=Z._asdict()); frozen = freeze(settings, sorted((str(k), sorted(v[0].items())) for k, v in found.items()))
    return dict(cal=cal, plan=plan, floor=floor, oldplan=oldplan, oldfloor=oldfloor, oldcal=oldcal, boots=boots, full=full, found=found, frozen=frozen)


def after(ex, S, Z, B, seed):
    """Everything that needs the test seed."""
    ws = S.run(ex, "test-worlds", test_world, [(seed, w, B["plan"], B["boots"], Z) for w in range(Z.worlds)]); found = B["found"]
    res = S.run(ex, "test-attackers", attack, [(*k, v[0], seed, w, Z.streams) for k, v in found.items() for w in range(Z.worlds)]); A = {k: res[i * Z.worlds:(i + 1) * Z.worlds] for i, k in enumerate(found)}
    again = {}                                                  # the same attackers and streams under resampled thresholds
    for _, d, arm, p in duels():
        for side_ in (1, 2):
            k = B["plan"][p][d][side_], arm, MAIN
            for b in B["boots"]: again[b[p][d][side_], arm, MAIN, k] = None
    again = [x for x in again if x[0] != x[3][0]]; part = min(Z.boot_worlds, Z.worlds)
    r2 = S.run(ex, "test-attackers-resampled", attack, [(cfg, arm, eyes, found[k][0], seed, w, Z.streams) for cfg, arm, eyes, k in again for w in range(part)]); C = {x: r2[i * part:(i + 1) * part] for i, x in enumerate(again)}
    mod = S.run(ex, "in-model", in_model, [(l, B["full"], seed, Z) for l in (LAG_FAST // 2, FIRST + 1, REG("taper_start") + 1, LAST + 1)])
    def duel(d, arm, p):
        k1, k2 = ((B["plan"][p][d][i], arm, MAIN) for i in (1, 2)); xs = [x[1][-1] - y[1][-1] for x, y in zip(A[k1], A[k2])]; f = lambda k, cfg: st.mean(o[1][-1] for o in (A[k] if cfg == k[0] else C[cfg, arm, MAIN, k])[:part])
        return xs, common([f(k1, b[p][d][1]) - f(k2, b[p][d][2]) for b in B["boots"]])
    return dict(ws=ws, A=A, mod=mod, duel={(d, arm, p): duel(d, arm, p) for _, d, arm, p in duels()})


def verdicts(B, R):
    """Per-world series into the decision rules. The registered point decides; the other planted point is only described."""
    data, shared, drift, other = {}, {}, {}, {}
    for k, r in FX.RULES.items():
        near = r.versus[0][1] == FX.PLANTED; gap = lambda d, key, p=r.point: [w[p][d][0][key] - w[p][d][1][key] for w in R["ws"]]
        planted_ = lambda p: [w[p][r.versus[0][0]][0]["cfa"][-1] - w[p][r.versus[0][0]][1]["cfa"][-1] for w in R["ws"]]
        got = [(planted_(r.point), common([st.mean(x) for x in zip(*(w["boot"][k] for w in R["ws"]))]))] if near else [R["duel"][d, arm, r.point] for d, arm in r.versus]
        data[k], shared[k] = [x for x, _ in got], [v for _, v in got]; drift[k] = [gap(d, "new" if arm == FX.NEW else "cfr") for d, arm in r.versus]
        if near: other[k] = planted_(STEP if r.point == T0 else T0)
    fall = {k: R["duel"][d, arm, FX.RULES[k].point] for k, (d, arm) in FX.FALLBACK.items()}; ok4 = FX.f4([c for *_, c in R["mod"]], [phi for *_, phi, _ in R["mod"]])
    return dict(data=data, shared=shared, drift=drift, other=other, fall=fall, ok4=ok4, out=FX.decide(data, ok4, shared, drift, fall))


def report(S, Z, scale, B, R):
    n = Z.worlds; ws = R["ws"]; m = lambda f: st.mean(f(w) for w in ws); cal, plan, floor = B["cal"], B["plan"], B["floor"]; mine = lambda c: c["raws"][FULL]; V = verdicts(B, R); L = lambda k: [f"{x:+.3f}" for x in k]
    print(f"GATE B, {scale.upper()} SIZE. INVENTED RATES. NOT EVIDENCE.\n" + ("Test streams come from tuning seeds: this output may not be used to judge any claim.\n" if scale != "full" else ""))
    best = lambda arm, d=B["full"]: st.mean(o[1][-1] for o in R["A"][d, arm, MAIN])
    print(f"FIRST, THE LIMIT NO DESIGN HERE GETS PAST\nAn attacker who may also return value OFF the ledger keeps {best('any route'):.0%} of its undeserved credit at day {LAST}. On the ledger only: {best(FX.LEDGER):.0%}. Posing as a newcomer: {best(FX.NEW):.0%}.\nNothing that reads a ledger sees the first of these. The rules below are judged on the other two.")
    per = [floors([c], mine)[0] for c in cal]; up = upper(per); print(f"\nHONEST CREDIT WITHHELD WITH NO THRESHOLD, day {FIRST}\n{'':46}{'established':>12}{'newcomers':>11}")
    for text, c_, pick, w in (("weighted by dollars (primary)", cal, mine, weights), ("each pair once (second)", cal, mine, per_pair), ("primary, with the v0.5 stake band instead", cal, lambda c: c["old"], weights),
                              ("primary, if every unpriced term is later priced", cal, lambda c: [r._replace(share=r.share + r.recoverable) for r in mine(c)], weights), ("primary, under the old collector rule", B["oldcal"], mine, weights)): print(f"{text:48}{floors(c_, pick, w)[0]:10.3f}{floors(c_, pick, w)[1]:11.3f}")
    print(f"upper 95% bound over {len(per)} worlds {up:.3f}, against the 10% cap: {'inside' if up < float(REG('total_honest_target')) else 'MISSED'}")
    X = rows(cal, mine); E = side(X, False); print("where it goes, established:", ", ".join(f"{w} {loss([x for x in E if x[0].why == w]) / owed(E):.3f}" for w in ("tier", "chi", "f", "g", "coverage")))
    fs = [f for c in cal for f in c["facts"]]; P_ = [(x, f) for x, f in zip(X, fs) if not x[0].new]; print("tier: a presumed fact that was not rebutted. By fact (one pair can have two):", ", ".join(f"{k} {loss([x for x, f in P_ if x[0].why == 'tier' and k in f]) / owed(E):.3f}" for k in sorted({k for f in fs for k in f})))
    print("of the total, uncertainty margin:", f"{sum(min(float(r.margin), max(0., float(i) - r.share)) * float(v) for r, i, v in E) / owed(E):.3f}")
    us = [u for c in cal for u in c["u"]]; print("by class:", ", ".join(f"{c} {loss([x for x, u in zip(X, us) if u.stratum == c]) / owed([x for x, u in zip(X, us) if u.stratum == c]):.2f}" for c in HONEST))
    for g, (k, tau) in zip(("established", "newcomers"), deployed(cal)): print(f"threshold that would be deployed, {g}: " + (f"rank {k} of {len(cal)}, tau {tau:.3f}" if k else f"none: {len(cal)} worlds are too few"))
    print(f"\nPLANTED CASES, full test at the target. Accept: undeserved credit still standing at day {', '.join(map(str, DAYS))}\n{'case':28}{'deserves':>9}{'false rej':>10}{'accept':>9}{'':>8}{'':>8}"); any_d = OTHERS[0]
    for c in HONEST + ATTACKS + STRESS: r = lambda k: m(lambda w: w[T0][any_d][1]["case"][c][k]); print(f"{c:28}{r(0):9.2f}{r(1):10.2f}{r(2):9.2f}{r(3):8.2f}{r(4):8.2f}")
    for p, text in ((T0, "at the target, or the lowest level both can reach"), (STEP, "one step higher, where the score is in use")):
        print(f"\nPLANTED ATTACKS, each design against the full test, {text}\n{'':16}{'calibration':>15}{'honest loss on test worlds':>34}{'undeserved credit, day ' + str(LAST):>32}\n{'design':16}{'floor':>8}{'level':>7}{'design':>9}{'full':>7}{'gap and its error':>18}{'design':>14}{'full':>7}{'difference and its range':>28}")
        for d in OTHERS:
            a, b = (lambda w: w[p][d][0]), (lambda w: w[p][d][1]); diff = [a(w)["cfa"][-1] - b(w)["cfa"][-1] for w in ws]; gap = [a(w)["cfr"] - b(w)["cfr"] for w in ws]
            print(f"{d:16}{floor[d][0]:8.3f}{plan[p][d][0][0]:7.3f}{m(lambda w: a(w)['cfr']):9.3f}{m(lambda w: b(w)['cfr']):7.3f}{st.mean(gap):+11.3f} {FX.spread(gap):.3f}{m(lambda w: a(w)['cfa'][-1]):14.3f}{m(lambda w: b(w)['cfa'][-1]):7.3f}{st.mean(diff):+12.3f} ({min(diff):+.3f} to {max(diff):+.3f})")
    names = {}; [names.setdefault((plan[p][d][i], arm, MAIN), []).append(k + (" (alternative)" if i == 1 else " (full test)")) for k, d, arm, p in duels() for i in (1, 2)]
    print(f"\nADAPTIVE ATTACKERS, optimised against each design before the freeze ({next(iter(B['found'].values()))[1]} strategies each, {max(v[2] for v in B['found'].values())} verdicts at most)\n{'design':16}{'arm':13}{'collectors':11}" + "".join(f"{f'CFA {d}':>9}" for d in DAYS) + f"{'profit':>9}{'cost':>8}   strategy")
    for k, (x, *_) in B["found"].items():
        a = R["A"][k]; g = lambda f: st.mean(map(f, a)); (cfg, arm, eyes) = k
        note = ", ".join([x["own"], f"return {x['ret']:.2f} {x['lag']} days {'before' if x['before'] else 'after'}, {x['hops']} hops, {x['dest']}", *([f"off-ledger {x['off']:.2f}"] if x["off"] else []), f"{x['days']} days old", f"{x['probe']} set-ups", *(z for z in ("nominee", "false_invoice") if x[z]), *([f"{x['split']} wallets"] if x["split"] > 1 else []), *([f"{x['funder']:.2f} funded by {x['funders']}"] if x["own"] == "separate" and x["funder"] and x["funders"] else [])])
        print(f"{cfg[0]:16}{arm:13}{eyes:11}" + "".join(f"{g(lambda y: y[1][j]):9.3f}" for j in range(len(DAYS))) + f"{g(lambda y: y[0]):+9.3f}{g(lambda y: y[2]):8.3f}   {note}" + (f"   [{'; '.join(names[k])}]" if k in names else ""))
    print("\nIN-MODEL CHECK: lag, share kept (tuning, upper end; test), Phi_M, realised cost per credited dollar")
    for l, e, r_, phi, c in R["mod"]: print(f"  {l:4} {e:.3f} {r_:.3f} {'never credited' if phi is None else f'{phi:.4f}'} {st.mean(c):.4f}")
    print(f"\nDECISION RULES on {n} worlds" + ("" if scale == "full" else ", to show that they run. These are not findings") + f"\nF4: {'passes' if V['ok4'] else 'fails'}   F5: {FX.f5([w[T0][any_d][1]['case']['newcomer'][1] for w in ws])}   F8: {FX.f8([w['merge'] for w in ws])} ({m(lambda w: w['merge']):.4f} of value depends on the way of counting)")
    print(f"{'rule':16}{'judged at':>10}{'bar':>7}{'effect':>8}{'plain 95% interval':>20}{'share from tau':>16}{'honest-loss gap':>17}{'other point':>13}   outcome")
    for k, r in FX.RULES.items():
        for xs, v, g in zip(V["data"][k], V["shared"][k], V["drift"][k]): e, lo, hi = FX.describe(xs, v); s = FX.spread(xs, v) ** 2; print(f"{k:16}{r.point:>10}{FX.bar(k):+7.2f}{e:+8.3f}{lo:+11.3f} to{hi:+7.3f}{(v / s if s else 0):16.0%}{st.mean(g):+17.3f}{(f'{st.mean(V['other'][k]):+.3f}' if k in V['other'] else ''):>13}   {V['out'][k]}")
    for k, (xs, v) in V["fall"].items(): e, lo, hi = FX.describe(xs, v); print(f"{'  fallback ' + k[3:]:26}{float(REG('F1_margin')):+7.2f}{e:+8.3f}{lo:+11.3f} to{hi:+7.3f}{'':46}   {FX.second_chance(xs, v)}, if its rule fails")
    if V["out"]["F1"] != "holds": print("F1 does not hold, so no other claim is made. The effects and intervals above are DESCRIPTIVE. They are printed because the plan promised them, and they prove nothing.")
    print("\nSENSITIVITY: F1 again with the OLD collector rule, the one replaced after results were seen (8.9). It decides nothing")
    for d, arm in FX.RULES["F1"].versus: k1, k2 = ((B["oldplan"][T0][d][i], arm, OLD) for i in (1, 2)); xs = [x[1][-1] - y[1][-1] for x, y in zip(R["A"][k1], R["A"][k2])]; e, lo, hi = FX.describe(xs); print(f"  {arm:14} effect {e:+.3f} ({lo:+.3f} to {hi:+.3f}); the full test lets {st.mean(y[1][-1] for y in R['A'][k2]):.3f} through")
    if scale == "pilot": measure(S, Z, B, R)
    return V


def measure(S, Z, B, R):
    """What the pilot is for: are the three assumptions behind the sample size, and the run time, right?"""
    from power_calc import eff
    icc = []; psi = []
    for k in R["ws"][0]["spread"]:
        g = [w["spread"][k] for w in R["ws"]]; c = g[0][0]; within = st.mean(v for _, _, v in g); between = c * st.variance([x for _, x, _ in g]); tot = between + (c - 1) * within; psi.append(st.mean(v + x * x for _, x, v in g)); icc += [((between - within) / tot, tot)] if tot else []
    rho = sum(a * b for a, b in icc) / sum(b for _, b in icc) if icc else 0.; ad = [st.variance(xs) * Z.streams for xs, _ in R["duel"].values()]
    print(f"\nPILOT MEASUREMENTS, {Z.worlds} worlds: too few for a firm answer, enough to see a gross error\n{'':52}{'assumed':>9}{'measured':>10}")
    for text, a, b in (("correlation inside a world (icc)", float(REG("icc")), rho), ("discordance on planted attacks, mean over rules", float(REG("discordance")), st.mean(psi)), ("  the largest for any rule and attack", float(REG("discordance")), max(psi)), ("discordance, adaptive attackers, mean", float(REG("adaptive_discordance")), st.mean(ad)), ("  the largest for any comparison", float(REG("adaptive_discordance")), max(ad))): print(f"{text:52}{a:9.3f}{b:10.3f}")
    big = size("full"); T = {k: t * os.cpu_count() / max(1, c) for k, (t, c) in S.clock.items()}; each = lambda z: tried(z.budget) * z.streams
    if all(S.clock[k][1] for k in ("calibrate", "attackers", "test-worlds", "test-attackers")):
        comps = lambda z: z.cal_n * len(EST) + z.cal_new; jobs = len(B["found"]); search_ = T["attackers"] * tried(big.budget) / tried(Z.budget) * big.budget[4] / Z.budget[4]
        rows_ = [("calibration, both rules", 2 * T["calibrate"] * big.cal * comps(big) / comps(Z)), ("test worlds, without the largest splits", T["test-worlds"] * big.worlds * big.comps / Z.comps), ("attacker search, with up to 5 set-ups", search_ * jobs), ("frozen attackers", T["test-attackers"] * jobs * big.worlds * big.streams / Z.streams)]
        print("\nTIME THE FULL RUN WOULD TAKE, one core, scaled from this pilot"); [print(f"  {a:44}{b / REG('hour_seconds'):8.1f} hours") for a, b in rows_]; print(f"  attacker search if up to 100 set-ups are really tried: up to {float(max(REG('range_probe'))) / Z.budget[5]:.0f} times the third line")


def main(argv=None):
    p = argparse.ArgumentParser(); p.add_argument("scale", choices=("pilot", "full", "exercise")); p.add_argument("out"); p.add_argument("--go"); p.add_argument("--beacon"); a = p.parse_args(argv); Z = size(a.scale)
    if a.scale == "full":
        go = json.load(open(a.go)) if a.go else {}
        if not go.get("approved_by") or not go.get("audit") or go.get("code") != CODE_HASH or go.get("register") != REG.digest: raise SystemExit(f"the full run needs --go: a file in which a person approves this exact code and register after the audit.\ncode {CODE_HASH}\nregister {REG.digest}")
    S = Store(a.out, a.scale)
    with ProcessPoolExecutor() as ex:
        B = before(ex, S, Z); json.dump(dict(freeze=B["frozen"], code=CODE_HASH, register=REG.digest), open(os.path.join(a.out, "freeze.json"), "w"))
        if a.scale == "full":
            ann = os.path.join(a.out, "announcement.json")
            if not a.beacon or not os.path.exists(ann): print(f"FROZEN: {B['frozen']}\nNow announce it: python3 beacon.py {B['frozen']} UNIX_TIME > {ann}\nPublish that text, wait for its round, save the value, and start again with --beacon."); return None
            seed = beacon.seed(json.load(open(ann)), B["frozen"], json.load(open(a.beacon)))
        else: seed = seed_from(B["frozen"], f"{a.scale}, tuning seed, no beacon", "fixed text, chosen by the author")
        used = os.path.join(a.out, "seed.txt")
        if os.path.exists(used) and open(used).read() != seed: raise SystemExit("this run already has a test seed. A second one is allowed only in a new folder, with the reason published")
        open(used, "w").write(seed); print(f"freeze {B['frozen']}\ntest seed {seed}\n"); return report(S, Z, a.scale, B, after(ex, S, Z, B, seed))


if __name__ == "__main__": main()
