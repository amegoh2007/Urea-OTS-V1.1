"""`ureasim.control.process_loop.ProcessLoop` on a bad measurement and its recovery (handoff B-130).

What this pins
--------------
A bad PV freezes the loop's output and leaves its mode, as V1's ``_ctrl_ipd`` does. On the first good
sample after it V1 resumes on the PV history of before the outage, so its proportional term steps the
output by Kc times the PV's whole move through the outage. Decided 2026-11-11 (decision 186): the history
through a bad PV is unknown, and the first good sample reseeds it, so the loop acts on its integral alone
on that tick. ``ProcessLoop.reseed_after_bad = False`` is V1's side, which the equivalence harness keeps
(`tests/equivalence/test_process_loop_equivalence.py`). Without a bad PV the two are the same to the bit.
"""

from __future__ import annotations

import math

import pytest

from ureasim.control.process_loop import ProcessLoop

DT = 0.1


def _loop() -> ProcessLoop:
    """A reverse-acting pressure loop at its seed, PV on its set point."""
    return ProcessLoop(tag="PIC-TEST", Kc=2.0, Ti=60.0, Td=-1.0, act=1.0, op=50.0, sp=10.0,
                       pv=10.0, pv1=10.0, pv2=10.0, sp_lo=0.0, sp_hi=200.0)


def _outage(loop: ProcessLoop) -> list:
    """Five good ticks on the set point, fifty bad, then the PV back 2 bar above it."""
    ops = [loop.step(10.0, DT) for _ in range(5)]
    ops += [loop.step(math.nan, DT) for _ in range(50)]
    ops.append(loop.step(12.0, DT))
    return ops


def test_the_first_good_sample_reseeds_the_history_and_v1_kicks(monkeypatch):
    ours = _loop()
    ops = _outage(ours)
    assert ops[:55] == [50.0] * 55                      # frozen through the outage, both sides
    integral = 2.0 * (DT / 60.0) * (10.0 - 12.0)
    assert ops[-1] == pytest.approx(50.0 + integral, abs=1e-12)
    assert (ours.pv1, ours.pv2, ours.mode) == (12.0, 12.0, "AUTO")
    monkeypatch.setattr(ProcessLoop, "reseed_after_bad", False)
    v1 = _loop()
    ops = _outage(v1)
    assert ops[-1] == pytest.approx(50.0 + 2.0 * (-(12.0 - 10.0)) + integral, abs=1e-12)
    assert (v1.pv1, v1.pv2) == (12.0, 10.0)


def test_through_an_outage_the_history_is_unknown():
    loop = _loop()
    loop.step(10.0, DT)
    loop.step(math.nan, DT)
    assert math.isnan(loop.pv1) and math.isnan(loop.pv2) and loop.pv == 10.0


def test_without_a_bad_pv_the_two_sides_are_the_same_to_the_bit(monkeypatch):
    trace = [10.0 + 0.3 * math.sin(0.05 * k) for k in range(400)]
    ours = _loop()
    a = [ours.step(pv, DT) for pv in trace]
    monkeypatch.setattr(ProcessLoop, "reseed_after_bad", False)
    v1 = _loop()
    assert [v1.step(pv, DT) for pv in trace] == a


def test_a_clamp_holds_the_output_in_any_mode_and_the_loop_resumes_from_it():
    """AC4's CLAMP (decision 228, PC35's LIC-324501 at 100 %): the output stands on the clamp
    reference in AUTO and in MAN, the PV history stays current, and released the loop acts from the
    reference on that history: no proportional kick, one integral step."""
    loop = _loop()
    for mode in ("AUTO", "MAN"):
        loop.set_mode(mode)
        assert loop.step(12.0, DT, hold=100.0) == 100.0 == loop.op
    assert (loop.pv, loop.pv1, loop.pv2) == (12.0, 12.0, 12.0)
    loop.set_mode("AUTO")
    assert loop.step(12.0, DT) == pytest.approx(100.0 + 2.0 * DT / 60.0 * (10.0 - 12.0), abs=1e-12)


# ======================================================================================
# The plant DCS's PIDCON (decision 325; `data.pidcon`)
# ======================================================================================

def _pidcon(**kw) -> ProcessLoop:
    loop = _loop()
    loop.pidcon = True
    for k, v in kw.items():
        setattr(loop, k, v)
    return loop


def test_with_the_set_point_held_pidcon_is_v1_to_the_bit():
    """The PI part on the deviation adds the working set point's move, zero while it stands, so a
    held set point gives V1's ``_ctrl_ipd`` sample for sample (the design pin's condition)."""
    trace = [10.0 + 0.3 * math.sin(0.05 * k) for k in range(400)]
    v1, ours = _loop(), _pidcon()
    assert [ours.step(pv, DT) for pv in trace] == [v1.step(pv, DT) for pv in trace]


