"""Random streams and the freeze-then-seed protocol (section 8.6)."""
import hashlib, json, random
from statistics import NormalDist
from predicate import CODE_HASH, sha
from params import P as REG

NORMAL = NormalDist()


def rng(master, *key):
    """One stream for each (split, world, component, purpose). Adding a stream never shifts another."""
    return random.Random(int.from_bytes(hashlib.sha256(json.dumps([str(master), *map(str, key)]).encode()).digest(), "big"))


def unit(key, *item):
    """A number in (0, 1) fixed by the key and the thing it is about. What a collector sees of one
    record therefore never depends on the order of the search, on other records or on later days."""
    return (int.from_bytes(hashlib.blake2b(f"{key}|{item}".encode(), digest_size=7).digest(), "big") + 1) / (256 ** 7 + 2)


def hit(p, key, *item): return unit(key, *item) < p
def noise(sd, key, *item): return sd * NORMAL.inv_cdf(unit(key, *item))


def freeze(plan, strategies=()):
    """Everything that could still be tuned: all code, the register, every threshold, and the attackers' final strategies."""
    return sha(["freeze", CODE_HASH, REG.digest, json.dumps(plan, sort_keys=True, default=str), json.dumps(strategies, sort_keys=True, default=str)])


def seed_from(frozen, round_name, value):
    """The test seed. `round_name` is announced together with the freeze hash, BEFORE `value` is published."""
    if not round_name or not value: raise ValueError("a round must be named and its value published")
    return hashlib.sha256(f"{frozen}|{round_name}|{value}".encode()).hexdigest()
