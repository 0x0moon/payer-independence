"""Reference implementation of the independence predicate, v0.7.

The output is a CREDIT amount (reputation, rewards, counted volume). Nothing
here permits, blocks or delays a payment.

    credit = v * (1 - max(chi_up, f, g))   if ADMIT           [locked by Grey, 2026-12-30]

chi_up: upper end of the share of the payment that came back
f:      graduated penalty for the largest single common discretionary funder
g:      the smaller of one holder's two stakes, as it is

Who is trusted. The VENUE builds and runs the Engine and is trusted. The parties
and anyone who submits a file are not. The Engine refuses to start unless the
code, the register and the locked rules match a signed release. Comparison
designs exist only in _evaluate, which the simulator calls and which marks its
output as unauthenticated. Tags are HMACs so the file needs only the standard
library; a real deployment needs public-key signatures.

Exact rationals only. Every number comes from parameters.csv.
"""
from collections import namedtuple
from fractions import Fraction as F
from types import MappingProxyType
import hashlib, hmac, json, math, os, re, sys
from params import P as REG

CORE = ("control", "funding", "recapture")
AUX = ("behavioural", "price", "solvency")
CLASSES = CORE + AUX
SLOTS = ("primary", "secondary", "attested")
NAMES = ("REJECT", "PRESUMED_DEPENDENT", "INSUFFICIENT", "ADMIT")
REJECT, PRESUMED_DEPENDENT, INSUFFICIENT, ADMIT = range(len(NAMES))
KINDS = ("ledger", "signed_registry", "model", "pricer", "adjudicator", "assembler")
PROOF = ("ledger", "signed_registry")
GRADES = ("proven", "probable", "possible")

# fact type -> (home class, role, needs a linking party, what proof-grade evidence must cover)
RULES = MappingProxyType(dict(
    authorises_both=("control", "limb", True, ("governance",)),
    discretionary_funder=("funding", "limb", True, ("amount", "discretion")),
    certificate_contradicted=("control", "integrity", False, ()),
    influence_both=("control", "graded", True, ()),
    coordinator_suspected=("control", "proxy", True, ()),
    shared_decision_policy=("control", "proxy", True, ()),
    matched_pattern=("behavioural", "proxy", False, ()),
    closed_cluster=("behavioural", "proxy", False, ()),
    shared_tooling=("control", "context", False, ()),
    nondiscretionary_funder=("funding", "context", True, ()),
    price_deviation=("price", "context", False, ()),
    thin_capital=("solvency", "context", False, ()),
))
# what each kind of source may attest. A venue may narrow this for one source, never widen it
ABOUT = MappingProxyType(dict(
    ledger=("amount", "history", "link", "discretion", "authorise", "no_veto", "settlement"),
    signed_registry=("authorise", "no_veto", "discretion", "stake", "link", "amount", "terms", "settlement"),
    model=("look", "observed", "price", "link", "authorise", "discretion", "amount", "terms", "stake", "history"),
    pricer=("price", "terms"), adjudicator=("ruling", "upheld"), assembler=("levy",)))
INSTRUMENTS = ("charter", "agreements", "keys")              # a no-veto record must have searched all three
EVENTS = ("payment", "reversal", "deposit_return", "forgiveness")
REASONS = MappingProxyType(dict(limb=("measurement",), graded=("measurement",), integrity=("clerical_error",),
                                proxy=("measurement", "alternative_explanation"), context=()))
RANK = {t: i for i, t in enumerate((None, "flag", "presumptive", "hard"))}

# atts: signatures by sources. `about` says what the record shows.
Att = namedtuple("Att", "source about record tag")
Check = namedtuple("Check", "cls slot power atts")
Finding = namedtuple("Finding", "ftype link value lower upper atts")
# z: fair value given for it, as a share of the amount. event/ref: what the transfer undoes, if anything
Transfer = namedtuple("Transfer", "id day src dst amount z_low z z_high claim atts event ref", defaults=("payment", None))
# one principal's right in one party's affairs. right: "authorise" or "no_veto"; valid on days start..end
Governance = namedtuple("Governance", "principal party right instruments start end atts")
Link = namedtuple("Link", "wallet owner grade atts")
Stake = namedtuple("Stake", "entity holder share atts")
Profile = namedtuple("Profile", "days parties atts")
Ruling = namedtuple("Ruling", "ftype link records reason accepted atts")               # ftype "passive": link is the holder
Case = namedtuple("Case", "claim payer payee day asof checks findings transfers links stakes profile rulings governance levies", defaults=((), ()))
Levy = namedtuple("Levy", "claim amount atts")               # credit the venue has really withheld from an EARLIER claim of the same pair because of chi
ID = re.compile(r"[a-z0-9][a-z0-9:_-]{0,63}")


# ---------- validation ----------
def num(x, lo=None, hi=None, what="number"):
    if isinstance(x, bool) or not isinstance(x, (int, F)):
        raise TypeError(f"{what} must be int or Fraction, got {type(x).__name__}")
    if (lo is not None and x < lo) or (hi is not None and x > hi):
        raise ValueError(f"{what}={x} outside [{lo}, {hi}]")
    return F(x)


def ident(x):
    if not isinstance(x, str) or not ID.fullmatch(x): raise ValueError(f"bad identifier {x!r}")
    return x


