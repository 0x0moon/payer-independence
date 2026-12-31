"""Ground truth for the simulation, computed from the hidden state only.
Written separately from predicate.py: a different flow algorithm, its own
funding rule, no shared functions. The detector must never import it."""
from collections import namedtuple
from fractions import Fraction as F
from params import P as REG

# moves: (id, day, src, dst, amount, true z, claim) including off-ledger ones. They are economic
# events: a reversed amount and a returned deposit are already out, and a forgiven loan is a gift
# owner: wallet -> owner; chains are followed, and a closed loop counts as one controller
# authorise/veto: {"a": {principals}, "b": {...}}
# funding: {"a": [(source, amount, solicited, discretionary, days from the payment)], "b": ...}. The last field may be left out and is then 0
Hidden = namedtuple("Hidden", "payer payee day moves owner stakes authorise veto funding live scope")


def check(h):
    if type(h.live) is not bool or h.scope not in ("pair", "outside"): raise ValueError("live must be a bool and scope pair or outside")
    if not any(m[6] and m[2] == h.payer and m[3] == h.payee and m[1] == h.day for m in h.moves): raise ValueError("no claimed payment")
    for m in h.moves:
        if m[4] < 0 or not 0 <= m[5] <= 1: raise ValueError("bad move")
    held = {}
    for e, k, s in h.stakes:
        if not 0 <= s <= 1: raise ValueError("a stake lies between 0 and 1")
        held[e] = held.get(e, F(0)) + F(s) * (e != k)                # per company: two companies of one owner may each be wholly owned
    if any(x > 1 for x in held.values()): raise ValueError("stakes in one entity exceed the whole")
    if any(not 0 <= row[1] for x in "ab" for row in h.funding[x]): raise ValueError("funding cannot be negative")


def root(h, x):
    path = []
    while x in h.owner:
        if x in path: return min(path[path.index(x):])            # a loop of owners is one controller
        path.append(x); x = h.owner[x]
    return x


def determines_both(h):
    own = lambda s: {root(h, p) for p in s}
    return any(own(h.veto[x]) <= {k} and own(h.veto["b" if x == "a" else "a"]) <= {k} and k in own(h.authorise["a"]) & own(h.authorise["b"])
               for x in "a" for k in own(h.authorise["a"]))


def funding_share(h):
    v = sum(F(m[4]) for m in h.moves if m[6] and m[2] == h.payer and m[3] == h.payee and m[1] == h.day)
    def phi(side, k):
        left, got = v, F(0)
        for asked in (True, False):
            rows = [r for r in h.funding[side] if r[2] is asked]; tot = sum(F(r[1]) for r in rows)
            if tot: got += min(left, tot) * sum(F(r[1]) * weight(r[4] if len(r) > 4 else 0) for r in rows if r[3] and root(h, r[0]) == k) / tot
            left -= min(left, tot)
        return got / v
    shares = [min(phi("a", k), phi("b", k)) for k in sorted({root(h, r[0]) for s in "ab" for r in h.funding[s]})]
    return max(shares, default=F(0))                               # the largest single controller. Unrelated funders are never added


def weight(gap):
    """How much a flow counts, by its distance in days from the payment."""
    full, none = REG("taper_start"), REG("taper_end"); x = F(min(max(abs(gap), full), none) - full, none - full)
    return {"smooth": 1 - 3 * x ** 2 + 2 * x ** 3, "line": 1 - x, "cliff": F(int(x == 0))}[REG("taper_shape")]


def _flow(cap):
    """Depth-first augmenting paths with rational capacities."""
    cap = {k: F(c) for k, c in cap.items() if c > 0}; out = {}
    for u, v in list(cap): cap.setdefault((v, u), F(0)); out.setdefault(u, []).append(v); out.setdefault(v, []).append(u)
    total = F(0)
    def push(u, limit, seen):
        if u == "T": return limit
        seen.add(u)
        for v in out.get(u, ()):
            if v not in seen and cap[u, v] > 0:
                got = push(v, min(limit, cap[u, v]), seen)
                if got: cap[u, v] -= got; cap[v, u] += got; return got
        return F(0)
    while True:
        got = push("S", sum(cap.values(), F(1)), set())
        if not got: return total
        total += got


