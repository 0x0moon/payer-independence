"""Boundary, misuse and trust-boundary tests, including the probes in Muse's v0.4 audit.
The v0.5 audit has its own file, test_audit_v05.py.
Run: python3 test_boundaries.py"""
import ast, csv, os
from fractions import Fraction as F
import params
from params import P as REG, Register
from test_kit import *
from test_kit import _evaluate
import labels

n = 0


def fails(fn, *a, err=(ValueError, TypeError, KeyError, AttributeError), **k):
    global n
    try: fn(*a, **k)
    except err: n += 1; return
    raise AssertionError(f"accepted bad input: {getattr(fn, '__name__', fn)} {a} {k}")


def ok(x):
    global n
    assert x; n += 1


# ---- locked policy: scaled credit, no flat margin, no cliff ----
ok(go()["credit"] == 100 and go()["margin"] == 0)                                    # an honest pair with an exact zero earns all of it
ok([go(transfers=(PAY, tr("r", "b", "a", F(k, 10), 0)))["credit"] for k in (249, 250, 251, 1000)] == [F(751, 10), 75, F(749, 10), 0])
ok(go(transfers=(PAY, tr("r", "b", "a", 100, "4/5", width=F(1, 10))))["chi"] == (F(1, 10), F(1, 5), F(3, 10)))   # margin comes from the interval
d = go(transfers=(PAY, tr("r", "b", "a", 100))); ok(d["chi"] == (0, 0, 1) and d["credit"] == 0 and d["margin"] == 1 == d["recoverable"])      # unpriced: z anywhere in [0, 1], all of it margin, all recoverable
ok(go(transfers=(PAY, tr("r", "b", "a", 100)), asof=91)["recoverable"] == 0 and go(transfers=(PAY, tr("r", "b", "a", 100)), asof=90)["recoverable"] == 1)   # the pricing deadline
ok(go(transfers=(PAY, S(Transfer("r", 1, "b", "a", F(100), F(9, 10), F(1), F(1), False, ()), ("chain", "amount", "r"), ("pricer", "price", "p"))), asof=60)["credit"] == 90)   # priced in time: credit restored, less what the price leaves open
band24, band25 = (go(findings=[fnd("discretionary_funder", F(k, 100), 0)]) for k in (24, 25))
ok(band24["credit"] == 5 and band25["credit"] == 0 and band25["verdict"] == PRESUMED_DEPENDENT)
ok(go(findings=[fnd("discretionary_funder", F(1, 20))])["credit"] == 100 and go(findings=[fnd("discretionary_funder", F(3, 20))])["credit"] == 50)
ok(go(findings=[fnd("influence_both", F(1, 8))])["credit"] == F(175, 2))               # g(x) = x: 12.5% of both sides costs 12.5
ok(go(findings=[fnd("discretionary_funder", F(3, 20), 0, F(1, 5))])["credit"] == 25)   # the band uses the upper value
ok(go(transfers=(PAY, tr("r", "b", "a", 50, 0)), findings=[fnd("discretionary_funder", F(3, 20))])["credit"] == 50)  # max, not product