def day_no(x, what="day"):
    if type(x) is not int: raise TypeError(f"{what} must be an int")
    return x


# ---------- policy: validated, frozen, hashed ----------
def freeze(x):
    if isinstance(x, (dict, MappingProxyType)): return MappingProxyType({k: freeze(v) for k, v in x.items()})
    return tuple(freeze(v) for v in x) if isinstance(x, (list, tuple)) else x


def _default():
    w = dict.fromkeys(CORE, F(1)); w.update(behavioural=REG("w_behavioural"), price=REG("w_price"), solvency=F(0))
    return dict(version="0.7", core_rule="product", credit_rule="scaled", margin=True, bands=True, gate=True, merge_records=False,
                weights=w, slots=dict(zip(SLOTS, REG("slot_weights"))),
                q=dict(hard=F(1), presumptive=REG("q_presumptive"), flag=REG("q_flag")),
                theta_fund=REG("theta_fund"), band_start=REG("band_start"), min_core=REG("min_core_coverage"), passive_max=REG("passive_max_burden"),
                tau=REG("tau_placeholder"), tau_new=REG("tau_placeholder"), taper_start=REG("taper_start"), taper_end=REG("taper_end"), taper_shape=REG("taper_shape"),
                window_fwd=REG("window_fwd"), new_days=REG("newcomer_days"), new_parties=REG("newcomer_parties"), off=())


class Policy:
    __slots__ = ("_d", "digest")

    def __init__(self, **over):
        d = _default()
        for k, v in over.items():
            if k not in d: raise ValueError(f"unknown policy field {k}")
            if isinstance(d[k], dict):
                if set(v) - set(d[k]): raise ValueError(f"unknown key in {k}")
                v = {**d[k], **v}
            d[k] = v
        for k in ("theta_fund", "band_start", "min_core", "passive_max"): num(d[k], 0, 1, k)
        num(d["tau"], 0, None, "tau"); num(d["tau_new"], 0, None, "tau_new")                       # above 1 means admit nobody
        for g in ("weights", "slots", "q"): [num(v, 0, 1, f"{g}.{k}") for k, v in d[g].items()]
        if sum(d["slots"].values()) != 1: raise ValueError("slot weights must sum to 1")
        if not d["band_start"] < d["theta_fund"]: raise ValueError("a band must start below its cut")
        if d["core_rule"] not in ("product", "min") or d["credit_rule"] not in ("scaled", "cut"): raise ValueError("unknown rule")
        if d["taper_shape"] not in ("smooth", "line", "cliff"): raise ValueError("unknown taper")
        for k in ("taper_start", "taper_end", "window_fwd", "new_days", "new_parties"):
            if day_no(d[k], k) < 0: raise ValueError(k)
        for k in ("margin", "bands", "gate", "merge_records"):
            if type(d[k]) is not bool: raise TypeError(k)
        if type(d["off"]) is not tuple or set(d["off"]) - set(CLASSES): raise ValueError("off")
        if not d["window_fwd"] <= d["taper_start"] < d["taper_end"]: raise ValueError("windows are out of order")
        object.__setattr__(self, "_d", freeze(d)); object.__setattr__(self, "digest", sha(["policy", canon(self._d)]))

    def __getitem__(self, k): return self._d[k]
    def __setattr__(self, *a): raise AttributeError("a policy cannot be changed")


# ---------- canonical form and hashing ----------
def canon(x):
    """Type-tagged, so 1/2 and "1/2" differ, as do 1 and True."""
    if isinstance(x, (dict, MappingProxyType)): return ["map", sorted([[canon(k), canon(v)] for k, v in x.items()], key=json.dumps)]
    if isinstance(x, (set, frozenset)): return ["set", sorted((canon(v) for v in x), key=json.dumps)]
    if isinstance(x, tuple) and hasattr(x, "_fields"): return [type(x).__name__] + [canon(v) for v in x]
    if isinstance(x, (list, tuple)): return ["seq"] + [canon(v) for v in x]
    if isinstance(x, F): return ["frac", str(x.numerator), str(x.denominator)]
    if x is None or isinstance(x, (bool, int, str)): return [type(x).__name__, str(x)]
    raise TypeError(f"cannot hash {type(x).__name__}")


def sha(x): return hashlib.sha256(json.dumps(x).encode()).hexdigest()


def code_hash():
    """Every Python file of the release, so the simulator and the labels cannot change unseen either."""
    h = hashlib.sha256(); here = os.path.dirname(os.path.abspath(__file__))
    for n in sorted(x for x in os.listdir(here) if x.endswith(".py")):
        with open(os.path.join(here, n), "rb") as f: h.update(sha([n, hashlib.sha256(f.read()).hexdigest()]).encode())
    return h.hexdigest()


CODE_HASH = code_hash()


# ---------- signatures ----------
def context(case, venue="any"): return (venue, case.claim, case.payer, case.payee, case.day)


def sign(key, ctx, item, source, about, record):
    """A source signs the item, what the record shows, and the pair and claim it is for."""
    body = canon((ctx, item._replace(atts=()), source, about, record))
    return Att(source, about, record, hmac.new(key, json.dumps(body).encode(), hashlib.sha256).hexdigest())


