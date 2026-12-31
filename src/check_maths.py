"""Randomised checks for v0.7, each against an independent method where one exists.
Run: python3 check_maths.py [scoring|authority|circuits|margin|bands|cost|calibration]"""
import contextlib, io, itertools, random, sys
from fractions import Fraction as F
import predicate as M
from predicate import *
from predicate import _evaluate as evaluate
from params import P as REG
import labels
from labels import Hidden, label, true_chi

R = random.Random(20261230)
fr = lambda a, b, d=20: F(R.randint(a, b), d)
A = lambda *k: tuple(Att(s, about, rec, None) for s, about, rec in k)
FULLSEARCH = INSTRUMENTS
gov = lambda k, party, right, rec, src="signed_registry", ins=FULLSEARCH, span=(-9, 9): Governance(k, party, right, ins, *span, A((src, right, rec)))
PLAIN = lambda d: F(1)
NOBODY = View({}, lambda t: t.z, ())
FULL = tuple(Check(c, s, F(1), A(("model", "look", "k"))) for c in CLASSES for s in SLOTS)
PAY = Transfer("t0", 0, "a", "b", F(100), F(1), F(1), F(1), True, A(("ledger", "amount", "l"), ("model", "price", "q")))


def case(checks=FULL, findings=(), transfers=(PAY,), links=(), stakes=(), rulings=(), asof=30, profile=None, governance=(), levies=()):
    return Case("t0", "a", "b", 0, asof, tuple(checks), tuple(findings), transfers, tuple(links), tuple(stakes), profile, tuple(rulings), tuple(governance), tuple(levies))


def move(i, u, v, amt, z, claim=False, day=1, width=0):
    lo, hi = max(F(0), z - width), min(F(1), z + width)
    return Transfer(i, day, u, v, F(amt), lo, z, hi, claim, A(("ledger", "amount", i), ("model", "price", i)))


def rnd_find(i):
    t = R.choice(sorted(RULES)); _, role, needs, _ = RULES[t]
    v = fr(0, 20) if t in ("discretionary_funder", "influence_both") else F(R.random() < .8)
    lo, up = (v * fr(0, 20), v + (1 - v) * fr(0, 20)) if t in ("discretionary_funder", "influence_both") else (v * F(R.random() < .5), v)
    src = R.choice(["ledger", "model", "signed_registry", "adjudicator"])
    return Finding(t, R.choice(["k1", "k2"]) if needs else None, v, lo, up, A(*[(src, x, f"r{R.randint(0, 6)}") for x in ("amount", "discretion")[:R.randint(1, 2)]]))


def scoring(N=700):
    for rule in ("product", "min"):
        pol = Policy(core_rule=rule); seen = [0] * 4; sens = 0
        for _ in range(N):
            ch = [Check(c, s, fr(14, 20), A(("model", "x", "k"))) for c in CLASSES for s in SLOTS if R.random() < .97]
            fs = [rnd_find(i) for i in range(R.choice([0, 0, 1, 2, 3]))]
            rl = [Ruling(f.ftype, f.link, tuple(sorted({a.record for g in fs if (g.ftype, g.link) == (f.ftype, f.link) for a in g.atts})), "measurement", True, ()) for f in fs if R.random() < .5]
            ts = (PAY, move("r", "b", "a", R.randint(0, 100), F(0)))
            d = evaluate(case(ch, fs, ts, rulings=rl), pol); seen[d["verdict"]] += 1; sens += (d["lineage_loss"] > 0)
            better = lambda x, y: x["S"] >= y["S"] and x["verdict"] >= y["verdict"] and x["share"] >= y["share"]
            assert better(d, evaluate(case(ch, fs + [rnd_find(9)], ts, rulings=rl), pol))                        # PO1
            x = R.randrange(len(ch)); assert better(d, evaluate(case(ch[:x] + ch[x + 1:], fs, ts, rulings=rl), pol))  # PO2
            more = ts + (move("r2", "b", "a", R.randint(0, 50), fr(0, 20)),)
            assert better(d, evaluate(case(ch, fs, more, rulings=rl), pol))                                       # more returns
            c2, f2 = ch[:], fs[:]; R.shuffle(c2); R.shuffle(f2); assert evaluate(case(c2, f2, ts[::-1], rulings=rl), pol) == d  # PO3
            assert d["S"] <= min(coverage(ch, c, pol) for c in CORE) and d["S_merged"] >= d["S"]                  # PO4, D5
            if fs: assert evaluate(case(ch, fs + [R.choice(fs)], ts, rulings=rl), pol) == d                       # a repeat changes nothing
        print(f"scoring [{rule}] ok on {N};", dict(zip(NAMES, seen)), "lineage-sensitive", sens)