def true_chi(h, w):
    """For the claimed payment h.payer -> h.payee on h.day. Returns are charged to the pair's claims in
    ledger order (day, then id), so nothing here depends on when, or whether, a claim was judged."""
    R = lambda x: root(h, x); a, b = R(h.payer), R(h.payee)
    if a == b: return F(1)
    ms = [m for m in h.moves if abs(m[1] - h.day) < REG("taper_end") and m[1] <= h.day + w]
    T = next(m for m in ms if m[6] and m[1] == h.day and m[2] == h.payer and m[3] == h.payee); v = F(T[4])
    if v == 0: return F(0)
    pair = [m for m in ms if m[6] and R(m[2]) == a and R(m[3]) == b]; others = [m for m in ms if m not in pair and R(m[2]) != R(m[3])]
    line = sorted((m for m in pair if (m[1], m[0]) < (T[1], T[0]) and weight(m[1] - h.day) > 0), key=lambda m: (m[1], m[0])) + [T]
    def split(e):
        out = {}
        for ent, hold, s in h.stakes:
            if R(ent) == e and R(hold) != e: out[R(hold)] = out.get(R(hold), F(0)) + F(s)
        return out
    gain, bear = split(b), split(a)
    def home(V, day, whole=None):
        """Dollars out of V, received by b, that reach a or its owners, as the claim of `day` and T both see them. Every move is its own node."""
        cap = {}
        def add(u, v, c): cap[u, v] = cap.get((u, v), F(0)) + c
        add("S", ("w", b), V); add(("w", a), "T", V)
        for k, s in gain.items(): add(("w", b), ("w", k), s * V)
        for k, s in bear.items(): add(("w", k), "T", s * V)
        for n, m in enumerate(others):
            u, x = R(m[2]), R(m[3]); c = F(m[4]) * min(weight(m[1] - h.day), weight(m[1] - day)) * (1 if (u, x) == whole else 1 - F(m[5]))
            add(("w", u), ("m", n), c); add(("m", n), ("w", x), c)
        return _flow(cap)
    both = min(F(1), bear.get(b, F(0)) + gain.get(a, F(0)) + sum((min(s, bear.get(k, F(0))) for k, s in gain.items() if k != a), F(0)))      # held in common, before any transfer
    paid = gone = F(0)                                                # dollars paid so far, dollars charged so far
    for m in line:
        x = F(m[4]); paid += x; charge = min(x, max(both * x, home(paid, m[1]) - gone)); gone += charge
    spare = (1 - F(T[5])) * (1 - both); legs = [min(spare, home(v, h.day, p) / v - both) for p in [None] + sorted({(R(o[2]), R(o[3])) for o in others})] if spare else [F(0)]
    return max(charge / v, both + max(legs))


def label(h, w):
    """iota: the share of v that deserves credit, counting returns up to day w."""
    if type(w) is not int or w < 0: raise ValueError("w must be a non-negative int")
    check(h)
    if h.scope != "pair": return dict(scope=h.scope, live=h.live, structural=None, chi=None, penalty=None, iota=None)
    d1, phi, chi = determines_both(h), funding_share(h), true_chi(h, w)
    lo, cut = REG("band_start"), REG("theta_fund"); pen = min(F(1), max(F(0), (phi - lo) / (cut - lo)))
    out = F(0) if d1 or phi >= cut else 1 - max(chi, pen); assert 0 <= out <= 1 and 0 <= chi <= 1
    return dict(scope="pair", live=h.live, limb_i=d1, limb_ii=phi >= cut, structural=d1 or phi >= cut, phi=phi, penalty=pen, chi=chi, iota=out)