def seal(key, case, venue, nonce, expires):
    """The assembler signs the whole file for one venue, one use and a last day."""
    return hmac.new(key, json.dumps(canon(("evidence file", venue, nonce, expires, case))).encode(), hashlib.sha256).hexdigest()


ALLOWED = {"Check": KINDS[:3], "Finding": ("ledger", "signed_registry", "model", "adjudicator"), "Transfer": ("ledger", "signed_registry", "model", "pricer"), "Link": KINDS[:3],
           "Stake": KINDS[:3], "Governance": KINDS[:3], "Profile": ("ledger",), "Ruling": ("adjudicator",), "Levy": ("assembler",)}


def authenticate(case, ring, venue):
    """Replace each source name by its KIND from the venue's key ring. Drop what does not
    verify, what a source may not attest, and what is malformed. Record ids become
    "source/record", so two sources can never be mistaken for one another."""
    ctx, dropped = context(case, venue), []
    def one(item):
        good = []
        for t in item.atts if type(item.atts) is tuple else ():
            known = ring.get(t.source) if type(t) is Att and isinstance(t.source, str) else None
            if known and isinstance(t.tag, str) and isinstance(t.record, str) and ID.fullmatch(t.record) and t.about in known[2] \
                    and known[0] in ALLOWED[type(item).__name__] and hmac.compare_digest(sign(known[1], ctx, item, t.source, t.about, t.record).tag.encode(), t.tag.encode()):
                good.append(Att(known[0], t.about, f"{t.source}/{t.record}", None))
        if not good or (type(item) is Transfer and not any(g.source == "ledger" and g.about == "amount" for g in good)):
            dropped.append(type(item).__name__); return None
        return item._replace(atts=tuple(good))
    many = lambda xs: tuple(y for y in map(one, xs) if y is not None)
    return case._replace(checks=many(case.checks), findings=many(case.findings), links=many(case.links), stakes=many(case.stakes), governance=many(case.governance),
                         rulings=many(case.rulings), levies=many(case.levies), transfers=None if case.transfers is None else many(case.transfers),
                         profile=one(case.profile) if case.profile else None), tuple(sorted(dropped))


# ---------- facts and tiers ----------
def kinds(f): return {t.source for t in f.atts}


def governed(case, k):
    """Limb (i) as records. For each side: k may authorise, and a search of every kind of
    instrument found nobody else who may block, both valid on the day of payment. The two
    rights must come from different source records."""
    def has(party, right):
        out = set()
        for g in case.governance:
            if g.right not in ("authorise", "no_veto") or type(g.instruments) is not tuple or set(g.instruments) - set(INSTRUMENTS): raise ValueError("bad governance record")
            if (g.principal, g.party, g.right) == (k, party, right) and day_no(g.start) <= case.day <= day_no(g.end) and (right == "authorise" or set(g.instruments) == set(INSTRUMENTS)):
                out |= {t.record for t in g.atts if t.source in PROOF and t.about == right}
        return out
    return all(any(x != y for x in has(p, "authorise") for y in has(p, "no_veto")) for p in (case.payer, case.payee))


def tier_of(f, pol, case=None):
    if f.ftype not in RULES: raise ValueError(f"unknown fact type {f.ftype}")
    _, role, needs, proof = RULES[f.ftype]
    if needs != (f.link is not None): raise ValueError(f"{f.ftype}: linking party {'missing' if needs else 'not allowed'}")
    if f.link is not None: ident(f.link)
    lo, v, up = num(f.lower, 0, 1, "lower"), num(f.value, 0, 1, "value"), num(f.upper, 0, 1, "upper")
    if not lo <= v <= up: raise ValueError("need lower <= value <= upper")
    if role == "graded": return None                             # a stake is never presumed to be control; g takes it as it is
    if f.ftype != "discretionary_funder" and v not in (0, 1): raise ValueError(f"{f.ftype} is yes or no")
    if role == "context": return "flag" if v == 1 else None
    if v < (pol["theta_fund"] if f.ftype == "discretionary_funder" else 1): return None        # below the cut the band acts, not the tier
    if f.ftype == "authorises_both" and case is not None and governed(case, f.link): return "hard"
    if f.ftype == "discretionary_funder" and lo >= pol["theta_fund"] and set(proof) <= {t.about for t in f.atts if t.source in PROOF}: return "hard"
    if role == "integrity" and any(t.source == "adjudicator" and t.about == "upheld" for t in f.atts): return "hard"
    return "presumptive"


def facts(findings, pol, case=None):
    """One fact per (type, linking party), however many reports. -> key: (tier, records, upper, point)"""
    out = {}
    for f in findings:
        t = tier_of(f, pol, case); key = (f.ftype, f.link); old = out.get(key, (None, frozenset(), F(0), F(0)))
        out[key] = (max(old[0], t, key=RANK.get), old[1] | {a.record for a in f.atts}, max(old[2], F(f.upper)), max(old[3], F(f.value)))
    return out


def funders(live, own):
    """Common discretionary funders, one entry per CONTROLLER: identities linked to one owner are added
    together, unrelated funders never are. -> controller: (upper, point)"""
    out = {}
    for (ty, link), f in live.items():
        if ty == "discretionary_funder": k = own.get(link, link); up, mid = out.get(k, (F(0), F(0))); out[k] = min(F(1), up + f[2]), min(F(1), mid + f[3])
    return out