# ---- trust boundary ----
both = fnd("authorises_both"); ok(go(findings=[both], governance=PROOF_I)["verdict"] == REJECT)
for i in range(4): ok(go(findings=[both], governance=PROOF_I[:i] + PROOF_I[i + 1:])["verdict"] == PRESUMED_DEPENDENT)            # each of the four records is needed
forged = tuple(x._replace(atts=tuple(t._replace(tag="0" * 64) for t in x.atts)) for x in PROOF_I); d = go(findings=[both], governance=forged); ok(d["verdict"] == PRESUMED_DEPENDENT and d["dropped"] == ("Governance",) * 4)
for bad in (dict(by="tracer"), dict(ins=("charter", "keys")), dict(end=-1), dict(start=1), dict(k="j")): ok(go(findings=[both], governance=PROOF_I[:3] + (gov(**{"party": "b", "right": "no_veto", "by": "notary", **bad}),))["verdict"] == PRESUMED_DEPENDENT)
ok(go(findings=[fnd("discretionary_funder", F(1, 2), by=(("chain", "amount", "1"),))])["verdict"] == PRESUMED_DEPENDENT)  # amount without discretion
ok(go(findings=[fnd("discretionary_funder", F(1, 2), by=(("chain", "amount", "1"), ("register", "discretion", "2")))])["verdict"] == REJECT)
moved = S(both._replace(atts=()), ("tracer", "observed", "1"), ctx=("shop", "t9", "x", "y", 0)); ok(go(findings=[moved])["dropped"] == ("Finding",))   # signed for another pair
ok(go(findings=[fnd("matched_pattern")._replace(value=F(0), lower=F(0), upper=F(0))])["dropped"] == ("Finding",))         # edited after signing
ok(go(checks=[c._replace(atts=()) for c in FULL])["verdict"] == INSUFFICIENT)         # unsigned checks earn no coverage
ok(go(transfers=(PAY, tr("r", "b", "a", 100, 0)._replace(atts=())))["dropped"] == ("Transfer",))
ok(go(findings=[fnd("matched_pattern")], rulings=[rule("matched_pattern", ["r1"], who="tracer", link=None)])["verdict"] == PRESUMED_DEPENDENT)
for bad in (dict(tau=-1), dict(tau=.5), dict(slots=dict(primary=F(2))), dict(weights=dict(control=F(-1))), dict(q=dict(hard=2)), dict(extra=1), dict(weights=dict(luck=F(1))),
            dict(theta_fund=F(1, 20)), dict(core_rule="max"), dict(margin=1), dict(off=("luck",)), dict(off="control"), dict(window_fwd=-1), dict(taper_end=300), dict(taper_shape="steep")): fails(Policy, **bad)
for x in (("ledger", b"short", ("amount",)), ("oracle", b"x" * 32, ("amount",)), ("ledger", b"x" * 32, ()), ("model", b"x" * 32, ("no_veto",)), ("ledger", b"x" * 32, ("stake",))): fails(make, POL, {"x": x})
fails(setattr, POL, "digest", "x"); fails(lambda: POL["weights"].update(control=0)); fails(lambda: RULES.update(x=1)); fails(ENG.decide, {"a": 1}, "desk", "x", LAST, "x")

bad_news = case(findings=[fnd("matched_pattern")]); tag = seal(K["desk"], bad_news, "shop", "one", 40); at = lambda c, e=ENG, by="desk", x="one", until=40, t=tag: e.decide(c, by, x, until, t)
fails(at, bad_news._replace(findings=())); fails(at, bad_news._replace(asof=31))      # leaving out a finding, or moving the day, breaks the seal
fails(at, bad_news, by="nobody"); fails(at, bad_news, by="chain", t=seal(K["chain"], bad_news, "shop", "one", 40)); fails(at, bad_news, t=None); fails(at, bad_news, x="two"); fails(at, bad_news, until=99)
fails(at, bad_news, e=make(POL, venue="other")); ok(at(bad_news)["credit"] == 0); fails(at, bad_news)          # another venue, and a second use
old = case(asof=50); fails(at, old, t=seal(K["desk"], old, "shop", "one", 40))         # past its last day

