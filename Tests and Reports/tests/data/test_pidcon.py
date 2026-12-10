"""`ureasim.data.pidcon`: the loops the engine runs as the plant DCS's PIDCON (decision 325 and its class).

What this pins
--------------
Every listed tag is a `ProcessLoop` on the engine's plant and runs there as PIDCON with its block's ramps,
read on its AC4 page; every other loop keeps V1's ``_ctrl_ipd``; and a unit built alone, as every harness
builds it, keeps V1's loop.
"""

from __future__ import annotations

from ureasim.control.process_loop import ProcessLoop
from ureasim.data.pidcon import PIDCON_LOOPS
from ureasim.engine.command import faceplates
from ureasim.engine.plant import build_plant
from ureasim.units.evaporation.second_evaporator_loops import lic_324501


def test_the_listed_loops_run_as_pidcon_on_the_plant_and_no_other():
    """Decision 325's eleven, session 155's 24 (As-Built Part CLXVII) and SIC-323901 / 902 (decision 329)."""
    loops = faceplates(build_plant()[1])
    assert len(PIDCON_LOOPS) == 37
    for tag, cfg in PIDCON_LOOPS.items():
        loop = loops[tag]
        assert loop.pidcon and (loop.speed1, loop.speed2, loop.speed4) == (cfg.speed1, cfg.speed2,
                                                                          cfg.speed4)
    others = [t for t, l in loops.items() if isinstance(l, ProcessLoop) and t not in PIDCON_LOOPS]
    assert others and not any(loops[t].pidcon for t in others)


def test_the_ac4_ramps_as_printed():
    """AC4 pages 249 and 252: LIC-324501 SPEED1 / SPEED4 100; PIC-335201 SPEED1, 2 and 4 10."""
    assert (PIDCON_LOOPS["LIC-324501"].speed1, PIDCON_LOOPS["LIC-324501"].speed4) == (100.0, 100.0)
    p = PIDCON_LOOPS["PIC-335201"]
    assert (p.speed1, p.speed2, p.speed4) == (10.0, 10.0, 10.0)


def test_session_155s_ramps_as_printed():
    """AC4 pages 34, 78, 80, 146, 161, 160 and 124, read on the images (session 155)."""
    printed = {"PIC-322201": (28.0, 28.0), "PIC-323203": (5.0, 5.0), "FIC-323402": (3.3, 3.3),
               "TIC-323012": (160.0, 160.0), "TIC-328002": (200.0, 200.0)}
    for tag, (s1, s4) in printed.items():
        assert (PIDCON_LOOPS[tag].speed1, PIDCON_LOOPS[tag].speed4) == (s1, s4)
    for tag in ("PIC-329202", "PIC-329208"):
        c = PIDCON_LOOPS[tag]
        assert c.speed2 == c.speed1 == c.speed4


def test_a_unit_built_alone_keeps_v1s_loop():
    assert lic_324501().pidcon is False


def test_the_three_masters_balance_to_their_slaves_out_of_cascade():
    """Decision 326 (B-160): with PIC-329212, PIC-329203, FIC-324401 and, since session 155,
    PIC-329208 and PIC-329202 in MAN, TIC-324002, TIC-324001, LIC-323507, TIC-323012 and TIC-323007
    stand in BAL at their slave's working set point; back in CAS, the
    slaves' set points take up where they stood."""
    from ureasim.engine.scheduler import Scheduler
    sched = Scheduler(*build_plant())
    loops = faceplates(sched.plant)
    pairs = [("TIC-324002", "PIC-329212"), ("TIC-324001", "PIC-329203"), ("LIC-323507", "FIC-324401"),
             ("TIC-323012", "PIC-329208"), ("TIC-323007", "PIC-329202")]
    for _, slave in pairs:
        loops[slave].set_mode("MAN")
    for _ in range(50):
        sched.tick()
    for master, slave in pairs:
        assert loops[master].mode == "AUTO" and loops[master].mode1 == "BAL"
        assert abs(loops[master].op - loops[slave].wsp) < 1e-6 * max(1.0, abs(loops[slave].wsp))
    before = {s: loops[s].wsp for _, s in pairs}
    for _, slave in pairs:
        loops[slave].set_mode("CAS")
    sched.tick()
    for _, slave in pairs:
        assert abs(loops[slave].sp - before[slave]) < 1e-3 * max(1.0, abs(before[slave]))


def test_ac4s_external_output_limits_bind_on_the_plant_only():
    """B-164, decision 329: PIC-323202B 5-100 % (p. 89), LIC-328501 0-70 % (p. 119), FIC-328404
    0-75 % (p. 115); a unit built alone keeps 0-100 %. Each design output lies inside its limits."""
    from ureasim.data.pidcon import EXTERNAL_OUTPUT_LIMITS
    loops = faceplates(build_plant()[1])
    assert dict(EXTERNAL_OUTPUT_LIMITS) == {"PIC-323202": (5.0, 100.0), "LIC-328501": (0.0, 70.0),
                                            "FIC-328404": (0.0, 75.0)}
    for tag, (lo, hi) in EXTERNAL_OUTPUT_LIMITS.items():
        loop = loops[tag]
        assert (loop.op_lo, loop.op_hi) == (lo, hi) and lo <= loop.op <= hi
        loop.set_op(hi + 10.0)
        assert loop.op == hi