def rnd_hidden():
    ps = ["p", "q", "m"]; pick = lambda k: {x for x in ps if R.random() < k}
    fund = {x: [(R.choice(ps), R.randint(1, 20), R.random() < .7, R.random() < .6) for _ in range(R.randint(1, 3))] for x in "ab"}
    own = R.choice([{}, {"q": "p"}, {"q": "p", "p": "m"}, {"q": "p", "p": "q"}])
    return Hidden("a", "b", 0, [("t0", 0, "a", "b", F(10), F(1), True)], own, [], {x: pick(.5) for x in "ab"}, {x: pick(.15) for x in "ab"}, fund, True, "pair")


def authority(N=2500):
    """PO9. Exact proof-grade records settle both limbs. Missing or weaker ones are only sound."""
    pol = Policy(); n = [0, 0]; partial = 0
    for _ in range(N):
        h = rnd_hidden(); L = label(h, 30); n[L["structural"]] += 1; own = lambda s: labels.root(h, s)
        rows = {x: [(own(s), a, so, d) for s, a, so, d in h.funding[x]] for x in "ab"}; ks = sorted({own(p) for p in "pqm"})
        phi = {k: min(funded_share(10, rows[x], k) for x in "ab") for k in ks}
        assert max(phi.values()) == L["phi"]                                                    # two separate funding routines agree
        may = {x: {own(p) for p in h.authorise[x]} for x in "ab"}; block = {x: {own(p) for p in h.veto[x]} for x in "ab"}
        G = [gov(k, x, "authorise", f"a{k}{x}") for x in "ab" for k in ks if k in may[x]] + [gov(k, x, "no_veto", f"v{k}{x}") for x in "ab" for k in ks if block[x] <= {k}]
        both = [k for k in ks if all(k in may[x] and block[x] <= {k} for x in "ab")]
        def E(lo, gs): return dict(governance=gs, findings=[Finding("authorises_both", k, F(1), F(1), F(1), A(("model", "authorise", "1"))) for k in both] +
                                   [Finding("discretionary_funder", k, p, lo(p), p, A(("ledger", "amount", "3"), ("signed_registry", "discretion", "4"))) for k, p in phi.items() if p])
        d = evaluate(case(**E(lambda v: v, G)), pol)
        assert (d["verdict"] == REJECT) == L["structural"]                                # exact records settle it
        if not L["structural"]: assert d["share"] == L["iota"]                            # and the band matches the definition
        e = evaluate(case(**E(lambda v: v * fr(0, 20), [g for g in G if R.random() < .7])), pol)
        if e["verdict"] == REJECT: assert L["structural"]; partial += 1                   # weaker records are only sound
    print("authority and funding: exact records REJECT <=> structural; weaker records sound; ok on", N, n, "partial rejects", partial)


def min_cut(cap, s, t):
    nodes = sorted({x for e in cap for x in e} - {s, t}, key=repr); best = None
    for bits in itertools.product((0, 1), repeat=len(nodes)):
        side = {s} | {x for x, b in zip(nodes, bits) if b}; c = sum(v for (a, b), v in cap.items() if a in side and b not in side)
        best = c if best is None or c < best else best
    return best