# ---- identifiers and fact identity ----
for bad in ("K", " k", "k ", "", "k\n", "a|b", 7, None): fails(put, case(findings=[fnd("influence_both", F(1, 2), link=bad)]))
fails(go, findings=[S(Finding("matched_pattern", "k", F(1), F(1), F(1), ()), ("tracer", "observed", "r"))])     # a linking party where none belongs
two = [fnd("matched_pattern", by=(("tracer", "observed", r),)) for r in ("r1", "r2")]
ok(go(findings=two)["S"] == go(findings=two[:1])["S"])                                # same fact twice counts once
ok(go(findings=two, rulings=[rule("matched_pattern", ["r1"], link=None)])["verdict"] == PRESUMED_DEPENDENT)
ok(go(findings=two, rulings=[rule("matched_pattern", ["r1", "r2"], link=None)])["verdict"] == ADMIT)
fails(go, findings=two, rulings=[rule("matched_pattern", ["r1", "r2"], link=None, yes=1)])
for r in (dict(yes=False), dict(reason="because")): ok(go(findings=two, rulings=[rule("matched_pattern", ["r1", "r2"], link=None, **r)])["verdict"] == PRESUMED_DEPENDENT)
ok(go(findings=[both], governance=PROOF_I, rulings=[rule("authorises_both", ["r1"])])["verdict"] == REJECT)     # hard facts are corrected, not rebutted
cert = fnd("certificate_contradicted"); ok(go(findings=[cert])["verdict"] == PRESUMED_DEPENDENT)
ok(go(findings=[cert], rulings=[rule("certificate_contradicted", ["r1"], "clerical_error", link=None)])["verdict"] == ADMIT)
ok(go(findings=[fnd("certificate_contradicted", by=(("judge", "upheld", "r1"),))])["verdict"] == REJECT)
shared = [fnd(t, link=l, by=(("tracer", "observed", "one"),)) for t, l in (("shared_tooling", None), ("nondiscretionary_funder", "z"), ("nondiscretionary_funder", "y"))]
d = go(findings=shared); ok(d["S_merged"] > d["S"])                                   # correlated facts are reported both ways
ok(go(eng(tau=(d["S"] + d["S_merged"]) / 2), findings=shared)["lineage_loss"] == 1)
for t, (c, role, needs, _) in RULES.items():                                          # every fact type
    v = go(findings=[fnd(t)])["verdict"]; ok(v == (ADMIT if role in ("context", "graded") else PRESUMED_DEPENDENT))
    if not needs or t in ("discretionary_funder", "influence_both"): continue
    fails(go, findings=[fnd(t, F(1, 2))])                                             # yes-or-no facts take 0 or 1

# ---- time ----
ok([go(asof=x)["stage"] for x in (0, 29, 30, 31, 365)] == ["provisional"] * 2 + ["final"] + ["review"] * 2)
ok(go(asof=29)["credit"] == 0 and go(asof=30)["credit"] == 100); fails(go, asof=-1)
fails(go, transfers=(PAY, tr("r", "b", "a", 10, 0, day=31)))                          # evidence from the future
ok(go(transfers=(PAY, tr("r", "b", "a", 100, 0, day=30)))["credit"] == 0)             # day 30 is inside
late = (PAY, tr("r", "b", "a", 100, 0, day=200)); ok(go(transfers=late, asof=365)["credit"] == 0)
ok([go(transfers=(PAY, tr("r", "b", "a", 100, 0, day=-x)))["credit"] for x in (30, 31, 365)] == [0, 0, 0] and go(transfers=(PAY, tr("r", "b", "a", 100, 0, day=-730)))["credit"] == 100)
cr = [go(transfers=(PAY, tr("r", "b", "a", 100, 0, day=x)), asof=800)["credit"] for x in range(360, 736, 5)]; ok(cr[:2] == [0, 0] and cr[-2:] == [100, 100] and all(0 <= y - x < 3 for x, y in zip(cr, cr[1:])))     # no step anywhere on the way from 365 to 730
ok(go(transfers=(PAY, tr("r", "b", "a", 100, 0, day=548)), asof=800)["credit"] == 100 * (1 - taper(548, 365, 730)))

# ---- coverage, thresholds, newcomers ----
bare = [c for c in FULL if c.cls != "funding"]
ok(go(eng(tau=F(0)), checks=bare)["verdict"] == INSUFFICIENT and go(eng(tau=F(0)), checks=bare + [chk("funding", "primary", F(1, 1000))])["verdict"] == INSUFFICIENT)
ok(go(eng(tau=F(0)), checks=bare, findings=[both], governance=PROOF_I)["verdict"] == REJECT)
ok(go(transfers=None)["verdict"] == INSUFFICIENT and go(transfers=None)["credit"] == 0)
prof = lambda d_, p: S(Profile(d_, p, ()), ("chain", "history", "h")); weak = [chk(c, s, F(9, 10)) for c in CLASSES for s in SLOTS]; e = eng(tau=F(99, 100), tau_new=F(1, 10))
ok([go(e, checks=weak, profile=prof(*x))["verdict"] for x in ((29, 50), (30, 4), (30, 5))] == [ADMIT, ADMIT, INSUFFICIENT])

