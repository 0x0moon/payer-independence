"""chi written a third time, from the text of section 2.4 alone, to test that the text is enough.

It shares no code with predicate.py or labels.py and uses another method: the
largest flow is found as the smallest cut, by trying every split of the owners.
It reads vectors-chi.json: small cases with exact answers. Seventeen are worked by
hand in Annex E of the formalisation; the rest are random. Anybody can check
their own implementation against the same file.
Run: python3 independent_chi.py            (check the file)
     python3 independent_chi.py --write    (rebuild the random part from predicate.py)"""
import itertools, json, os, sys
from fractions import Fraction as Q

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors-chi.json")


def rho(d):                                                   # step 3
    d = abs(d)
    if d <= 365: return Q(1)
    if d >= 730: return Q(0)
    u = Q(d - 365, 365); return 1 - 3 * u * u + 2 * u ** 3


def smallest_cut(V, a, b, arrows, eta, beta):
    """Steps 4 and 5. Every way of putting some owners on the source side; b costs V if left out."""
    others = sorted(({x for e in arrows for x in e} | set(eta) | set(beta) | {a}) - {b}); best = V          # V: b itself on the far side
    for keep in itertools.product((False, True), repeat=len(others)):
        near = {b} | {x for x, k in zip(others, keep) if k}
        cost = sum((c for (u, w), c in arrows.items() if u in near and w not in near), Q(0))
        cost += sum((s * V for k, s in eta.items() if k not in near), Q(0)) + sum((s * V for k, s in beta.items() if k in near), Q(0)) + (V if a in near else 0)
        best = min(best, cost)
    return best


def solve(case):
    own = case["owners"]; who = lambda w: own.get(w, w)
    ts = [dict(t, amount=Q(t["amount"]), z=Q(t["z"]), u=who(t["from"]), w=who(t["to"])) for t in case["transfers"]]
    T = next(t for t in ts if t["id"] == case["claim"]); a, b, v = T["u"], T["w"], T["amount"]
    if a == b: return dict(o=Q(1), charges={}, R=Q(1), B=Q(1), chi=Q(1))
    ts = [t for t in ts if abs(t["day"] - T["day"]) < 730]                                                     # step 1
    claims = sorted((t for t in ts if t["claim"] and (t["u"], t["w"]) == (a, b)), key=lambda t: (t["day"], t["id"])); line = claims[:claims.index(T) + 1]      # step 2
    rest = [t for t in ts if t not in claims and t["u"] != t["w"]]; eta, beta = {}, {}
    for x, k, s in case["stakes"]:
        for e, d in ((b, eta), (a, beta)):
            if who(x) == e and who(k) != e: d[who(k)] = d.get(who(k), Q(0)) + Q(s)
    def F(V, day, pair=None):
        arrows = {}
        for t in rest:
            e = t["u"], t["w"]; arrows[e] = arrows.get(e, Q(0)) + min(rho(t["day"] - T["day"]), rho(t["day"] - day)) * t["amount"] * (1 if e == pair else 1 - t["z"])
        return smallest_cut(V, a, b, arrows, eta, beta)
    o = F(Q(1), T["day"]) if not rest else smallest_cut(Q(1), a, b, {}, eta, beta)
    paid = borne = Q(0); charges = {}
    for t in line:                                                                                               # step 6
        x = t["amount"]; paid += x; c = min(x, max(o * x, F(paid, t["day"]) - borne)); charges[t["id"]] = c; borne += c
    R = charges[T["id"]] / v
    B = max(F(v, T["day"], p) for p in [None] + sorted({(t["u"], t["w"]) for t in rest})) / v                    # step 7
    return dict(o=o, charges=charges, R=R, B=B, chi=max(R, min(1 - T["z"] * (1 - o), B)))                        # step 8


def T_(i, day, u, w, amount, z, claim=False): return {"id": i, "day": day, "from": u, "to": w, "amount": str(amount), "z": str(z), "claim": claim}


