"""`ureasim.data.pidcon`: the eleven loops the engine runs as the plant DCS's PIDCON (decision 325).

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


def test_the_eleven_loops_run_as_pidcon_on_the_plant_and_no_other():
    loops = faceplates(build_plant()[1])
    assert len(PIDCON_LOOPS) == 11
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


def test_a_unit_built_alone_keeps_v1s_loop():
    assert lic_324501().pidcon is False


def test_the_three_masters_balance_to_their_slaves_out_of_cascade():
    """Decision 326 (B-160): with PIC-329212, PIC-329203 and FIC-324401 in MAN, TIC-324002,
    TIC-324001 and LIC-323507 stand in BAL at their slave's working set point; back in CAS, the
    slaves' set points take up where they stood."""
    from ureasim.engine.scheduler import Scheduler
    sched = Scheduler(*build_plant())
    loops = faceplates(sched.plant)
    pairs = [("TIC-324002", "PIC-329212"), ("TIC-324001", "PIC-329203"), ("LIC-323507", "FIC-324401")]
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