def test_a_set_point_step_kicks_the_output_by_the_gain_times_the_step():
    """ABB PIDCON Fig. 2-14: P acts on the deviation, so a 1 bar step moves a 2 %/bar loop 2 % at
    once (plus its integral step), where V1's I-PD moves it by the integral step alone."""
    v1, ours = _loop(), _pidcon()
    for loop in (v1, ours):
        loop.step(10.0, DT)
        loop.set_sp(11.0)
    i_step = 2.0 * DT / 60.0 * 1.0
    assert v1.step(10.0, DT) == pytest.approx(50.0 + i_step, abs=1e-12)
    assert ours.step(10.0, DT) == pytest.approx(50.0 + 2.0 * 1.0 + i_step, abs=1e-12)


def test_speed1_ramps_the_working_set_point():
    ours = _pidcon(speed1=0.5)
    ours.step(10.0, DT)
    ours.set_sp(11.0)
    ours.step(10.0, DT)
    assert ours.wsp == pytest.approx(10.05, abs=1e-12)


def test_in_man_the_set_point_tracks_the_pv_and_auto_takes_it_bumplessly():
    ours = _pidcon()
    ours.set_mode("MAN")
    ours.step(12.5, DT)
    assert ours.sp == 12.5 == ours.wsp
    ours.set_mode("AUTO")
    assert ours.step(12.5, DT) == 50.0


def test_entering_cas_the_working_set_point_starts_at_the_pv_and_ramps_at_speed2():
    ours = _pidcon(speed2=1.0)
    ours.step(10.0, DT)
    ours.set_mode("CAS")
    ours.step(10.0, DT, cas_sp=14.0)
    assert ours.sp == 14.0 and ours.wsp == pytest.approx(10.1, abs=1e-12)


def test_a_clamp_ramps_at_speed4_and_leaves_the_loop_in_man():
    """ABB PIDCON p. 29: the output is forced to the clamp value on a ramp, the mode is MAN CL, and
    MAN returns when the clamp drops; the output stays at the clamp value."""
    ours = _pidcon(speed4=10.0)
    assert ours.step(10.0, DT, hold=100.0) == pytest.approx(51.0, abs=1e-12)
    assert (ours.mode, ours.clamped) == ("MAN", True)
    for _ in range(60):
        ours.step(10.0, DT, hold=100.0)
    assert ours.op == 100.0
    assert ours.step(9.0, DT) == 100.0 and (ours.mode, ours.clamped) == ("MAN", False)


def test_a_bad_pv_puts_pidcon_in_man():
    ours = _pidcon()
    ours.step(math.nan, DT)
    assert ours.mode == "MAN" and ours.op == 50.0


# PIDCON's BAL mode: a cascade master balanced to its slave (decision 326)

def test_off_pidcon_balance_is_ignored_and_balout_is_none():
    """V1's loop, as every unit harness builds it, integrates whatever its slave does."""
    a, b = _loop(), _loop()
    for k in range(50):
        assert a.step(10.0 + 0.01 * k, DT) == b.step(10.0 + 0.01 * k, DT, balance=99.0)
    assert _loop().balance_out() is None


def test_balout_is_the_working_set_point_out_of_cascade_and_none_in_it():
    slave = _pidcon(mode="CAS")
    slave.step(10.0, DT, cas_sp=10.0)
    assert slave.balance_out() is None
    slave.mode = "MAN"
    slave.step(11.0, DT)
    assert slave.balance_out() == slave.wsp == 11.0


def test_in_bal_the_output_follows_balref_and_the_set_point_tracks_the_pv():
    master = _pidcon(mode="AUTO")
    for _ in range(100):
        op = master.step(12.0, DT, balance=37.5)
    assert op == 37.5 and master.sp == master.wsp == 12.0 and master.mode == "AUTO"


def test_the_return_from_bal_is_bumpless():
    """The PV standing, the first tick after BAL leaves the output where BAL put it."""
    master = _pidcon(mode="AUTO")
    for _ in range(20):
        master.step(12.0, DT, balance=37.5)
    assert master.step(12.0, DT) == 37.5


def test_an_integral_block_leaves_the_proportional_part_alone():
    """B-164, decision 329: EINTBLK blocks and clears the integral, so the output is act Kc (SP - PV)
    clamped; it is off by default and then every step is as before."""
    from ureasim.control.process_loop import ProcessLoop
    for pidcon in (False, True):
        loop = ProcessLoop(tag="X", Kc=2.0, Ti=10.0, Td=0.0, act=-1.0, op=50.0, sp=40.0, pv=40.0,
                           pv1=40.0, pv2=40.0, pidcon=pidcon)
        loop.int_blocked = True
        assert loop.step(43.0, 0.1) == 6.0
        assert loop.step(30.0, 0.1) == 0.0
        loop.int_blocked = False
        before = loop.op
        assert loop.step(45.0, 0.1) > before + 2.0 * 15.0   # P on the move, then the integral