# ---- passive holders: the cap is now enforced ----
stk = lambda s: [S(Stake(x, "fund", F(s), ()), ("register", "stake", "s" + x)) for x in "ab"]; pas = rule("passive", ["sa", "sb"], "pooled_vehicle", link="fund")
ok(go(stakes=stk("1/10"))["credit"] == 90 and go(stakes=stk("1/10"), rulings=[pas])["credit"] == 100)
ok(go(stakes=stk("11/100"), rulings=[pas])["credit"] == 89)
ok(go(stakes=stk("1/10"), rulings=[rule("passive", [], "pooled_vehicle", link="fund", who="tracer")])["credit"] == 90)
fails(go, rulings=[rule("passive", [], "pooled_vehicle", link="nobody")])

# ---- links ----
lk = lambda w, o, g, by="tracer": S(Link(w, o, g, ()), (by, "link", "l1")); away = (PAY, tr("r", "b", "m", 100, 0))
ok([go(transfers=away, links=[lk("m", "a", g)])["chi"] for g in GRADES] == [(0, 0, 0), (0, 1, 1), (0, 0, 1)])   # a model source cannot prove a link
ok(go(transfers=away, links=[lk("m", "a", "proven", "chain")])["chi"] == (1, 1, 1))
ok(go(transfers=away, links=[lk("m", "x", "proven", "chain"), lk("x", "a", "proven", "chain"), lk("a", "m", "proven", "chain")])["credit"] == 0)   # chains and loops
dil = (PAY, tr("r", "b", "a", 100, 0), tr("c", "a", "rich", 900, 1, True)); ok(go(transfers=dil, links=[lk("rich", "b", "possible")])["credit"] == 0)   # a doubtful link cannot dilute
lev = lambda c, amt, by="desk": S(Levy(c, F(amt), ()), (by, "levy", "v"))
ten = tuple(tr(f"p{i}", "a", "b", 100, 1, True, day=-9 + i) for i in range(9)) + (PAY, tr("r", "b", "a", 100, 0))      # nine earlier payments, one return of 100
ok(go(transfers=ten)["credit"] == 0)                                                  # nothing booked against an earlier claim yet: the return is not lost, it falls here
ok(go(transfers=ten, levies=[lev("p0", 100)])["credit"] == 100 and go(transfers=ten, levies=[lev("p0", 60)])["credit"] == 60)      # booked against the first: borne once
ok(go(transfers=ten, levies=[lev("p1", 100)])["credit"] == 0)                         # p1 comes second, so by the rule it bears nothing, whatever was booked
ok(go(transfers=ten, levies=[lev("p0", 10 ** 6)])["credit"] == 100 and go(transfers=ten, levies=[lev("p0", 100, "tracer")])["credit"] == 0)       # only the venue's desk
after = (PAY, tr("p1", "a", "b", 100, 1, True, day=1), tr("r", "b", "a", 100, 0, day=2)); ok(go(transfers=after, levies=[lev("p1", 100)])["credit"] == 0)      # a LATER claim never relieves this one
fails(go, transfers=ten, levies=[lev("t0", 100)]); fails(go, transfers=ten, levies=[lev("nobody", 100)]); ok(go(transfers=ten + (tr("z", "c", "b", 100, 1, True, day=-20),), levies=[lev("z", 100)])["credit"] == 0)      # only this pair
ok(go(transfers=(PAY, tr("r", "b", "a", 100, 0), tr("o", "a", "b", 100, 1, True, day=-700)), levies=[lev("o", 100)])["credit"] == 100 * taper(701, 365, 730))          # an old claim bears only what its own window shows of the return

d = go(transfers=(PAY, tr("r", "b", "a", 40, 0)), findings=[fnd("discretionary_funder", F(3, 20))]); ok(d["book"] == 0 and d["credit"] == 50)       # f already took more than the return: nothing is withheld because of it, so nothing may be booked
ok(go(transfers=(PAY, tr("r", "b", "a", 40, 0)))["book"] == 40 and go(transfers=(PAY, tr("r", "b", "a", 40, 0)), checks=[])["book"] == 0)          # a claim with no credit to lose books nothing

