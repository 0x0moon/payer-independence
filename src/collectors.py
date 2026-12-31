"""Collectors and adjudicator. They read the Trace and nothing else.

Each check states its power, and the power is what the collector really has: a
planted signal is found with exactly that chance (test_leakage.py measures it).
What is seen of one record is fixed by that record, so evidence only grows with time."""
from fractions import Fraction as F
from predicate import Att, Check, Finding, Transfer, Link, Stake, Governance, Profile, Ruling, Case, CLASSES, SLOTS, INSTRUMENTS, RULES, REASONS, Policy, facts, funded_share, taper
from params import P as REG
from seeds import hit, noise, NORMAL
from world import q

STANDARD = Policy(); WEIGHT = lambda days: taper(days, STANDARD["taper_start"], STANDARD["taper_end"], STANDARD["taper_shape"])
def att(kind, *about, rec=None): return tuple(Att(kind, x, f"{kind}/{rec or x}", None) for x in about)


THIN = (("control", "primary"), ("behavioural", "primary"), ("behavioural", "secondary"))      # what a short history hides: filings and habits. A ledger shows a young wallet as well as an old one


def powers(days, age):
    """Chance of finding a planted signal, by class and slot. No return can have shown up before the window closes."""
    grow = min(F(1), F(days + age, REG("history_full")))      # history goes on growing after the payment
    seen = {("recapture", "primary"): REG("p_return_hop")}      # for a direct return on the day itself; longer and older routes are harder
    return {(c, s): F(0) if (c, s) == ("recapture", "primary") and age < REG("window_fwd") else p * seen.get((c, s), 1) * (grow if (c, s) in THIN else 1) for c in CLASSES for s, p in zip(SLOTS, REG("nominal_power"))}


def seen_price(price, width):
    if price is None: return F(0), F(0), F(0)
    return max(F(0), price - width), price, min(F(1), price + width)


def reach(t, start, depth, day, seen, forward):
    """Wallets reachable by visible transfers, with their distance. A listed public service is a wall: money inside it cannot be followed."""
    dist, edge = {w: 0 for w in start}, list(start)
    for k in range(1, depth + 1):
        new = []
        for w in edge:
            for r in (t.out if forward else t.into).get(w, ()):
                x = r.dst if forward else r.src
                if r.day <= day and abs(r.day) < REG("taper_end") and x not in dist and x not in t.services and seen(r): dist[x] = k; new.append(x)
        edge = new
    return dist


