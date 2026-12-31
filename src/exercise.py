"""Run every part of the release once, at the smallest size, so that test_boundaries.py can
see which registered numbers each file really reads."""


def run():
    import tempfile, attacker, beacon, check_maths, falsifiers as FX, power_calc, run_gate_b as RG, seeds, sim
    from predicate import control_shares, multisig_share
    Z = RG.size("exercise"); cal = [RG.cal_world((w, Z, eyes)) for w, eyes in ((0, RG.MAIN), (1, RG.OLD))]; plan, floor = RG.calibrate(cal); boot = RG.calibrate(cal[:1])[0]; world = RG.test_world(("exercise", 0, plan, [boot, plan], Z)); cfg = RG.calibrate(cal, (RG.FULL,))[0][RG.T0][RG.FULL][1]; full = sim.Scored(*cfg)
    attacker.search(full, "ledger, new", ("exercise",), Z.budget, RG.GAIN); [attacker.summary(attacker.play(x, full, ("exercise",), 2, RG.GAIN)) for x in attacker.known("ledger", 1)]
    mod = [RG.in_model((RG.LAG_FAST, cfg, "exercise", Z))]; RG.size("pilot"); RG.size("full"); RG.deployed(cal); RG.duels(); beacon.announcement("0" * 64, 2 * beacon.REG("beacon_genesis"))
    with tempfile.TemporaryDirectory() as tmp: quiet = __import__("contextlib").redirect_stdout(__import__("io").StringIO()); quiet.__enter__(); RG.main(["exercise", tmp]); quiet.__exit__(None, None, None)
    FX.decide({k: [[.1, .2, .3]] * len(v.versus) for k, v in FX.RULES.items()}); FX.f4([[.1, .2]], [.1]); FX.f5([.1, .2]); FX.f8([0., .1])
    for s in sim.HONEST + sim.ATTACKS + sim.STRESS: sim.planted("exercise", s, (s,), 4)
    W = sim.World("veto", 0); [W.add("x", dict(sim.BASE, stake=sim.F(3, 5), veto=True), (i,)) for i in range(300)]
    control_shares({"a": {"k": sim.F(3, 5)}}, "k"); multisig_share(1, 2); power_calc.main(quiet=True); check_maths.touch()