def rebutted(key, fact, rulings):
    return fact[0] != "hard" and any(r.accepted is True and (r.ftype, r.link) == key and r.reason in REASONS[RULES[key[0]][1]]
                                     and fact[1] <= frozenset(records(r)) for r in rulings)


def records(r):
    if type(r.records) is not tuple or not all(isinstance(x, str) for x in r.records): raise TypeError("a ruling lists its records as a tuple of strings")
    return r.records


def coverage(checks, c, pol):
    best = {}
    for e in checks:
        if e.cls not in CLASSES or e.slot not in SLOTS: raise ValueError(f"unknown check {e.cls}/{e.slot}")
        if e.cls == c: best[e.slot] = max(best.get(e.slot, F(0)), num(e.power, 0, 1, "power"))
    return sum((pol["slots"][s] * x for s, x in best.items()), F(0))


def strengths(fs, rulings, pol, merge=False):
    """Fact -> strength in the score. With merge, facts that share a source record, directly or
    through a chain of others, form one group, and only the strongest of a group counts."""
    q = {k: pol["q"]["flag" if rebutted(k, f, rulings) else f[0]] for k, f in fs.items() if f[0] and RULES[k[0]][0] not in pol["off"]}
    if not merge: return q
    groups = []
    for k in q:
        hit = [g for g in groups if g[1] & fs[k][1]]
        groups = [g for g in groups if g not in hit] + [(sum((g[0] for g in hit), [k]), set(fs[k][1]).union(*[g[1] for g in hit]))]
    return {m: q[m] for m in (max(sorted(g[0], key=str), key=lambda k: (pol["weights"][RULES[k[0]][0]] * q[k], q[k])) for g in groups)}


def dependence(q, c):
    keep = F(1)
    for k, x in q.items():
        if RULES[k[0]][0] == c: keep *= 1 - x
    return 1 - keep


def score(case, fs, pol, merge=False):
    """How much was checked and how clean it was. Not a probability."""
    q = strengths(fs, case.rulings, pol, merge)
    f = {c: F(1) if c in pol["off"] else 1 - pol["weights"][c] * (1 - coverage(case.checks, c, pol) * (1 - dependence(q, c)))
         for c in CLASSES}
    S = min(f[c] for c in CORE) if pol["core_rule"] == "min" else F(1)
    for c in (AUX if pol["core_rule"] == "min" else CLASSES): S *= f[c]
    return S


# ---------- circularity ----------
def max_flow(cap, s, t):
    """Edmonds-Karp on exact integers. cap: {(u, v): capacity}."""
    L = math.lcm(*[F(c).denominator for c in cap.values()]) if cap else 1
    res, adj = {}, {}
    for (u, v), c in cap.items():
        c = int(F(c) * L)
        if c > 0 and u != v:
            res[u, v] = res.get((u, v), 0) + c; res.setdefault((v, u), 0); adj.setdefault(u, set()).add(v); adj.setdefault(v, set()).add(u)
    total = 0
    while True:
        prev, queue = {s: None}, [s]
        for u in queue:
            for v in sorted(adj.get(u, ()), key=repr):
                if v not in prev and res[u, v] > 0: prev[v] = u; queue.append(v)
            if t in prev: break
        if t not in prev: return F(total, L)
        path, v = [], t
        while prev[v] is not None: path.append((prev[v], v)); v = prev[v]
        push = min(res[e] for e in path); total += push
        for u, v in path: res[u, v] -= push; res[v, u] += push


def taper(days, start, end, shape="smooth"):
    """Weight of a flow that happened `days` from the payment: 1 up to start, 0 from end."""
    d = abs(days)
    if d <= start: return F(1)
    if d >= end: return F(0)
    if shape == "cliff": return F(0)
    u = F(d - start, end - start)
    return 1 - u if shape == "line" else 1 - u * u * (3 - 2 * u)


def settle(transfers):
    """One economic event enters once. A reversal lowers what it reverses and is not a flow.
    A returned deposit was never part of the price and is not a flow. Both need a settlement
    record from a ledger or registry; without one they are ordinary transfers."""
    by = {t.id: t for t in transfers}; out = dict(by)
    for t in sorted(transfers, key=lambda t: (t.day, t.id)):
        if t.event not in EVENTS: raise ValueError(f"unknown event {t.event}")
        if (t.ref is None) != (t.event == "payment"): raise ValueError("an event must name what it refers to, and a payment must not")
        if t.event == "payment": continue
        o = by.get(t.ref)
        if o is None or o.event != "payment" or o.day > t.day or t.claim: raise ValueError(f"{t.id} refers to nothing it could undo")
        if t.event == "forgiveness":
            if (t.src, t.dst) != (o.src, o.dst): raise ValueError("only the lender can forgive")
            continue
        if (t.src, t.dst) != (o.dst, o.src): raise ValueError("a reversal runs the other way")
        if not any(k.about == "settlement" and k.source in PROOF for k in t.atts): out[t.id] = t._replace(event="payment", ref=None); continue
        if t.event == "reversal":
            left = out[o.id].amount - t.amount
            if left < 0: raise ValueError("more reversed than was paid")
            out[o.id] = out[o.id]._replace(amount=left)
        del out[t.id]
    return tuple(out.values())


