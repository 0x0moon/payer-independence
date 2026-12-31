"""The parameter register, enforced. Code asks for a number by name; there is no
default. Unknown names, bad types and out-of-range values raise errors."""
import csv, hashlib, os, sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "parameters.csv")
ONE = dict(frac=F, float=float, int=int)
MANY = dict(fracs=F, ints=int, range=float)


class Register:
    def __init__(self, path=PATH):
        with open(path, "rb") as f: raw = f.read()
        self.digest = hashlib.sha256(raw).hexdigest()
        self.rows, self.val, self.used = {}, {}, set()
        for r in csv.DictReader(raw.decode("utf8").splitlines()):
            n = r["name"]
            if n in self.rows: raise ValueError(f"{n} is registered twice")
            self.rows[n] = r; self.val[n] = self._parse(r)

    @staticmethod
    def _parse(r):
        t, v = r["type"], r["value"]
        if t == "text": return v
        xs = [MANY[t](x) for x in v.split(";")] if t in MANY else [ONE[t](v)]
        lo, hi = float(r["low"]), float(r["high"])
        if any(not lo <= x <= hi for x in xs): raise ValueError(f"{r['name']}={v} outside [{lo}, {hi}]")
        if t == "range" and (len(xs) != 2 or xs[0] > xs[1]): raise ValueError(f"{r['name']} is not a range")
        return tuple(xs) if t in MANY else xs[0]

    def __call__(self, name):
        if name not in self.val: raise KeyError(f"{name} is not in parameters.csv")
        self.used.add((name, os.path.basename(sys._getframe(1).f_code.co_filename))); return self.val[name]


P = Register()