def hand():
    """name, transfers, stakes, owners, and the answer worked out by hand: o, R, B, chi for claim t0"""
    P = T_("t0", 0, "a", "b", 100, 1, True); W = T_("t0", 0, "a", "b", 100, 0, True); H = T_("t0", 0, "a", "b", 100, "1/2", True); r = lambda amt, z=0, day=1, u="b", w="a", i="r": T_(i, day, u, w, amt, z)
    return [
        ("1 nothing comes back", [P], [], {}, "0 0 0 0"),
        ("2 40 comes back for nothing", [P, r(40)], [], {}, "0 2/5 2/5 2/5"),
        ("3 40 comes back through m", [P, r(40, 0, 1, "b", "m"), r(40, 0, 2, "m", "a", "s")], [], {}, "0 2/5 2/5 2/5"),
        ("4 a real purchase of 100 the other way; both real", [P, r(100, 1)], [], {}, "0 0 1 0"),
        ("5 the same, but T bought half its value", [H, r(100, 1)], [], {}, "0 0 1 1/2"),
        ("6 the same, but T bought nothing", [W, r(100, 1)], [], {}, "0 0 1 1"),
        ("7 the way home needs TWO full-value pairs", [W, r(100, 1, 1, "b", "m"), r(100, 1, 2, "m", "a", "s")], [], {}, "0 0 0 0"),
        ("8 one leg is a gift, the other full value", [W, r(100, 0, 1, "b", "m"), r(100, 1, 2, "m", "a", "s")], [], {}, "0 0 1 1"),
        ("9 one pair, three transfers of 30 at full value: the PAIR is raised, not one transfer", [W] + [r(30, 1, d, i=f"r{d}") for d in (1, 2, 3)], [], {}, "0 0 9/10 9/10"),
        ("10 the return is larger than the payment", [W, r(250)], [], {}, "0 1 1 1"),
        ("11 a return on day 548 (weight about one half)", [P, r(100, 0, 548)], [], {}, None),
        ("12 k owns all of a and 1/4 of b", [P], [["a", "k", "1"], ["b", "k", "1/4"]], {}, "1/4 1/4 1/4 1/4"),
        ("13 a owns 60% of b and b owns 60% of a", [P], [["b", "a", "3/5"], ["a", "b", "3/5"]], {}, "1 1 1 1"),
        ("14 clean payment first, then a wash whose money comes back", [T_("c0", -5, "a", "b", 100, 1, True), W, r(100)], [], {}, "0 0 1 1"),
        ("15 wash first; a clean payment after it changes nothing", [W, r(100), T_("t9", 5, "a", "b", 100, 1, True)], [], {}, "0 1 1 1"),
        ("16 an earlier payment of 60 bears 60 of a return of 100", [T_("c0", -5, "a", "b", 60, 1, True), P, r(100)], [], {}, "0 2/5 1 2/5"),
        ("17 one owner on both sides", [P], [], {"b": "a"}, "1 1 1 1")]


def write():
    sys.dont_write_bytecode = True
    from predicate import circularity, taper, View, Transfer, network, circuit, charges, chi_from
    import random; R = random.Random(20261231); out = [dict(name=n, claim="t0", transfers=t, stakes=s, owners=o, by_hand=x) for n, t, s, o, x in hand()]
    f = lambda lo, hi, d=20: Q(R.randint(lo, hi), d)
    for i in range(200):
        t = [T_("t0", 0, "a", "b", R.randint(1, 9), f(0, 20), True)]
        for k in range(R.randint(1, 6)): u, w = R.sample("abcd", 2); t.append(T_(f"x{k}", R.randint(-800, 800), u, w, R.randint(1, 9), R.choice([Q(0), Q(1), f(0, 20)]), R.random() < .4))
        for k in range(R.choice((0, 1, 2))): t.append(T_(f"e{k}", R.randint(-700, 0), "a", "b", R.randint(1, 9), f(0, 20), True))
        s = [[e, h, str(f(0, 6))] for e, h in (("a", "k"), ("b", "k"), ("a", "c"), ("b", "a"), ("a", "b")) if R.random() < .4]; own = {"d": "c"} if R.random() < .3 else {}
        out.append(dict(name=f"random {i}", claim="t0", transfers=t, stakes=s, owners=own, by_hand=None))
    for c in out:
        w = lambda d: taper(d, 365, 730); ts = [Transfer(t["id"], t["day"], t["from"], t["to"], Q(t["amount"]), Q(t["z"]), Q(t["z"]), Q(t["z"]), t["claim"], ()) for t in c["transfers"] if abs(t["day"]) < 730]
        T = next(t for t in ts if t.id == "t0"); net = network(ts, T, [(e, h, Q(s)) for e, h, s in c["stakes"]], View(c["owners"], lambda t: t.z, ()), w); gift, full = net[2](net[1])
        c["answer"] = dict(o=str(net[4]), earlier={k: str(x) for k, x in charges(net, T, w).items()}, chi=str(circularity(ts, "t0", [(e, h, Q(s)) for e, h, s in c["stakes"]], View(c["owners"], lambda t: t.z, ()), w)))
    with open(FILE, "w", encoding="utf8") as g: g.write("[\n" + ",\n".join(json.dumps(c) for c in out) + "\n]\n")


def check():
    cases = json.load(open(FILE, encoding="utf8")); byhand = later = tight = 0
    for c in cases:
        x, y = solve(c), c["answer"]; earlier = {k: str(v) for k, v in x["charges"].items() if k != c["claim"]}
        assert (str(x["o"]), str(x["chi"]), earlier) == (y["o"], y["chi"], y["earlier"]), (c["name"], x, y); later += bool(earlier); tight += x["chi"] > x["R"]
        if c["by_hand"]: assert tuple(map(Q, c["by_hand"].split())) == (x["o"], x["R"], x["B"], x["chi"]), (c["name"], x); byhand += 1
    return len(cases), byhand, later, tight


if __name__ == "__main__":
    if "--write" in sys.argv: write()
    n, h, later, tight = check(); print(f"independent chi: {n} cases agree exactly with predicate.py, {h} of them also with answers worked by hand; {later} have earlier claims, in {tight} the B term decides")