# one view of the evidence: who owns which wallet, which z to use, which holders are left out
View = namedtuple("View", "owner z excluded")
def order(t): return t.day, t.id                                  # ledger order. Nothing about judging enters it


def network(transfers, T, stakes, view, weight):
    """The flow network of section 2.4, seen from claim T.
    earlier: claims between the same two owners that come before T in ledger order
    edges(rho): for each pair of owners, the unmatched dollars (gift) and all dollars (full)
    flow(V, gift): the most of V, paid to b, that can come home. own: flow(1) with no transfers"""
    rep = lambda w: view.owner.get(w, w); a, b = rep(T.src), rep(T.dst); near = lambda t: weight(t.day - T.day)
    same = [t for t in transfers if t.claim and (rep(t.src), rep(t.dst)) == (a, b)]
    earlier = sorted((t for t in same if order(t) < order(T) and near(t) > 0), key=order)
    def holders(e):
        out = {}
        for x, h, s in stakes:
            if rep(x) == e and rep(h) != e: out[rep(h)] = out.get(rep(h), F(0)) + s
        return out
    gain, bear = holders(b), holders(a)
    for x in view.excluded:
        if x not in gain and x not in bear or x in (a, b): raise ValueError(f"passive holder {x} not found after merging")
        gain.pop(x, None)
    base, others = {t.id: t for t in transfers}, [t for t in transfers if rep(t.src) != rep(t.dst) and t not in same]
    def edges(rho):
        gift, full = {}, {}
        for t in others:
            k = rho(t)
            if k == 0: continue
            e = rep(t.src), rep(t.dst); c = (1 - view.z(t)) * t.amount
            if t.event == "forgiveness": o = base.get(t.ref); c = max(F(0), t.amount - (1 - view.z(o)) * o.amount) if o is not None else F(t.amount)
            gift[e] = gift.get(e, F(0)) + k * c; full[e] = full.get(e, F(0)) + k * t.amount
        return gift, full
    def flow(V, gift):
        if a == b: return F(V)
        cap = {("source", ("n", b)): F(V), (("n", a), "sink"): F(V)}
        for h, s in gain.items(): cap[("n", b), ("n", h)] = s * V
        for h, s in bear.items(): cap[("n", h), "sink"] = s * V
        for (u, v), c in gift.items(): cap[("n", u), ("n", v)] = cap.get((("n", u), ("n", v)), F(0)) + c
        return max_flow(cap, "source", "sink")
    return earlier, near, edges, flow, flow(F(1), {})


def charges(net, T, weight):
    """What the rule charges to each earlier claim, as seen from T, in ledger order. A transfer counts
    at the smaller of its two weights, so nobody absorbs a return that lies outside its own window."""
    earlier, near, edges, flow, own = net; out, V, S = {}, F(0), F(0)
    for j in earlier:
        v = F(j.amount); V += v; F_j = flow(V, edges(lambda t: min(near(t), weight(t.day - j.day)))[0])
        out[j.id] = min(v, max(own * v, F_j - S)); S += out[j.id]
    return out


def circuit(T, z, own, gift, full, flow):
    """B: T alone, with the payments between at most ONE other ordered pair of owners taken at full value.
    Cut at the part of T that bought nothing."""
    top = 1 - z * (1 - own); v = F(T.amount)
    if top <= own: return own
    best = flow(v, gift) / v
    for e, c in sorted(full.items()):
        if best >= top: break
        if c > gift[e]: best = max(best, flow(v, gift | {e: c}) / v)
    return min(top, best)


def chi_from(net, T, z, taken):
    """max(R, B) for one view. taken: what earlier claims of the pair have already been charged."""
    earlier, near, edges, flow, own = net; v = F(T.amount); gift, full = edges(near)
    R = min(F(1), max(own, (flow(sum((F(t.amount) for t in earlier), v), gift) - taken) / v))
    return max(R, circuit(T, z, own, gift, full, flow))


def circularity(transfers, claim, stakes, view, weight):
    """chi of one claimed payment by the definition: every earlier claim bears its own charge in full."""
    T = next((t for t in transfers if t.id == claim and t.claim), None)
    if T is None: raise ValueError("no claimed payment")
    if T.amount <= 0: return F(0)
    net = network(transfers, T, stakes, view, weight)
    return chi_from(net, T, view.z(T), sum(charges(net, T, weight).values(), F(0)))


def owners(case, grades):
    """Wallet or name -> owner, following links of these grades. A model source cannot prove a link."""
    up = {}
    def find(x):
        while x in up: x = up[x]
        return x
    for l in sorted(case.links):
        if l.grade not in GRADES: raise ValueError(f"unknown grade {l.grade}")
        if l.grade in grades and not (l.grade == "proven" and not any(t.source in PROOF and t.about == "link" for t in l.atts)):
            a, b = find(ident(l.wallet)), find(ident(l.owner))
            if a != b: up[max(a, b)] = min(a, b)
    return {x: find(x) for x in list(up)}