def rnd_graph(n=4, m=5, width=0, far=30):
    ns = "abcd"[:n]; ts = [PAY._replace(z=(z := fr(0, 20)), z_low=max(F(0), z - width), z_high=min(F(1), z + width), amount=F(R.randint(1, 9)))]
    for i in range(R.randint(0, m)):
        u, v = R.sample(ns, 2); ts.append(move(f"x{i}", u, v, R.randint(1, 9), R.choice([F(0), F(1), fr(0, 20)]), R.random() < .3, R.randint(-far, far), width))
    return ts


def circuits(N=2500):
    hidden = lambda ts, own={}, st=(): Hidden("a", "b", 0, [(t.id, t.day, t.src, t.dst, t.amount, t.z, t.claim) for t in ts], own, list(st), {"a": {"a"}, "b": {"b"}}, {"a": set(), "b": set()}, {"a": [], "b": []}, True, "pair")
    smooth = lambda d: taper(d, REG("taper_start"), REG("taper_end"), REG("taper_shape")); diluted = 0
    def chi(ts, own={}, st=(), x="a", y="b", w=PLAIN, claim=None):
        return circularity(ts, claim or next(t.id for t in ts if (t.src, t.dst) == (x, y) and t.claim), list(st), View(own, lambda t: t.z, ()), w)
    def borne(ts, own={}, st=(), w=PLAIN):
        """Dollars charged to t0 and to every earlier claim of the pair together (the R part)."""
        T = next(t for t in ts if t.id == "t0"); net = network(ts, T, list(st), View(own, lambda t: t.z, ()), w); before = sum(charges(net, T, w).values(), F(0)); v = F(T.amount)
        return before + min(v, max(net[4] * v, net[3](sum((t.amount for t in net[0]), v), net[2](net[1])[0]) - before))
    ts = [PAY._replace(amount=F(9), z=F(4, 5)), move("x0", "b", "c", 3, F(0)), move("x2", "c", "a", 4, F(1)), move("e0", "a", "b", 3, F(17, 20), True, -229)]; st = [("b", "k", F(1, 4)), ("a", "k", F(1, 20)), ("a", "c", F(1, 2)), ("b", "a", F(1, 5))]
    y, got = (chi(x, st=st) for x in (ts, ts[:2] + [ts[2]._replace(z=F(0))] + ts[3:])); moved = int(got < y); assert borne(ts[:2] + [ts[2]._replace(z=F(0))] + ts[3:], st=st) >= borne(ts, st=st)     # the smallest known case of `moved`
    for i in range(N):
        ts = rnd_graph(far=800 if i % 2 else 30) + [move(f"e{k}", "a", "b", R.randint(1, 9), fr(0, 20), True, R.randint(-600, 0)) for k in range(R.choice((0, 0, 1, 3)))]; x = chi(ts, w=smooth); assert 0 <= x <= 1
        st = [("b", "k", fr(0, 10)), ("a", "k", fr(0, 10)), ("a", "c", fr(0, 10)), ("b", "a", fr(0, 10))] if R.random() < .5 else []
        assert chi(ts, st=st, w=smooth) == true_chi(hidden(ts, st=st), 800)                    # two separate implementations, stakes and taper included
        if i < 150:
            cap = {}
            for _ in range(R.randint(3, 9)):
                u, v = R.sample("stuvw", 2); cap[u, v] = F(R.randint(1, 9), R.randint(1, 4))
            assert max_flow(cap, "s", "t") == min_cut(cap, "s", "t") == labels._flow({tuple({"s": "S", "t": "T"}.get(q, q) for q in e): c for e, c in cap.items()})
        y = chi(ts, st=st); other = R.sample("abcd", 2); first = not any(t.claim and (t.src, t.dst) == ("a", "b") and order(t) < (0, "t0") for t in ts)
        assert chi(ts + [move("late", "a", "b", R.randint(1, 900), F(1), True, 20)], st=st) == y; diluted += y > 0      # NO DILUTION: later business between the two changes nothing
        j = R.randrange(1, len(ts)) if len(ts) > 1 else 0; low = ts[:]; low[j] = ts[j]._replace(z=ts[j].z * fr(0, 20))
        for worse, own in ((ts, {"d": "c"}), (ts + [move("n", *other, R.randint(1, 9), fr(0, 20))], {}), (low, {})):       # merging two outsiders, another transfer, a lower z
            if st and own: continue
            assert borne(worse, own, st) >= borne(ts, {}, st); got = chi(worse, own, st)       # what the pair has borne up to t0 never falls ...
            assert got >= y or not first; moved += got < y                                      # ... and t0 itself bears less only if an EARLIER claim now bears more
        n = R.randint(2, 6); zz = fr(0, 20); ring = [move(f"g{k}", f"n{k}", f"n{(k+1)%n}", 7, F(0), True) for k in range(n)]
        assert all(chi(ring, x=f"n{k}", y=f"n{(k+1)%n}") == 1 for k in range(n))                # a ring that delivers nothing
        ring[0] = ring[0]._replace(z=F(1)); assert all(chi(ring, x=f"n{k}", y=f"n{(k+1)%n}") == 1 for k in range(n))  # with one real purchase
        real = [t._replace(z=zz) for t in ring]; assert chi(real, x="n0", y="n1") == (0 if n > 2 and zz == 1 else 1 - zz)     # equal z
        s = R.randint(0, 100); pay = PAY._replace(z=fr(0, 20)); cut = fr(0, 20)
        for own in ([], [("a", "k", cut), ("a", "j", 1 - cut)]):                               # however the payer is owned
            assert chi([pay, move("r", "b", "a", s, F(0))], st=own) == F(s, 100) == chi([pay, move("r", "b", "m", s, F(0)), move("r2", "m", "a", s, F(0))], st=own)   # kickback, direct or relayed
        k = R.randint(2, 8); st = st if R.random() < .5 else []                                  # CONSERVATION: over all claims of a pair, the charges add up to what can come home, whatever the stakes
        many = [move(f"p{q}", "a", "b", R.randint(1, 9), F(1), True, R.randint(0, 9)) for q in range(k)] + [move("r", "b", R.choice("ak"), R.randint(0, 40), fr(0, 20), day=9), move("s", "b", "a", R.randint(0, 20), F(0), day=4)]
        V = sum(t.amount for t in many if t.claim); net = network(many, max((t for t in many if t.claim), key=order), st, NOBODY, PLAIN); home = net[3](V, net[2](lambda t: F(1))[0])
        assert sum(chi(many, st=st, claim=f"p{q}") * many[q].amount for q in range(k)) == home
    print("circuits: bounds, two implementations with stakes and taper, min cut, transfers, lower z, rings, relays, any ownership, one charge per return ok on", N, "| later claims tried on", diluted, "positive cases, no effect | a new return moved part of the charge to an earlier claim", moved, "times, never the total")


