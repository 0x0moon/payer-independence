"""The collectors as they stood before the correction of 2026-12-30, for the sensitivity arm only.

collectors.py is frozen. The correction made after seeing results was one rule: what a
short history hides. This file runs the SAME collector code with the earlier rule put
back, as the v0.6 changelog describes runs 1 and 2: a short history lowered EVERY
detection rate, even for transfers in plain sight on a ledger, and history did not go on
growing after the payment. The file of that run was not kept, so this is a rebuild. It
gives the calibration figures of run 2 (0.213, 0.082) and, for that run's own attack,
0.925 on 400 streams where run 2 printed 0.930 on 100. Nothing else differs (test_gate_b.py checks this)."""
import importlib.util, os
from fractions import Fraction as F
from predicate import CLASSES, SLOTS
from params import P as REG

_spec = importlib.util.spec_from_file_location("collectors_old_copy", os.path.join(os.path.dirname(os.path.abspath(__file__)), "collectors.py"))
_copy = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_copy)


def powers(days, age):
    grow = min(F(1), F(days, REG("history_full"))); seen = {("recapture", "primary"): REG("p_return_hop")}
    return {(c, s): F(0) if (c, s) == ("recapture", "primary") and age < REG("window_fwd") else p * seen.get((c, s), 1) * (grow if s != "attested" else 1) for c in CLASSES for s, p in zip(SLOTS, REG("nominal_power"))}


_copy.powers = powers
collect = _copy.collect