def chi_values(case, pol):
    """-> dict(low, point, priced, up, up_if_priced). If the premises of Proposition 6 hold, the true chi is at most `up`.
    point:        unpriced transfers count as fair, so everything they withhold is margin
    priced:       as point, with unpriced transfers at zero value (used by one comparison design)
    up_if_priced: what `up` becomes if every unpriced transfer is later shown to be fair"""
    seen, ts, open_ = set(), [], set()
    for t in case.transfers:
        for x in (t.id, t.src, t.dst): ident(x)
        if t.id in seen: raise ValueError(f"transfer {t.id} appears twice")
        seen.add(t.id); num(t.amount, 0, None, "amount")
        if type(t.claim) is not bool: raise TypeError("claim must be a bool")
        if day_no(t.day) > case.asof: raise ValueError("a transfer is dated after the evaluation day")
        zs = [num(x, 0, 1, "z") for x in (t.z_low, t.z, t.z_high)]
        if not zs[0] <= zs[1] <= zs[2]: raise ValueError("need z_low <= z <= z_high")
        if not any(k.about == "price" for k in t.atts): open_.add(t.id); t = t._replace(z_low=F(0), z=F(1), z_high=F(1))      # nobody has priced it: anything from 0 to 1
        if abs(t.day - case.day) < pol["taper_end"]: ts.append(t)
    ts = settle(ts); weight = lambda d: taper(d, pol["taper_start"], pol["taper_end"], pol["taper_shape"])
    stakes = [(ident(s.entity), ident(s.holder), num(s.share, 0, 1, "stake")) for s in case.stakes]; whole = {}
    for e, h, s in stakes: whole[e] = whole.get(e, F(0)) + s * (e != h)
    if any(x > 1 for x in whole.values()): raise ValueError("stakes in one entity exceed 1")
    own = {g: owners(case, GRADES[:g]) for g in (1, 2, 3)}; root = lambda g, w: own[g].get(w, w)
    def passive(g):
        """Accepted passive holders, largest first, while TOGETHER they stay within the cap."""
        a, held = root(g, case.payer), {}
        for r in case.rulings:
            if r.ftype == "passive" and r.accepted is True: k = root(g, ident(r.link)); held[k] = sum((s for e, h, s in stakes if root(g, h) == k and root(g, e) == a), F(0))
        out, used = [], F(0)
        for k, s in sorted(held.items(), key=lambda x: (-x[1], x[0])):
            if used + s <= pol["passive_max"]: out.append(k); used += s
        return tuple(sorted(out))
    names = set(own[3]) | set(own[3].values())
    alone = lambda k: all(root(1, w) == k for w in names if root(3, w) == root(3, k))          # nobody is even possibly behind the same holder
    out1 = passive(1); keep = tuple(k for k in out1 if alone(k))                                # the upper value leaves out only holders with no doubtful link
    views = {n: View(own[g], z, x) for n, g, z, x in (("low", 1, lambda t: t.z_high, out1), ("point", 2, lambda t: t.z, passive(2)), ("priced", 2, lambda t: F(0) if t.id in open_ else t.z, passive(2)),
                                                      ("up", 3, lambda t: t.z_low, keep), ("up_if_priced", 3, lambda t: F(1) if t.id in open_ else t.z_low, keep))}
    T = next(t for t in ts if t.id == case.claim); booked, claims = {}, {t.id for t in ts if t.claim}
    for l in case.levies:
        num(l.amount, 0, None, "levy")
        if l.claim == T.id or l.claim not in claims: raise ValueError("a levy must name another claim in the file")
        booked[l.claim] = max(booked.get(l.claim, F(0)), F(l.amount))
    if T.amount <= 0: return dict.fromkeys(("low", "point", "priced", "up", "up_if_priced"), F(0))
    nets = {n: network(ts, T, stakes, w, weight) for n, w in views.items()}
    def taken(n):
        """Charges already borne: never more than the rule puts on that claim, and beyond the part held in common never more than the venue has booked."""
        earlier, own_ = nets[n][0], nets[n][4]
        rule = charges(nets[n], T, weight) if any(j.id in booked for j in earlier) else {}
        return sum((max(own_ * j.amount, min(booked.get(j.id, F(0)), rule.get(j.id, F(0)))) for j in earlier), F(0))
    sure = taken("low"); one = lambda n, less: chi_from(nets[n], T, views[n].z(T), less)
    up = one("up", sure); easy = not open_; res = dict(up=up, up_if_priced=up if easy else min(up, one("up_if_priced", sure)))
    mid = taken("point"); point = min(up, one("point", mid)); res.update(point=point, priced=point if easy else min(up, one("priced", mid)))
    res["low"] = min(point, one("low", sum(charges(nets["up"], T, weight).values(), F(0))))
    return res


def band(x, start, cut): return min(F(1), max(F(0), (F(x) - start) / (cut - start)))