def margin(N=2500):
    """Proposition 6: under its five premises the true value lies in [low, up]. Doubtful links may add claims to the
    pair, merge holders, or join a passive holder to somebody else. Bookings may be missing, too small or too large."""
    pol = Policy(); zero = more = left = 0; cross = F(0)
    for i in range(N):
        w = R.choice([F(0), fr(1, 6)]); ts = rnd_graph(width=w, far=30) + [move(f"e{k}", R.choice("aac"), R.choice("bbd"), R.randint(1, 9), fr(0, 20), True, R.randint(-30, 0), w) for k in range(R.choice((0, 0, 1, 3)))]
        ts = [t if t.day <= 30 else t._replace(day=30) for t in ts]
        links = [Link(max(u, v), min(u, v), R.choice(GRADES), A(("ledger", "link", "l"))) for u, v in (("c", "a"), ("d", "b"), ("c", "k"), ("k", "d")) if R.random() < .3]
        top = R.choice((2, 6)); st = [Stake(e, h, fr(0, top), A(("signed_registry", "stake", "s"))) for e, h in (("a", "k"), ("b", "k"), ("b", "c"), ("a", "b"), ("b", "a"), ("c", "k")) if R.random() < .4]
        if i % 5 == 0: links, st = [], [Stake("a", "b", fr(0, 20), ()), Stake("b", "a", fr(0, 20), ())]; cross = max(cross, st[0].share + st[1].share)          # each side owns part of the other: together this can pass 1
        rl = [Ruling("passive", "k", (), "measurement", True, ())] if {"a", "b"} & {s.entity for s in st if s.holder == "k"} and not any("k" in l[:2] and l.grade != "possible" for l in links) else []
        mine = [t for t in ts if t.claim and t.id != "t0"]; full = i % 2; lev = [Levy(t.id, F(10 ** 6) if full else F(R.randint(0, 9)), ()) for t in mine if full or R.random() < .6]
        c = chi_values(case(transfers=tuple(ts), links=links, stakes=st, rulings=rl, levies=lev), pol); assert 0 <= c["low"] <= c["point"] <= c["up"] <= 1
        same_a = {"a"} | {x for l in links if l.grade == "proven" for x in l[:2] if "a" in l[:2]}; held = sum((s.share for s in st if s.holder == "k" and s.entity in same_a), F(0))
        out = ("k",) if rl and held <= pol["passive_max"] and not any("k" in l[:2] for l in links) else (); left += bool(out)
        true = [t._replace(z=t.z_low + (t.z_high - t.z_low) * fr(0, 20)) for t in ts]; own = owners(case(links=[l for l in links if l.grade == "proven" or R.random() < .5]), GRADES)
        x = circularity(true, "t0", [tuple(q)[:3] for q in st], View(own, lambda t: t.z, out), PLAIN); assert c["low"] <= x <= c["up"], (c, x)
        more += any(order(t) < (0, "t0") for t in mine)
        if w == 0 and not links and full: assert c["low"] == c["point"] == c["up"] == x; zero += 1
    print("margin: truth inside [low, up] whenever the premises hold, with doubtful links, stakes (cross-holdings up to", f"{float(cross):.2f}),", more, "cases with earlier claims,", left, "with a passive holder left out; margin exactly 0 in", zero, "exact cases; ok on", N)


