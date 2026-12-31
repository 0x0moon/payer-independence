"""Helpers shared by the test files: a venue with its key ring, and short ways to write signed evidence."""
import os
from fractions import Fraction as F
from params import P as REG
from predicate import *
from predicate import _evaluate
from labels import Hidden, label

HERE = os.path.dirname(os.path.abspath(__file__))
K = {x: x.encode().ljust(32, b".") for x in ("chain", "register", "notary", "tracer", "judge", "desk", "pricer")}; PUB = b"publisher".ljust(32, b".")
KIND = dict(chain="ledger", register="signed_registry", notary="signed_registry", tracer="model", judge="adjudicator", desk="assembler", pricer="pricer")
RING = {x: (KIND[x], K[x], ABOUT[KIND[x]]) for x in K}
def make(pol, ring=RING, venue="shop", used=None): rel = release(pol); return Engine(ring, venue, pol, rel, sign_release(PUB, rel), PUB, used)
POL = Policy(); ENG = make(POL); CTX = ("shop", "t0", "a", "b", 0); LAST = 10**6
nonce = iter(range(10**9))


def S(item, *by, ctx=CTX): return item._replace(atts=tuple(sign(K[s], ctx, item, s, about, rec) for s, about, rec in by))
def chk(c, s, p=F(1)): return S(Check(c, s, p, ()), ("tracer", "look", "k"))
def tr(i, u, v, amt, z=None, claim=False, day=1, width=0):
    z0 = F(0) if z is None else F(z); t = Transfer(i, day, u, v, F(amt), max(F(0), z0 - width), z0, min(F(1), z0 + width), claim, ())
    return S(t, ("chain", "amount", i), *([] if z is None else [("tracer", "price", i)]))
def fnd(t, v=1, lo=None, up=None, link="k", by=(("tracer", "observed", "r1"),)):
    return S(Finding(t, link if RULES[t][2] else None, F(v), F(v if lo is None else lo), F(v if up is None else up), ()), *by)
def rule(f, recs, reason="measurement", yes=True, who="judge", link="k"): return S(Ruling(f, link, tuple(x if "/" in x else "tracer/" + x for x in recs), reason, yes, ()), (who, "ruling", "d1"))
def gov(k="k", party="a", right="authorise", by="register", rec="g", ins=INSTRUMENTS, start=-5, end=5): return S(Governance(k, party, right, ins, start, end, ()), (by, right, rec + party + right[0]))
PROOF_I = tuple(gov(party=p, right=x, by=w) for p in "ab" for x, w in (("authorise", "register"), ("no_veto", "notary")))
FULL = tuple(chk(c, s) for c in CLASSES for s in SLOTS); PAY = tr("t0", "a", "b", 100, 1, True, 0)
def case(checks=FULL, findings=(), transfers=(PAY,), links=(), stakes=(), rulings=(), asof=30, profile=None, governance=(), levies=()):
    return Case("t0", "a", "b", 0, asof, tuple(checks), tuple(findings), transfers, tuple(links), tuple(stakes), profile, tuple(rulings), tuple(governance), tuple(levies))
def put(c, eng=ENG): x = f"n{next(nonce)}"; return eng.decide(c, "desk", x, LAST, seal(K["desk"], c, "shop", x, LAST))
def go(eng=ENG, **k): return put(case(**k), eng)
def eng(**k): return make(Policy(**k))
sim = lambda pol, **k: _evaluate(authenticate(case(**k), RING, "shop")[0], Policy(**pol))      # comparison designs never go through the engine
