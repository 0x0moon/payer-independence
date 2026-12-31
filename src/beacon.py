"""How the test seed is drawn, so that anybody can see it was not chosen (section 8.6).

  1. FREEZE    run_gate_b.py writes one hash over code, register, thresholds and attackers.
  2. ANNOUNCE  that hash and ONE future round of a public random beacon are published
               together, at least `beacon_lead_hours` before the round. Publishing is
               Grey's step: nothing here sends anything.
  3. WAIT      nobody can know the round's value yet, the beacon's operators included.
  4. DRAW      once it is out, seed = SHA-256(freeze | round | value).
  5. RUN ONCE  a second round may be named only if the run is void, and the reason and
               the void run are published with the result.

The beacon is drand's `quicknet` chain. Its randomness is the SHA-256 of a threshold
signature. This file checks that hash, the round's time and the lead. It does NOT check
the signature itself, which needs a pairing library: use a drand client for that, and
compare the value from two relays run by different organisations.
"""
import hashlib, json, sys
from datetime import datetime, timezone
from params import P as REG

HOUR = REG("hour_seconds")


def round_time(n):
    """Unix time at which round n is published. Round 1 comes at genesis."""
    if type(n) is not int or n < 1: raise ValueError("a round is a whole number from 1")
    return REG("beacon_genesis") + (n - 1) * REG("beacon_period")


def round_after(t):
    """The first round published at or after unix time t."""
    if t <= REG("beacon_genesis"): return 1
    return -((REG("beacon_genesis") - t) // REG("beacon_period")) + 1


def utc(t): return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def announcement(freeze, published_at):
    """The text to publish. The round follows from the time of publishing by a fixed rule, so there is no choice left in it."""
    if len(freeze) != 64 or set(freeze) - set("0123456789abcdef"): raise ValueError("not a freeze hash")
    n = round_after(published_at + REG("beacon_lead_hours") * HOUR)
    return dict(freeze=freeze, chain=REG("beacon_chain"), round=n, round_time=round_time(n), round_time_utc=utc(round_time(n)), published_at=published_at,
                rule="the first round at least %d hours after publication" % REG("beacon_lead_hours"), seed_rule="SHA-256(freeze|drand quicknet <round>|randomness in hex)")


def seed(ann, freeze, value):
    """value: {"round", "signature", "randomness"} as a relay returns it, hex text. -> the test seed, or an error."""
    if ann["freeze"] != freeze: raise ValueError("the announcement is for another freeze")
    if {k: ann[k] for k in ("chain", "round", "round_time")} != {k: announcement(freeze, ann["published_at"])[k] for k in ("chain", "round", "round_time")}: raise ValueError("the round does not follow from the time of publication")
    if value["round"] != ann["round"]: raise ValueError("this is the value of another round")
    if hashlib.sha256(bytes.fromhex(value["signature"])).hexdigest() != value["randomness"].lower(): raise ValueError("the randomness is not the hash of the signature")
    from seeds import seed_from
    return seed_from(freeze, f"drand quicknet {ann['round']}", value["randomness"].lower())


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit("python3 beacon.py FREEZE_HASH UNIX_TIME_OF_PUBLICATION   (prints the announcement; publishes nothing)")
    print(json.dumps(announcement(sys.argv[1], int(sys.argv[2])), indent=1))