def bands():
    pol = Policy(); f = lambda t, k, v: Finding(t, k, v, F(0), v, A(("model", "amount", "r" + k)))
    g = lambda v, t="discretionary_funder": evaluate(case(findings=[f(t, "k", v)]), pol)["share"]; xs = [F(i, 1000) for i in range(1001)]
    ys = [g(x) for x in xs]; start, cut = pol["band_start"], pol["theta_fund"]
    assert all(0 <= a - b <= F(1, 1000) / (cut - start) for a, b in zip(ys, ys[1:])) and ys[0] == 1 and g(start) == 1 and g(cut) == 0
    assert all(g(x, "influence_both") == 1 - x for x in xs)                                     # g(x) = x, with no step anywhere
    for x in xs[::20]:                                                                          # the stake record already takes at least g through chi
        st = [Stake(e, "h", s, A(("signed_registry", "stake", "s"))) for e, s in (("a", x), ("b", min(F(1), x + fr(0, 20) * (1 - x))))]
        assert chi_values(case(stakes=st), pol)["up"] >= x
    tie = lambda n, grade: [Link(f"k{i}", "boss", grade, A(("ledger", "link", "l"))) for i in range(n)]
    for n in range(1, 11):                                                                      # one controller behind n linked names is one funder; n strangers are judged one by one
        E = [f("discretionary_funder", f"k{i}", F(24, 100) / n) for i in range(n)]; pay = lambda ls: evaluate(case(findings=E, links=ls), pol)["share"]
        assert pay(tie(n, "proven")) == pay(tie(n, "probable")) == pay(tie(n, "possible")) == g(F(24, 100)) and pay([]) == g(F(24, 100) / n)
    five = evaluate(case(findings=[f("discretionary_funder", f"k{i}", F(1, 20)) for i in range(5)]), pol); assert five["f"] == 0 and five["share"] == 1       # Grey, 2026-12-30
    print("bands: funding credit never jumps, 24% earns", float(g(F(24, 100))), "however many LINKED names it is split across; five strangers at 5% cost nothing; a stake of x earns exactly 1 - x; chi already covers g")