# ---- events that undo others: each counts once ----
def ev(i, u, v, amt, event, ref, z=None, by="chain", day=2): t = tr(i, u, v, amt, z, day=day)._replace(event=event, ref=ref, atts=()); return S(t, ("chain", "amount", i), *([("tracer", "price", i)] if z is not None else []), *([(by, "settlement", i)] if by else []))
d = go(transfers=(PAY, ev("r", "b", "a", 40, "reversal", "t0"))); ok(d["value"] == d["credit"] == 60)       # a reversal lowers v and is not also a return
ok(go(transfers=(PAY, ev("r", "b", "a", 100, "reversal", "t0")))["credit"] == 0); fails(go, transfers=(PAY, ev("r", "b", "a", 101, "reversal", "t0")))
ok(go(transfers=(PAY, ev("r", "b", "a", 40, "reversal", "t0", by=None)))["credit"] == 60 and go(transfers=(PAY, ev("r", "b", "a", 40, "reversal", "t0", by=None)))["value"] == 100)    # unrecorded: an ordinary return
ok(go(transfers=(PAY, ev("r", "b", "a", 40, "deposit_return", "t0")))["credit"] == 100)
loan = tr("l", "b", "a", 50, "9/10", day=-3); ok(go(transfers=(PAY, loan))["credit"] == 95 and go(transfers=(PAY, loan, ev("w", "b", "a", 50, "forgiveness", "l")))["credit"] == 50 == go(transfers=(PAY, loan, ev("w", "b", "a", 50, "forgiveness", "l")))["credit"])   # forgiving 50 costs 50, not 55
ok(go(transfers=(PAY, tr("prem", "a", "b", 10, 1), tr("claim", "b", "a", 80, 1)))["credit"] == 100)     # insurance: the payout was bought by the premium, so its own z is 1
for bad in (ev("r", "a", "b", 5, "reversal", "t0"), ev("r", "b", "a", 5, "reversal", "nope"), ev("r", "b", "a", 5, "gift", "t0"), ev("r", "b", "a", 5, "reversal", None), ev("r", "b", "a", 5, "payment", "t0")): fails(go, transfers=(PAY, bad))

# ---- digest ----
base = go()["digest"]; ok(canon(F(1, 2)) != canon("1/2") and canon(1) != canon(True) != canon("True"))
ok(len({base, go(asof=31)["digest"], go(checks=FULL + (FULL[0],))["digest"], go(findings=[fnd("shared_tooling")])["digest"], go(transfers=(PAY, tr("r", "b", "a", 1, 1)))["digest"], go(eng(tau=F(1, 3)))["digest"]}) == 6)
ok(go(checks=FULL[::-1])["digest"] == base)
def leaves(d, path=()):
    for k, v in d.items(): yield from (leaves(v, path + (k,)) if isinstance(v, MappingProxyType) else [path + (k,)])
alt = dict(taper_shape="line", core_rule="min", credit_rule="cut", margin=False, bands=False, gate=False, merge_records=True, off=("price",), version="x")
seen, count = {POL.digest}, 0
for p in leaves(POL._d):
    if p[0] == "slots": continue
    v = POL._d[p[0]]
    if len(p) == 2: over = {p[0]: {p[1]: F(1, 7)}}
    else: over = {p[0]: alt[p[0]] if p[0] in alt else v + 1 if type(v) is int else v + F(1, 100)}
    x = Policy(**over).digest; assert x not in seen; seen.add(x); count += 1

# ---- domains ----
for a in ((-1, 2), (1, 0), (F(1, 2), 2), (True, 2)): fails(multisig_share, *a)
fails(funded_share, 0, [], "k"); fails(funded_share, 1, [("k", -1, True, True)], "k"); fails(control_shares, {"X": {"k": F(2, 3), "j": F(2, 3)}}, "k")
fails(go, transfers=(PAY, PAY)); fails(go, transfers=(tr("t1", "a", "b", 100, 1, True, 0),)); fails(go, checks=[chk("control", "primary", F(2))]); fails(go, checks=[chk("control", "main")])
fails(go, stakes=stk("2/3") + [S(Stake("a", "other", F(2, 3), ()), ("register", "stake", "z"))]); fails(sign, K["chain"], CTX, Check("control", "primary", .5, ()), "chain", "look", "y")
kw = dict(f=F(0), r=F(1, 10), z=F(1), bond=F(0), carry_days=0)
fails(strategy_cost, F(1), -5, pi_struct=F(0), pi_return=F(0), **kw); fails(strategy_cost, F(3, 2), 5, pi_struct=F(0), pi_return=F(0), **kw); fails(strategy_cost, F(1), 5, pi_struct=F(2), pi_return=F(0), **kw)
ok(phi_M([5], lambda l: F(0), pi_struct=F(1), **kw) is None and phi_M([], lambda l: F(0), pi_struct=F(0), **kw)[0] == 0)   # certain tracing; no lags

