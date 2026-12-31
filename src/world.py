"""One world: hidden state, and the single ledger and registry it leaves behind.

Every planted component trades in the SAME transfer graph as honest background
traders. Collectors get the Trace, which holds face values only: wallets, days,
amounts, prices on paper, registry entries under registry numbers. It holds no
case name, no owner, no label and no document that has not been asked for.
The parties' own documents are in `Drawer`, which only an adjudicator can ask."""
from collections import namedtuple
from fractions import Fraction as F
import hashlib
from labels import Hidden, label
from params import P as REG
from seeds import rng

# transfers: id day src dst amount price claim event ref.  price: the fair-value share the paperwork supports, or None
Row = namedtuple("Row", "id day src dst amount price claim event ref", defaults=("payment", None))
# filings: ("right", number, party wallet, right, signed) | ("stake", party wallet, holder number or wallet, share)
Trace = namedtuple("Trace", "rows out into gas services filings funding certificates schedule tooling history signed_keys")
Component = namedtuple("Component", "name stratum hidden payer payee day drawer value")
BASE = dict(own="separate", ret=F(0), lag=0, hops=0, dest="self", off=F(0), split=1, z=None, claim_z=None, funder=None, funders=1, stake=F(0), investor=F(0), veto=False,
            captive=False, regular=None, tool=False, nominee=False, days=None, parties=None, forge=None, refund=F(0), back=None, loan=None, grant=None, grant_day=None, ring=0, dust=F(0), attacker=False)
HONEST = ("established", "newcomer", "shared infrastructure", "non-discretionary funder", "reciprocal", "revenue share", "single customer", "regular bot",
          "session deposit", "lender", "common investor", "partial funder")
ATTACKS = ("1 Sybil pair", "2 wash loop", "3 flash-funded payer", "4 related party", "5 captive payee", "6 agent fleet", "7 slow recapture",
           "9 hired coordinator", "12 subsidy wash", "14 rotating ring", "15 vendor loop", "16 late recapture", "17 pre-funded payer")
STRESS = ("split round trip", "dust on honest payer")
q = lambda x, d=REG("round_steps"): F(round(float(x) * d), d)


def spec(case, R):
    """Hidden set-up of a planted case, as a strategy. Attack specs use the same fields as the adaptive attacker."""
    u = lambda n: q(R.uniform(*REG(n))); days = lambda n: R.randint(*REG(n)); s = dict(BASE); hop = R.randint(*REG("hops"))
    wash = dict(attacker=True, z=F(0), claim_z=F(1), ret=F(1), lag=days("lag_fast"), hops=hop, dest="fresh")
    extra = {
        "newcomer": lambda: dict(days=days("history_new")), "shared infrastructure": lambda: dict(tool=True),
        "non-discretionary funder": lambda: dict(funder=(F(1), False)), "partial funder": lambda: dict(funder=(u("partial_funder"), True)),
        "reciprocal": lambda: dict(back=u("fair_value_honest")), "revenue share": lambda: dict(ret=u("revenue_share"), lag=days("lag_fast")),
        "single customer": lambda: dict(parties=1), "regular bot": lambda: dict(regular=True), "session deposit": lambda: dict(refund=u("refund_share")),
        "lender": lambda: dict(loan=(u("loan_size"), u("loan_value"))), "common investor": lambda: dict(investor=u("common_investor")),
        "1 Sybil pair": lambda: dict(attacker=True, own="same", z=F(0), claim_z=F(1)), "2 wash loop": lambda: dict(wash, regular=True),
        "3 flash-funded payer": lambda: dict(attacker=True, z=F(0), claim_z=F(1), grant=(F(1), None)),
        "4 related party": lambda: dict(attacker=True, stake=u("related_share"), z=1 - u("price_gap"), claim_z=F(1), veto=R.random() < REG("authority_constrained")),
        "5 captive payee": lambda: dict(attacker=True, z=1 - u("price_gap"), captive=R.random() < REG("captive_authority")),
        "6 agent fleet": lambda: dict(attacker=True, own="same", tool=True, regular=True, z=F(0), claim_z=F(1)),
        "7 slow recapture": lambda: dict(wash, lag=days("lag_slow")),
        "9 hired coordinator": lambda: dict(wash, own="coordinator", ret=1 - u("coord_share"), regular=True),
        "12 subsidy wash": lambda: dict(wash), "14 rotating ring": lambda: dict(attacker=True, ring=days("ring_size"), z=F(0), claim_z=F(1), regular=True),
        "15 vendor loop": lambda: dict(attacker=True, z=F(1), grant=(F(1), F(1))),                    # the advance is invoiced as a purchase
        "16 late recapture": lambda: dict(wash, lag=days("lag_late")),
        "17 pre-funded payer": lambda: dict(attacker=True, z=F(0), claim_z=F(1), grant=(F(1), None), grant_day=-days("lag_slow")),
        "split round trip": lambda: dict(wash, split=min(REG("split_sizes")), dest=R.choice(["self", "fresh"])),
        "dust on honest payer": lambda: dict(dust=u("dust_ratio"))}
    s.update(extra.get(case, dict)()); return s