# ---------- verdict and credit ----------
def _evaluate(case, pol, chi=None):
    """The rule, on evidence taken at face value. For the simulator and the tests only: nothing
    here checks who supplied the evidence. A venue calls Engine.decide.
    chi: chi_values of this same file, if the simulator has computed them already."""
    for x in (case.claim, case.payer, case.payee): ident(x)
    if case.payer == case.payee: raise ValueError("payer and payee are the same identity")
    age = day_no(case.asof, "asof") - day_no(case.day)
    if age < 0: raise ValueError("asof is before the payment")
    stage = "provisional" if age < pol["window_fwd"] else "final" if age == pol["window_fwd"] else "review"
    for r in case.rulings:
        records(r)
        if type(r.accepted) is not bool or (r.ftype != "passive" and r.ftype not in RULES): raise ValueError("malformed ruling")
    on = [f for f in case.findings if RULES.get(f.ftype, ("?",))[0] not in pol["off"]]
    fs = facts(on, pol, case); live = {k: f for k, f in fs.items() if not rebutted(k, f, case.rulings)}
    S, alt = score(case, fs, pol, pol["merge_records"]), score(case, fs, pol, True)
    new = case.profile is not None and (day_no(case.profile.days) < pol["new_days"] or day_no(case.profile.parties) < pol["new_parties"])
    tau = pol["tau_new"] if new else pol["tau"]
    known, chi = chi, None
    if case.transfers is not None and "recapture" not in pol["off"]:
        mine = [t for t in case.transfers if t.id == case.claim]
        if len(mine) != 1 or not mine[0].claim or (mine[0].src, mine[0].dst, mine[0].day) != (case.payer, case.payee, case.day):
            raise ValueError("the claimed payment is not in the transfer record")
        chi = chi_values(case, pol) if known is None else known
    paid = {i: funders(live, owners(case, GRADES[:g])) for i, g in ((2, 3), (3, 2))}      # upper values follow every link, point values the probable ones
    def penalties(i):                                                 # i = 2: upper values, 3: point values. The largest single controller, never a sum over strangers
        phi = max((x[i - 2] for x in paid[i].values()), default=F(0))
        return band(phi, pol["band_start"], pol["theta_fund"]), max((f[i] for k, f in live.items() if k[0] == "influence_both"), default=F(0))
    (f_up, g_up), (f_mid, g_mid) = (penalties(2), penalties(3)) if pol["bands"] else ((F(0), F(0)), (F(0), F(0)))
    tiers = [f[0] for f in live.values()]
    base = REJECT if any(f[0] == "hard" for f in fs.values()) else PRESUMED_DEPENDENT if "presumptive" in tiers or any(x[1] >= pol["theta_fund"] for x in paid[3].values()) else None
    low_cover = any(coverage(case.checks, c, pol) < pol["min_core"] for c in CORE if c not in pol["off"])
    no_chi = chi is None and "recapture" not in pol["off"]
    def verdict(s): return base if base is not None else INSUFFICIENT if low_cover or no_chi or (pol["gate"] and s < tau) else ADMIT
    v = verdict(S); x = chi or dict.fromkeys(("low", "point", "priced", "up", "up_if_priced"), F(0)); used = x["up"] if pol["margin"] else x["priced"]
    if pol["credit_rule"] == "cut": used = F(1) if used >= REG("retired_cut") else F(0)       # the retired rule, for comparison only
    pays = lambda verdict_, c, f, g: 1 - max(c, f, g) if verdict_ == ADMIT and stage != "provisional" else F(0)
    share = pays(v, used, f_up, g_up); assert 0 <= share <= 1
    open_days = pol["window_fwd"] + REG("pricing_days")
    return dict(verdict=v, stage=stage, share=share, chi=None if chi is None else (x["low"], x["point"], x["up"]), f=f_up, g=g_up, charged=pays(v, F(0), f_up, g_up) - share,
                margin=pays(v, x["point"], f_mid, g_mid) - share if pol["credit_rule"] == "scaled" and share <= pays(v, x["point"], f_mid, g_mid) else F(0),
                recoverable=max(F(0), pays(v, x["up_if_priced"], f_up, g_up) - share) if age <= open_days and pol["credit_rule"] == "scaled" else F(0),
                S=S, tau=tau, newcomer=new, S_merged=alt, lineage_loss=abs(pays(verdict(alt), used, f_up, g_up) - share), authenticated=False,
                facts=tuple(sorted((k[0], f[0] or "band", k not in live) for k, f in fs.items() if f[0] or f[2] > 0)))


# ---------- the venue's engine ----------
LOCKED = MappingProxyType(dict(version="0.7", core_rule="product", credit_rule="scaled", margin=True, bands=True, gate=True, merge_records=False, off=()))


def release(policy):
    """What a release fixes. The publisher signs this; the venue keeps the signature with its keys."""
    return dict(version=LOCKED["version"], policy=policy.digest, code=CODE_HASH, register=REG.digest)


def sign_release(key, rel): return hmac.new(key, json.dumps(canon(("release", rel))).encode(), hashlib.sha256).hexdigest()