# ---- labels ----
def H(auth=("p", "q"), veto=(), moves=(), owner={}, funding=None, live=True, scope="pair", stakes=()):
    return Hidden("p", "q", 0, [("t0", 0, "p", "q", F(10), F(1), True), *moves], dict(owner), list(stakes), {"a": {auth[0]}, "b": {auth[1]}}, {"a": set(), "b": set(veto)}, funding or {"a": [("p", 1, True, True)], "b": [("q", 1, True, True)]}, live, scope)
ok(label(H(("m", "m")), 30)["iota"] == 0 and label(H(("m", "m"), veto=("v",)), 30)["iota"] == 1)
ok(label(H(owner={"q": "x", "x": "y", "p": "y"}), 30)["iota"] == 0 and label(H(owner={"q": "x", "x": "q", "p": "x"}), 30)["iota"] == 0)     # owner chains and loops
ok(label(H(("m", "n"), owner={"m": "z", "n": "w", "w": "z"}), 30)["limb_i"])
slow = H(moves=[("r", 120, "q", "p", F(10), F(0), False)]); ok(label(slow, 30)["iota"] == 1 and label(slow, 365)["iota"] == 0)
fund = lambda s: {x: [("k", s, True, True), (x + "own", 100 - s, True, True)] for x in "ab"}
ok([label(H(funding=fund(s)), 30)["iota"] for s in (5, 15, 24, 25)] == [1, F(1, 2), F(1, 20), 0])
ok(0 < label(H(moves=[("r", 366, "q", "p", F(10), F(0), False)]), 800)["iota"] < F(1, 1000)); ok(label(H(moves=[("r", -31, "q", "p", F(10), F(0), False)]), 30)["iota"] == 0)
fails(label, H(stakes=(("q", "x", F(3, 4)), ("q", "y", F(3, 4)))), 30)
fails(label, H(), -1); fails(label, H(), F(30)); fails(label, H(live="yes"), 30); fails(label, H(scope="other"), 30)

# ---- conformance cases 10, 11 and 13: not scored, must behave exactly like this ----
fails(go, findings=[S(Finding("good_reviews", None, F(1), F(1), F(1), ()), ("tracer", "observed", "r"))])      # 10: reviews are not a kind of evidence
venue = Case("t1", "b", "venue", 0, 30, FULL, (), None, (), (), None, ()); ok(put(venue)["verdict"] == INSUFFICIENT)   # 11: a separate question about another pair
ghost = label(H(live=False), 365); ok(ghost["live"] is False and ghost["iota"] == 1)     # 13: reported as non-performance, never as dependence