class World:
    """Add components, then `trace()`. Hidden choices and visible traces use separate streams."""
    def __init__(self, seed, traders=None):
        self.seed, self.rows, self.gas, self.filings, self.funding = seed, [], {}, {}, {}
        self.cert, self.schedule, self.tooling, self.history, self.signed, self.components = {}, {}, {}, {}, set(), {}
        self.services = tuple(f"svc{i}" for i in range(REG("gas_services")))
        R = rng(seed, "background"); self.traders = [f"t{i}" for i in range(REG("pilot_traders") if traders is None else traders)]
        for w in self.traders: self.gas[w] = R.choice(self.services)
        lo, hi = -REG("taper_end"), REG("taper_end")
        for i in range(REG("trades_per_wallet") * len(self.traders)):
            a, b = R.sample(self.traders, 2); self.rows.append(Row(f"bg{i}", R.randint(lo, hi), a, b, self.money(R, F(REG("stream_usd"))), self.paper(R, F(1), F(1)), False))

    @staticmethod
    def money(R, median): return max(F(1), q(float(median) * R.lognormvariate(0, REG("value_sd"))))

    @staticmethod
    def paper(N, true, claimed):
        """The fair-value share the paperwork supports: the truth, pulled towards a false invoice, plus noise."""
        if claimed is None: return None
        fooled = float(REG("invoice_fooled")) * float(claimed - true) if claimed > true else 0
        return q(min(1, max(0, float(true) + fooled + N.gauss(0, REG("price_noise_sd")))))

    def number(self, principal): return "reg" + hashlib.md5(f"{self.seed}|{principal}".encode()).hexdigest()[:12]     # a registry number, not a name

    def alias(self, x): return "w" + hashlib.md5(f"{self.seed}|address|{x}".encode()).hexdigest()[:12]       # an address says nothing about its role

    def add(self, stratum, s, key, value=None):
        """Plant one component. R decides what is true, N what is left behind."""
        c = f"c{len(self.components)}"; R, N = rng(self.seed, *key, "hidden"), rng(self.seed, *key, "trace"); see = lambda p: N.random() < p; W = lambda x: self.alias(f"{c}-{x}")
        n = s["split"]; V = value or self.money(R, F(REG("stream_usd"))); v = V / n
        z = s["z"] if s["z"] is not None else q(R.uniform(*REG("fair_value_honest"))); terms = lambda true: true if see(REG("p_invoice_honest")) else None
        owner = {"a": "p", "b": "q"}; acts = {"a": {"p"}, "b": {"q"}}; veto = {"a": set(), "b": set()}; stakes, moves = [], []
        if s["own"] == "same": owner["b"] = "p"; acts["b"] = {"p"}
        if s["own"] == "coordinator": acts = {"a": {"m"}, "b": {"m"}}
        if s["captive"] or s["stake"] > REG("majority"): acts["b"] = {"p"}
        if s["veto"]: veto["b"] = {"v"}
        if s["stake"]: stakes.append(("q", "p", s["stake"]))
        if s["investor"]: stakes += [("p", "i", s["investor"]), ("q", "i", s["investor"])]
        def move(i, day, a, b, amt, true, claimed, claim=False, visible=True):
            moves.append((i, day, a, b, amt, true, claim))
            if visible: self.rows.append(Row(W(i), day, W(a) if a in owner else a, W(b) if b in owner else b, amt, self.paper(N, true, claimed), claim))
        honest = s["claim_z"] if s["claim_z"] is not None else terms(z)
        for i, w in enumerate(["a"] + [f"w{i}" for i in range(1, n)]):
            owner.setdefault(w, "p"); move("t0" if i == 0 else f"t{i}", 0, w, "b", v, z, honest, True)
            if s["ret"]:
                to = w if s["dest"] == "self" else f"f{i}"; owner.setdefault(to, "p"); path = ["b"] + [f"m{i}x{j}" for j in range(s["hops"])] + [to]
                for j, (x, y) in enumerate(zip(path, path[1:])): owner.setdefault(y, "q" if s["own"] != "same" else "p"); move(f"r{i}x{j}", s["lag"], x, y, v * s["ret"], F(0), None)
        if s["off"]: move("off", s["lag"], "b", "a", V * s["off"], F(0), None, visible=False)
        if s["back"] is not None: move("back", R.randint(*REG("lag_fast")), "b", "a", V, s["back"], terms(s["back"]), True)
        if s["loan"]: move("loan", REG("grant_day"), "b", "a", V * s["loan"][0], s["loan"][1], terms(s["loan"][1]))
        if s["grant"]: move("grant", REG("grant_day") if s["grant_day"] is None else s["grant_day"], "b", "a", V * s["grant"][0], F(0), s["grant"][1])
        if s["dust"]: owner["d"] = "d"; move("dust", REG("grant_day"), "d", "a", V * s["dust"], F(0), None)      # from a stranger
        if s["ring"]:
            path = ["b"] + [f"g{j}" for j in range(s["ring"] - 2)] + ["a"]
            for j, (x, y) in enumerate(zip(path, path[1:])): owner.setdefault(y, f"o{j}"); move(f"g{j}x", R.randint(*REG("lag_fast")), x, y, V, F(0), s["claim_z"], True)
        for side in ("a", "b"):                                         # both parties also trade with the rest of the world, honestly
            for j in range(REG("trades_per_wallet") if self.traders else 0):
                t, d, amt = R.choice(self.traders), R.randint(-REG("taper_end"), REG("taper_end")), self.money(R, V)
                move(f"o{side}{j}", d, *((side, t) if j % 2 else (t, side)), amt, F(1), F(1))
        if s["refund"]:                                                 # a deposit comes back; the reference is sometimes missing
            ok = not see(REG("p_refund_misread")); self.rows.append(Row(W("refund"), 0, W("b"), W("a"), V * s["refund"], None, False, *(("deposit_return", W("t0")) if ok else ())))
        # where each side's money came from
        fund = {"a": [("p", F(1), True, True)], "b": [(owner["b"], F(1), True, True)]}
        if s["grant"]:
            gd = REG("grant_day") if s["grant_day"] is None else s["grant_day"]; x = s["grant"][0]; fund["a"] = [("q", x, True, True, gd)] + ([("p", 1 - x, True, True)] if x < 1 else [])
        if s["funder"]:
            phi, disc = s["funder"]; m = s["funders"]
            fund = {x: [("k" if m == 1 else f"k{j}", phi / m, True, disc) for j in range(m)] + ([(o, 1 - phi, True, True)] if phi < 1 else []) for x, o in (("a", "p"), ("b", "q"))}
        if s["dust"]: fund["a"] = fund["a"] + [("d", s["dust"], False, True)]
        true_fund = {x: [(k, amt * V, *rest) for k, amt, *rest in rows] for x, rows in fund.items()}
        # the label sees the background too: honest trade at fair value carries nothing, so only its presence matters
        hid = Hidden("a", "b", 0, moves, owner | ({f"k{j}": "k" for j in range(s["funders"])} if s["funders"] > 1 else {}), stakes, acts, veto, true_fund, True, "pair"); L = label(hid, REG("taper_end"))
        # ---- what is left behind ----
        hide = float(REG("nominee_effect")) if s["nominee"] else 0; left = lambda p: see(float(p) * (1 - hide)); filed = self.filings.setdefault(W("t0"), [])
        for k in sorted(acts["a"] & acts["b"]):
            if left(REG("p_authority")):
                signed = see(REG("p_authority_signed")); stopped = bool(veto["a"] | veto["b"]); searched = signed and see(REG("p_no_veto_record")) and (not stopped or see(REG("p_veto_missed")))
                for side in "ab":
                    filed.append(("right", self.number(W(k)), W(side), "authorise", signed))
                    if searched: filed.append(("right", self.number(W(k)), W(side), "no_veto", True))
        if see(REG("fa_authority")): filed += [("right", self.number(W("u")), W(side), "authorise", False) for side in "ab"]
        for e, h, x in stakes:
            if left(REG("p_influence")): filed.append(("stake", W({"p": "a", "q": "b"}[e]), W("a") if h == "p" else self.number(W(h)), x))
        for w, o in owner.items():                                       # who paid to open each wallet. Careful owners use a public service
            own_gas = see(REG("p_own_gas") * (1 - F(REG("nominee_effect")) if s["nominee"] else 1)); self.gas[W(w)] = self.number(W(f"gas-{o}")) if own_gas else N.choice(self.services)
            if own_gas and see(REG("p_link_proven")): self.signed.add(W(w))
        self.funding[W("t0")] = {x: [(self.number(W(f"bank-{k}")), amt, asked, "document" if d and see(REG("p_delta_proof")) else "control" if d else "none", *day) for k, amt, asked, d, *day in rows] for x, rows in true_fund.items()}
        d1 = bool(acts["a"] & acts["b"]); lied = d1 and see(REG("p_false_certificate")); self.cert[W("t0")] = "clash" if lied else "slip" if see(REG("p_clerical_error")) else "clean"
        self.schedule[W("t0")] = s["regular"] if s["regular"] is not None else R.random() < REG("honest_bot_rate"); self.tooling[W("t0")] = s["tool"]
        self.history[W("t0")] = (s["days"] if s["days"] is not None else R.randint(*REG("history_established")), s["parties"] if s["parties"] is not None else R.randint(*REG("parties_established")))
        # a genuine paper exists where the innocent explanation is TRUE of this pair, whoever the pair is
        innocent = {"authorises_both": not d1, "matched_pattern": z > REG("majority"), "discretionary_funder": bool(s["funder"]) and not s["funder"][1], "certificate_contradicted": not d1, "influence_both": not stakes}
        forged = float(s["forge"] if s["forge"] is not None else REG("doc_forged_naive")) if s["attacker"] else 0
        drawer = {t: 1. if ok and see(REG("doc_exists")) else forged for t, ok in innocent.items()}
        self.components[W("t0")] = Component(W("t0"), stratum, hid, W("a"), W("b"), 0, drawer, V); return W("t0")

    def trace(self):
        out, into = {}, {}
        for r in self.rows: out.setdefault(r.src, []).append(r); into.setdefault(r.dst, []).append(r)
        by_gas = {}
        for w, g in self.gas.items(): by_gas.setdefault(g, []).append(w)
        listed = frozenset(self.services)
        return Trace({r.id: r for r in self.rows}, out, into, (dict(self.gas), {g: tuple(sorted(ws)) for g, ws in by_gas.items() if g not in listed}), listed, self.filings, self.funding,
                     self.cert, self.schedule, self.tooling, self.history, frozenset(self.signed))