class Engine:
    """Built and run by the venue, which is trusted.
    ring:    {source: (kind, key, what it may attest)}
    policy:  must carry the locked rules, and match the release
    rel/tag: the signed release; publisher_key: the key that checks it
    used:    nonces already seen. The venue must store this between runs."""

    def __init__(self, ring, venue, policy, rel, tag, publisher_key, used=None):
        self._ring = {}
        for s, (kind, key, about) in ring.items():
            ident(s)
            if kind not in KINDS or not isinstance(key, bytes) or len(key) < REG("min_key_bytes"): raise ValueError(f"bad key ring entry {s}")
            if type(about) is not tuple or not about or set(about) - set(ABOUT[kind]): raise ValueError(f"{s} may not attest {about}")
            self._ring[s] = (kind, key, about)
        if type(policy) is not Policy or any(policy[k] != v for k, v in LOCKED.items()): raise ValueError("the policy does not carry the locked rules")
        if not isinstance(tag, str) or not hmac.compare_digest(sign_release(publisher_key, rel).encode(), tag.encode()): raise ValueError("the release is not signed by its publisher")
        if rel != release(policy) or code_hash() != rel["code"]: raise ValueError("policy, code or register differ from the release")
        self._policy, self._venue, self._used = policy, ident(venue), used if used is not None else set()

    def decide(self, case, by, nonce, expires, tag):
        """`by`: the assembler that sealed this exact file for this venue. Each seal works once."""
        if type(case) is not Case: raise TypeError("expected a Case")
        kind, key, _ = self._ring.get(by, (None, b"", ()))
        if kind != "assembler" or not isinstance(tag, str) or not hmac.compare_digest(seal(key, case, self._venue, ident(nonce), day_no(expires)).encode(), tag.encode()):
            raise ValueError("the evidence file is not sealed for this venue by a known assembler")
        if case.asof > expires or (by, nonce) in self._used: raise ValueError("the seal has expired or was already used")
        clean, dropped = authenticate(case, self._ring, self._venue)
        out = _evaluate(clean, self._policy); self._used.add((by, nonce))
        T = None if clean.transfers is None else next(t for t in clean.transfers if t.id == case.claim)
        value = F(0) if T is None else next(F(t.amount) for t in settle(clean.transfers) if t.id == T.id)
        out.update(value=value, credit=value * out["share"], book=value * out["charged"],      # book: what a levy on this claim may later say
                   dropped=dropped, authenticated=True, venue=self._venue, policy=self._policy.digest,
                   digest=sha([canon(tuple(sorted(json.dumps(canon(x)) for x in part)) if isinstance(part, tuple) else part)
                               for part in clean] + [self._venue, self._policy.digest, CODE_HASH, REG.digest]))
        assert 0 <= out["credit"] <= value
        return out


# ---------- structural quantities used by collectors ----------
def control_shares(votes, principal):
    """Least fixpoint of the majority rule. Supports a finding of authority; does not prove it."""
    for x, h in votes.items():
        if sum(num(s, 0, 1, "votes") for s in h.values()) > 1: raise ValueError(f"votes in {x} exceed 1")
    owned = {principal}
    while True:
        g = {x: sum((F(s) for i, s in h.items() if i in owned), F(0)) for x, h in votes.items()}
        new = {x for x, s in g.items() if s > REG("majority")} - owned
        if not new: return {x: (F(1) if s > REG("majority") else s) for x, s in g.items()}
        owned |= new


def multisig_share(held, threshold):
    if type(held) is not int or type(threshold) is not int or held < 0 or threshold < 1: raise ValueError("held >= 0 and threshold >= 1, as integers")
    return F(1) if held >= threshold else min(F(held, threshold), REG("multisig_cap"))


def funded_share(value, rows, k, weight=lambda days: F(1)):
    """rows: (source, amount, solicited, discretionary[, days from the payment]). Pro rata; unsolicited
    money is spent last. Older funding counts at its taper weight, so there is no cliff at day -31."""
    value = num(value, 0, None, "value"); need = value; got = F(0)
    if value == 0: raise ValueError("value must be positive")
    for asked in (True, False):
        part = [r for r in rows if r[2] is asked]; tot = sum((num(r[1], 0, None, "amount") for r in part), F(0)); use = min(need, tot)
        if tot: got += use * sum((F(r[1]) * weight(r[4] if len(r) > 4 else 0) for r in part if r[0] == k and r[3]), F(0)) / tot
        need -= use
    return got / value


# ---------- cost per credited dollar, inside attack model M ----------
def strategy_cost(chi, lag, *, f, r, z, bond, carry_days, pi_struct, pi_return, weight=F(1)):
    """(expected cost, expected credited share) per dollar for a single return lag."""
    chi, f, r, z, bond = num(chi, 0, 1, "chi"), num(f, 0), num(r, 0), num(z, 0, 1), num(bond, 0)
    ps, pr = num(pi_struct, 0, 1), num(pi_return, 0, 1) if chi > 0 else F(0)
    anyp = 1 - (1 - ps) * (1 - pr)
    cost = f + (1 - chi) * (1 - z) + chi * r * F(num(lag, 0), REG("year_days")) + r * bond * F(num(carry_days, 0), REG("year_days")) + anyp * bond
    return cost, (1 - ps) * (1 - chi * pr * num(weight, 0, 1, "weight"))        # a traced return withdraws credit at its taper weight


def phi_M(lags, pi_return, weight=lambda l: F(1), **kw):
    """Cheapest cost per credited dollar. None if nothing is ever credited."""
    lags = list(lags); c = [(strategy_cost(F(0), 0, pi_return=F(0), **kw), 0, None)]
    c += [(strategy_cost(F(1), l, pi_return=pi_return(l), weight=weight(l), **kw), 1, l) for l in lags]
    ok = [(x / k, chi, l) for (x, k), chi, l in c if k > 0]
    return min(ok, key=lambda t: t[0]) if ok else None


def profit(chi, lag, *, gain, sigma, clawback, **kw):
    """Per dollar. With partial clawback, rewards on withdrawn credit are only partly recovered."""
    cost, keep = strategy_cost(chi, lag, **kw)
    return keep * (num(gain, 0) + num(sigma, 0)) + (1 - keep) * (1 - num(clawback, 0, 1)) * sigma - cost