# ---- the register is enforced ----
fails(REG, "no_such_number"); names = set(REG.rows)
src = {f: open(os.path.join(HERE, f), encoding="utf8").read() for f in os.listdir(HERE) if f.endswith(".py")}
ok("labels" not in {x.name for t in ast.walk(ast.parse(src["predicate.py"])) if isinstance(t, ast.Import) for x in t.names} and "labels" not in src["params.py"])
# ---- falsifier decisions ----
import falsifiers as FX, random as _r
_R = _r.Random(3); ser = lambda m, s=.02, n=100: [_R.gauss(m, s) for _ in range(n)]
ok(abs(FX.t_tail(1.984, 99) - .025) < 1e-4 and abs(FX.t_tail(2.353, 3) - .05) < 1e-4 and FX.t_tail(0, 5) == .5 or abs(FX.t_tail(0, 5) - .5) < 1e-9)
good = {k: [ser(FX.bar(k) + .05) for _ in v.versus] for k, v in FX.RULES.items()}
ok(set(FX.decide(good).values()) == {"holds"}); ok("F4" in FX.decide(good, False)["F1"])
ok(FX.decide({**good, "F1": [ser(.10), ser(0.)]})["F1"] == "fails" and FX.decide({**good, "F1": [ser(.10), ser(.0)]})["F3"].startswith("not tested"))   # both arms must pass
ok(FX.decide({**good, "F3": [ser(0.)]})["F3"] == "fails" and FX.decide({**good, "F3": [ser(FX.bar("F3"))]})["F3"] == "unresolved")
ok(FX.decide({**good, "F7 scaling": [ser(-.12)]})["F7 scaling"] == "fails" and FX.decide({**good, "F7 scaling": [ser(0.)]})["F7 scaling"] == "holds")
ok(FX.f4([ser(.1), ser(.2)], [.1, .1]) and not FX.f4([ser(.05), ser(.2)], [.1, .1]) and FX.f4([ser(.09, .01)], [None]))
ok(FX.f5(ser(.1)) == "holds" and FX.f5(ser(.4)) == "fails" and FX.f8(ser(.0, .001)) == "keep the default")
ok("not testable" in FX.decide({**good, "F6": [[0.] * 100]})["F6"] and "not testable" in FX.f8([0.] * 100))
import sim as SM; _u = SM.planted("gate", 0, ("established", "regular bot"), 12, 0); _t = _u.trace(); _e = [SM.observe(_u, _t, c, "gate", (30,)).evidence[30] for c in _u.components]
ok(len({SM.Scored("tiers only").raw(e).S for e in _e}) == 1 < len({SM.Scored("full test").raw(e).S for e in _e}))          # a design without the score cannot use it through its threshold
wrong = sum(FX.decide({**good, "F3": [ser(FX.bar("F3"))]})["F3"] != "unresolved" for _ in range(200)); ok(wrong <= 12)     # at the bar, wrong calls stay near the nominal rate

# ---- the register is enforced ----
# (a) no file of the release holds a number that is not registered, apart from 0, 1, 2 and positions in a list
def loose(tree):
    skip = {id(c) for t in ast.walk(tree) if isinstance(t, ast.Subscript) for c in ast.walk(t.slice)}                     # positions in a list
    skip |= {id(c) for t in ast.walk(tree) if isinstance(t, ast.JoinedStr) for c in ast.walk(t)}                          # widths in printed text
    return sorted({t.value for t in ast.walk(tree) if isinstance(t, ast.Constant) and type(t.value) in (int, float) and t.value not in (0, 1, 2) and id(t) not in skip})
METHOD = {"predicate.py": {3, 4}, "labels.py": {3, 4}, "falsifiers.py": {3, 4, 60, 1000, 2000}, "seeds.py": {7, 256}, "beacon.py": {64, 3}}      # the taper polynomial 3u^2 - 2u^3 and tuple sizes; Simpson's rule and a bisection; bytes of a hash. None is a choice about the test
RELEASE = ("predicate.py", "labels.py", "world.py", "collectors.py", "sim.py", "attacker.py", "falsifiers.py", "seeds.py", "params.py", "beacon.py", "collectors_old.py")
found = {f: x for f in RELEASE for x in [loose(ast.parse(src[f]))] if x}; ok(not {k: v for k, v in found.items() if set(v) - METHOD.get(k, set())} or print("unregistered", found))
# (b) every entry that names a file is really read by that file while it runs, not just mentioned in it
import exercise; exercise.run(); read = REG.used
missing = sorted(k for k, r in REG.rows.items() if r["enforced_in"].endswith(".py") and (k, r["enforced_in"]) not in read); ok(not missing or print("registered but never read", missing))
print("no unregistered number in", ", ".join(RELEASE)); spec = [k for k, r in REG.rows.items() if r["enforced_in"] == "specification"]
print(f"{n} boundary tests pass; {count} policy fields each change the digest; {len(names)} parameters, {len(names) - len(spec)} read by the file they name, {len(spec)} used by the specification only")
