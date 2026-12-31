"""Leakage, blindness and collector tests of section 8.4. Run: python3 test_leakage.py"""
import ast, inspect, random
from sim import *
import collectors, seeds, sim, world
from collectors import collect, adjudicate, STANDARD, powers
from predicate import _evaluate, sign, seal, KINDS, ABOUT, Engine, release, sign_release, context
from seeds import rng, hit, unit

R = random.Random(11); ALL = HONEST + ATTACKS + STRESS; PER = 6
W = planted("leak", 0, ALL, PER); T = W.trace(); claims = list(W.components); done = []
def passes(name): done.append(name)

# 1. a collector's code cannot name anything hidden, and does not import it
tree = ast.parse(inspect.getsource(collectors)); used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
imported = {x.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for x in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
assert not (used | imported) & {"labels", "label", "Hidden", "hidden", "World", "Component", "components", "stratum", "drawer", "spec", "planted", "iota", "HONEST", "ATTACKS"}; passes("collectors cannot name hidden state")
# 2. face value: the trace holds no owner, no case name, no paper and no role in an address
def words(x):
    if isinstance(x, dict): return set().union(*(words(k) | words(v) for k, v in x.items())) if x else set()
    if isinstance(x, (tuple, list, frozenset, set)): return set().union(*map(words, x)) if x else set()
    return {x} if isinstance(x, str) else set()
seen = words(T); roles = {"p", "q", "k", "m", "v", "i", "d", "u"} | {f"{y}{j}" for y in "kof" for j in range(20)}
assert not seen & (roles | set(ALL)) and not any("-" in x for x in seen) and not {"papers", "drawer", "label", "owner"} & set(T._fields); passes("trace is face value only")
# 3. powers depend on history and age alone, and a stated power is the chance of finding what is there
big = World("power", 0); n = 3000; flows = [big.add("x", dict(BASE, ret=F(1), z=F(0), regular=True, days=60), ("ret", i), F(100)) for i in range(n)]; t = big.trace(); pw = powers(60, FIRST); got = [collect(t, c, FIRST, "k") for c in flows]
def near(name, count, p): sd = (float(p) * (1 - float(p)) * n) ** .5; assert abs(count - n * float(p)) < 4 * sd + 1, (name, count / n, float(p))
near("return", sum(len(e.transfers) > 1 for e in got), pw["recapture", "primary"]); near("pattern", sum(any(f.ftype == "matched_pattern" for f in e.findings) for e in got), pw["behavioural", "primary"])
b2 = World("power2", 0); fl = [b2.add("x", dict(BASE, funder=(F(1), False), z=F(1)), ("f", i), F(100)) for i in range(n)]; t2 = b2.trace(); e2 = [collect(t2, c, FIRST, "k") for c in fl]
near("funder", sum(any(f.ftype in ("nondiscretionary_funder", "discretionary_funder") for f in e.findings) for e in e2), pw["funding", "primary"] ** 2)       # both sides must be traced
assert all(e.checks == got[0].checks for e in got); passes("stated powers are the real detection rates")
# 4. one component's evidence does not move with another's: draws are separate
half = [any(f.ftype == "matched_pattern" for f in e.findings) for e in got]; assert abs(sum(half[::2]) - sum(half[1::2])) < 4 * (n * .25) ** .5
two = World("leak", None); [two.add(s, spec(s, rng("leak|0", s, "alone")), (s, "alone")) for s in ALL]; three = World("leak", None); [three.add(s, spec(s, rng("leak|0", s, "alone")), (s, "alone")) for s in ALL]; [three.add("extra", dict(BASE), ("e", i)) for i in range(5)]
assert [collect(two.trace(), c, FIRST, "k") for c in two.components] == [collect(three.trace(), c, FIRST, "k") for c in list(three.components)[:len(ALL)]]; passes("components are independent")
# 5. the future cannot reach the present, and evidence only grows
base = {(c, d): collect(T, c, d, "k") for c in claims for d in DAYS}
for d in DAYS[:-1]:
    past = W.rows[:]; W.rows = [r for r in past if r.day <= d] + [r._replace(id=f"z{i}", day=d + 1 + i % 9, src=R.choice(past).src, dst=R.choice(past).dst, claim=False, ref=None, event="payment") for i, r in enumerate(R.sample(past, 400))]; F_ = W.trace(); W.rows = past
    for c in claims: assert collect(F_, c, d, "k") == base[c, d]
for c in claims:
    for d, e in zip(DAYS, DAYS[1:]): a, b = base[c, d], base[c, e]; assert {x.id for x in a.transfers} <= {x.id for x in b.transfers} and {(f.ftype, f.link) for f in a.findings} <= {(f.ftype, f.link) for f in b.findings}
passes("no future, and evidence only grows")
# 6. order and names
def rename(case, to):
    r = lambda x: to.get(x, x)
    return case._replace(payer=r(case.payer), payee=r(case.payee), transfers=tuple(x._replace(src=r(x.src), dst=r(x.dst)) for x in case.transfers), links=tuple(x._replace(wallet=r(x.wallet), owner=r(x.owner)) for x in case.links),
                         stakes=tuple(x._replace(entity=r(x.entity), holder=r(x.holder)) for x in case.stakes), findings=tuple(x._replace(link=r(x.link) if x.link else None) for x in case.findings), governance=tuple(g._replace(principal=r(g.principal), party=r(g.party)) for g in case.governance))
for c in claims:
    e = base[c, FIRST]; m = e._replace(**{k: tuple(R.sample(getattr(e, k), len(getattr(e, k)))) for k in ("checks", "findings", "transfers", "links", "stakes", "governance")}); assert _evaluate(e, STANDARD) == _evaluate(m, STANDARD)
    a, b = _evaluate(e, STANDARD), _evaluate(rename(e, {e.payer: "zeta", e.payee: "beta"}), STANDARD); assert all(a[k] == b[k] for k in ("verdict", "share", "S", "chi", "f", "g", "margin"))
passes("order and names change nothing")
# 7. the adjudicator sees the fact type and a paper's quality, nothing about the pair
assert list(inspect.signature(adjudicate).parameters) == ["case", "ask", "key"]; asked = []
for c in claims: adjudicate(base[c, FIRST], lambda *a: asked.append(a) or 1., "k")
assert asked and all(len(a) == 1 and a[0] in M.RULES for a in asked)
for c in claims: assert adjudicate(base[c, FIRST], lambda ty: .5, "k") == adjudicate(base[c, FIRST], lambda ty: .5, "k")
good = {s: [c for c in W.components.values() if c.stratum == s] for s in ALL}; assert any(c.drawer["matched_pattern"] == 1 for c in good["regular bot"]) and any(c.drawer["matched_pattern"] == 1 for c in good["4 related party"] + good["15 vendor loop"])   # an innocent fact has a genuine paper, whoever the pair is
passes("the adjudicator is blind")
# 8. labels are made after the evidence and never enter it: change every label, nothing moves
keep = dict(W.components)
for c in claims: W.components[c] = keep[c]._replace(hidden=None, stratum="?")
assert all(collect(W.trace(), c, FIRST, "k") == base[c, FIRST] for c in claims); W.components.update(keep); passes("labels cannot reach a verdict")
# 9. streams
keys = [(s, w, c, i, l) for s in ("tuning", "calibration", "test") for w in range(3) for c in ALL[:4] for i in range(3) for l in ("hidden", "trace")]; assert len({rng(*k).random() for k in keys}) == len(keys); passes("no two purposes share a stream")
# 10. signed evidence through the venue's engine gives exactly the credit the simulator uses
ring = {k: (k, k.encode().ljust(REG("min_key_bytes"), b"."), ABOUT[k]) for k in KINDS}; pub = b"publisher".ljust(REG("min_key_bytes"), b"."); rel = release(STANDARD); eng = Engine(ring, "shop", STANDARD, rel, sign_release(pub, rel), pub)
def signed(case):
    ctx = context(case, "shop"); s = lambda x: x._replace(atts=tuple(sign(ring[a.source][1], ctx, x, a.source, a.about, a.record.split("/", 1)[1]) for a in x.atts))
    return case._replace(profile=s(case.profile), **{k: tuple(map(s, getattr(case, k))) for k in ("checks", "findings", "transfers", "links", "stakes", "rulings", "governance")})
for i, c in enumerate(claims):
    e = adjudicate(base[c, FIRST], lambda ty: W.components[c].drawer.get(ty, 0.), "k"); f = signed(e); y = eng.decide(f, "assembler", f"n{i}", FIRST, seal(ring["assembler"][1], f, "shop", f"n{i}", FIRST)); x = _evaluate(e, STANDARD)
    assert not y["dropped"] and all(x[k] == y[k] for k in ("verdict", "share", "S", "chi", "f", "g", "margin")) and y["credit"] == y["value"] * x["share"]
passes("signed evidence gives the simulator's credit")
# 11. freeze: any change to code, register, plan or a strategy moves the seed, and the round must be named
a = seeds.freeze({"x": 1}, [("s", 1)]); assert len({a, seeds.freeze({"x": 2}, [("s", 1)]), seeds.freeze({"x": 1}, [("s", 2)])}) == 3 and seeds.seed_from(a, "r", "1") != seeds.seed_from(a, "r", "2")
try: seeds.seed_from(a, "", "1"); raise SystemExit("an unnamed round was accepted")
except ValueError: passes("freeze then seed")
print(f"{len(done)} tests pass on {len(claims)} components from {len(ALL)} strata:"); [print("  ", x) for x in done]