def collect(t, claim, day, key):
    """Evidence about one claimed payment as it stands on `day`."""
    T = t.rows[claim]; a, b = T.src, T.dst; days, parties = t.history[claim]; pw = powers(days, day - T.day); see = lambda c, s, *item: hit(pw[c, s], key, c, *item)      # items name their record, or the claim
    found = lambda r: r.id == claim or hit(float(pw["recapture", "primary"]) * REG("p_return_decay") ** abs(r.day - T.day), key, "hop", r.id)
    # 1. wallets that share a private opener with a or b
    gas, groups = t.gas; links, alias = [], {a: {a}, b: {b}}
    def tie(w, x):
        proven = w in t.signed_keys and x in t.signed_keys
        return Link(max(w, x), min(w, x), "proven" if proven else "possible" if hit(REG("p_link_possible"), key, "weak", w, x) else "probable", att("ledger" if proven else "model", "link", rec=f"{w}-{x}"))
    for x in (a, b):
        for w in groups.get(gas.get(x), ()):
            if w != x and see("control", "secondary", "gas", w, x): links.append(tie(w, x)); alias[x].add(w)
    if hit(REG("fa_link"), key, "false link", claim): links.append(Link(max(a, b), min(a, b), "probable", att("model", "link", rec="false")))
    # 2. every visible route from the payee's side to the payer's side
    H = REG("trace_hops"); ahead, behind = reach(t, alias[b], H, day, found, True), reach(t, alias[a], H, day, found, False)
    keep = {r.id: r for w in ahead for r in t.out.get(w, ()) if r.day <= day and abs(r.day) < REG("taper_end") and r.dst in behind and ahead[w] + 1 + behind[r.dst] <= H and found(r)}
    keep |= {r.id: r for w in alias[a] for r in t.out.get(w, ()) if r.claim and r.day <= day and r.dst in alias[b]}; keep[claim] = T
    rows = [keep[i] for i in sorted(keep) if keep[i].ref is None or keep[i].ref in keep]
    m = max(1, sum(r.price is not None for r in rows)); width = q(NORMAL.inv_cdf(1 - float(1 - REG("chi_confidence")) / m) * REG("price_noise_sd"))
    transfers = tuple(Transfer(r.id, r.day, r.src, r.dst, r.amount, *seen_price(r.price, width), r.claim, att("ledger", "amount", *(["settlement"] if r.ref else []), rec=r.id) + (att("model", "price", rec=r.id) if r.price is not None else ()), r.event, r.ref) for r in rows)
    # 3. registries
    E, rights, stakes = [], [], []; say = lambda ty, link, v, lo, up, atts: E.append(Finding(ty, link, F(v), F(lo), F(up), atts))
    for f in t.filings.get(claim, ()):
        if f[0] == "right" and see("control", "primary", "right", f[1]):
            rights.append(Governance(f[1], f[2], f[3], INSTRUMENTS, T.day, T.day, att("signed_registry" if f[4] else "model", f[3], rec=f"{f[1]}-{f[2]}-{f[3]}")))
        if f[0] == "stake" and see("control", "primary", "stake", f[1]): stakes.append(Stake(f[1], f[2], f[3], att("signed_registry", "stake", rec=f"stake-{f[1]}")))
    for k in sorted({g.principal for g in rights if g.right == "authorise"}): say("authorises_both", k, 1, 1, 1, att("model", "authorise", rec=k))
    held = {}
    for s in stakes: held.setdefault(s.holder, {})[s.entity] = s.share
    for h, d in sorted(held.items()):
        x = d.get(b, F(0)) if h == a else min(d.get(a, F(0)), d.get(b, F(0)))
        if x: say("influence_both", h, x, x, x, att("signed_registry", "stake", rec=f"both-{h}"))
    # 4. funding: a source has a name only if the tracer found it
    rows_ = {x: [(k if see("funding", "primary", claim, x, k) else f"unknown-{x}{i}", amt, asked, d, *dd) for i, (k, amt, asked, d, *dd) in enumerate(t.funding[claim][x])] for x in "ab"}; whole = sum(r[1] for r in rows_["b"])
    for k in sorted({r[0] for r in rows_["a"]} & {r[0] for r in rows_["b"]}):
        kinds = {r[3] for x in "ab" for r in rows_[x] if r[0] == k}; phi = min(funded_share(whole, [(*r[:3], True, *r[4:]) for r in rows_[x]], k, WEIGHT) for x in "ab"); w = REG("interval_width") if phi < 1 else 0
        paper = "document" in kinds; control = paper or (hit(REG("misread_delta_up"), key, "delta", claim, k) if "none" in kinds else see("funding", "secondary", "delta", claim, k))
        if control: say("discretionary_funder", k, phi, max(0, phi - w), min(1, phi + w), att("ledger", "amount", rec=f"fund-{k}") + att("signed_registry" if paper else "model", "discretion", rec=f"control-{k}"))
        else: say("nondiscretionary_funder", k, 1, 1, 1, att("model", "amount", rec=f"fund-{k}"))
    # 5. the rest
    if t.certificates[claim] == "slip" or (t.certificates[claim] == "clash" and rights and see("control", "attested", "certificate", claim)): say("certificate_contradicted", None, 1, 1, 1, att("model", "observed", rec="certificate"))
    if (see("behavioural", "primary", "pattern", claim) if t.schedule[claim] else hit(REG("fa_pattern"), key, "pattern", claim)): say("matched_pattern", None, 1, 1, 1, att("model", "observed", rec="pattern"))
    if t.tooling[claim] and see("behavioural", "secondary", "tool", claim): say("shared_tooling", None, 1, 1, 1, att("model", "observed", rec="tool"))
    if T.price is not None and 1 - T.price > REG("price_report_cut") and see("price", "primary", "gap", claim): say("price_deviation", None, 1, 1, 1, att("model", "observed", rec="price"))
    checks = tuple(Check(c, s, p, att("model", "look", rec=f"{c}-{s}")) for (c, s), p in pw.items())
    return Case(claim, a, b, T.day, day, checks, tuple(E), transfers, tuple(links), tuple(stakes), Profile(days, parties, att("ledger", "history")), (), tuple(rights))


def adjudicate(case, ask, key):
    """Rules on contested facts. `ask(fact type)` returns the quality of the paper the pair files when asked. The adjudicator is told nothing else about the pair."""
    out = []
    for (ty, link), (tier, recs, up, _) in sorted(facts(case.findings, STANDARD, case).items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        if not (tier == "presumptive" or (tier is None and up > 0)) or not hit(REG("rebuttal_filed"), key, "filed", ty, link): continue
        yes = ask(ty) + noise(REG("doc_noise_sd"), key, "read", ty, link) >= REG("doc_cut")
        out.append(Ruling(ty, link, tuple(sorted(recs)), REASONS[RULES[ty][1]][-1], yes, att("adjudicator", "ruling", rec=f"{ty}-{link or 'pair'}")))
    return case._replace(rulings=tuple(out))