def cost(N=400):
    lags = list(range(0, 1081, 45)); none = 0; W = lambda l: taper(l, REG("taper_start"), REG("taper_end"))
    for _ in range(N):
        kw = dict(f=fr(0, 4), r=fr(0, 6), z=fr(0, 20), bond=fr(0, 40), carry_days=R.choice([0, 30, 365]), pi_struct=R.choice([F(0), fr(0, 19), F(1)]))
        base, cut = R.choice([fr(0, 20), F(1)]), R.choice([30, 90, 365]); tail = base * fr(0, 20); pr = lambda l: base if l <= cut else tail
        best = phi_M(lags, pr, W, **kw); ec = dict(gain=fr(0, 10), sigma=fr(0, 10), clawback=fr(0, 20))
        if kw["pi_struct"] == 1: assert best is None; none += 1
        top = max([profit(F(0), 0, pi_return=F(0), **ec, **kw)] + [profit(F(1), l, pi_return=pr(l), weight=W(l), **ec, **kw) for l in lags])
        for _ in range(10):
            x = fr(0, 20); ls = [R.choice(lags) for _ in range(R.randint(1, 4))]; raw = [R.randint(1, 9) for _ in ls]; w = [F(q, sum(raw)) for q in raw]; miss = F(1); ps = kw["pi_struct"]
            for l in ls: miss *= 1 - (pr(l) if x else 0)
            c = kw["f"] + (1 - x) * (1 - kw["z"]) + x * kw["r"] * sum(a * F(l, REG("year_days")) for a, l in zip(w, ls)) + kw["r"] * kw["bond"] * F(kw["carry_days"], REG("year_days")) + (1 - (1 - ps) * miss) * kw["bond"]
            keep = (1 - ps) * (1 - x * sum(a * pr(l) * W(l) for a, l in zip(w, ls)))
            if keep > 0: assert c >= best[0] * keep
            assert keep * (ec["gain"] + ec["sigma"]) + (1 - keep) * (1 - ec["clawback"]) * ec["sigma"] - c <= top    # partial clawback
    print("Proposition 4: ok on", N, "x 10 strategies, including certain tracing", none, "times and partial clawback")
    z = dict(f=F(0), z=F(0), bond=F(1, 10), carry_days=0, pi_struct=F(0))
    for r in (F(0), F(1, 10)):
        print(f"  illustration, net r={float(r):.0%}:", ", ".join(f"tracing to day {L} -> {float(phi_M(range(0, 1000), lambda l: F(9, 10) if l <= L else F(0), W, r=r, **z)[0]):.2%}" for L in (30, 365, 730)))
    print("  the same at r=10%, traced to day 730, if control is traced with chance", ", ".join(f"{float(p):.0%} -> {float(phi_M(range(0, 1000), lambda l: F(9, 10) if l <= 730 else F(0), W, r=F(1, 10), **{**z, 'pi_struct': p})[0]):.2%}" for p in REG("pi_struct")))


def calibration(reps=4000):
    spread = float(REG("toy_spread")); a = float(REG("alpha_component"))
    def fail(groups, per):
        bad = 0
        for _ in range(reps):
            xs = sorted(m + (1 - spread) * R.random() for m in [spread * R.random() for _ in range(groups)] for _ in range(per))
            bad += spread * R.random() + (1 - spread) * R.random() < xs[int(a * (len(xs) + 1)) - 1]
        return bad / reps
    print("calibration at 5%: 200 operators x 1 ->", round(fail(200, 1), 3), "| 10 operators x 20 ->", round(fail(10, 20), 3))


def touch():
    """Every part once, small and silent. Used by exercise.py."""
    with contextlib.redirect_stdout(io.StringIO()):
        for f, k in ((scoring, 60), (authority, 200), (circuits, 200), (margin, 200), (bands, None), (cost, 40), (calibration, 200)): f(*([] if k is None else [k]))


if __name__ == "__main__":
    todo = dict(scoring=scoring, authority=authority, circuits=circuits, margin=margin, bands=bands, cost=cost, calibration=calibration)
    for k in (sys.argv[1:] or todo): todo[k]()
