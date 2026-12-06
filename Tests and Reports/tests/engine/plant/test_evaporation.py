"""`ureasim.engine.plant.evaporation`'s step for AC4 PC35's trips 35.1, 35.3 and 35.4 (decision 228).

What this pins
--------------
On the whole plant: the seed raises no trip; both 335P001 stopped lose 35.1 and 35.4 at the tick's
end and the header, LIC-324501 and the UF85 pumps act on them from the next tick; the restart AC4
draws — a pump started, HS-335201A turned so that PIC-335201 opens LV-324501A off its closed limit,
then released — runs to a forward melt flow with every flag healthy; and an exercise saved before
the trips existed loads with them healthy.
"""

from __future__ import annotations

import json

import pytest

from ureasim.control.granulation_trips import HEALTHY_35
from ureasim.data.unit_335 import FFIC_335406_RAT_DES, UF85_DES_KGH
from ureasim.data.operator_commands import TRIP_35_HAND_SWITCHES
from ureasim.engine import snapshot
from ureasim.engine.command import apply_command
from ureasim.engine.packet import build_packet
from ureasim.engine.plant import build_plant
from ureasim.engine.plant.evaporation import TRIPS_35
from ureasim.engine.scheduler import Scheduler


def _run(s: Scheduler, seconds: float) -> None:
    for _ in range(int(round(seconds / 0.1))):
        s.tick()


def _cmd(s: Scheduler, **cmd) -> None:
    assert apply_command(s.plant, cmd).ok


def _packet(s: Scheduler) -> dict:
    return build_packet(s.plant, s.results, s.tears_read, sim_mode="x1", t_wall=0.0)


@pytest.fixture(scope="module")
def stopped():
    """Both 335P001 stopped at the seed, one tick, then one more."""
    s = Scheduler(*build_plant())
    _run(s, 1.0)
    assert s.plant.units[TRIPS_35].actions == HEALTHY_35
    _cmd(s, type="aux_pump_toggle", id="335P001A", on=False)
    _cmd(s, type="aux_pump_toggle", id="335P001B", on=False)
    s.tick()
    first = _packet(s)
    s.tick()
    return s, first, _packet(s)


def test_both_335p001_stopped_lose_35_1_and_35_4_at_the_ticks_end(stopped):
    s, first, _ = stopped
    assert {k: first["trip_latched"][k] for k in ("35_1", "35_4")} == {"35_1": True, "35_4": True}
    assert first["PUMPS"]["335P002A"] == {"on": False, "cmd": True, "mode": "AUTO"}
    assert first["PUMPS"]["335P001A"]["on"] is False


def test_from_the_next_tick_the_header_is_shut_and_drained_and_the_uf85_pumps_stop(stopped):
    s, _, second = stopped
    e3, loops = s.results["324E003"], s.plant.loops["324E003"][0]
    assert (e3.header.lv_a_position_pct, e3.header.forward_kgh, e3.header.p_barg) == (0.0, 0.0, 0.0)
    assert e3.header.hv_pct == pytest.approx(100.0 / 30.0, abs=1e-9)
    # The clamps ramp at SPEED4 (decision 325), one tick so far: LIC-324501 at 100 %/s from 35 %;
    # PIC-335201 at 10 %/s from 100 %, where the tick before the flags dropped drove it on the empty
    # header. LV-324501B's solenoid opens it at once.
    assert loops.level.op == pytest.approx(45.0, abs=1e-9)
    assert loops.header.op == pytest.approx(99.0, abs=1e-9)
    assert e3.lv_b_pct == 100.0 and loops.level.clamped and loops.header.clamped
    assert s.results["335"].delivered_kgh == 0.0 and second["HAND_SWITCHES"]["HS_335201A"] is False


def test_the_restart_through_hs_335201a_runs_to_a_forward_melt_flow():
    """A pump restarted: 35.1 heals but LIC-324501, clamped at 100 %, stays in MAN there, and 35.4
    stays lost on LVSL-324501A with PIC-335201 in MAN at 0 % (ABB PIDCON: MAN returns when the clamp
    drops; decision 325). HS-335201A turned, nothing opens until the operator raises PIC-335201's
    output; 35.4 then heals, HIC-335602 stands at the 100 % AC4 PC35.5.9 wrote to it, and the
    operator closes it, returns PIC-335201 to CAS and LIC-324501 to AUTO, and releases the switch."""
    s = Scheduler(*build_plant())
    _run(s, 1.0)
    _cmd(s, type="aux_pump_toggle", id="335P001A", on=False)
    _cmd(s, type="aux_pump_toggle", id="335P001B", on=False)
    _run(s, 30.0)
    loops = s.plant.loops["324E003"][0]
    assert (loops.level.mode, loops.level.clamped, loops.header.mode) == ("MAN", True, "MAN")
    assert not apply_command(s.plant, dict(type="r323_ctrl_set", id="PIC-335201", mode="MAN",
                                           op=30.0)).ok
    _cmd(s, type="aux_pump_toggle", id="335P001A", on=True)
    _run(s, 10.0)
    t = s.plant.units[TRIPS_35]
    assert (t.flag_35_1.latched, t.flag_35_4.latched, t.p002_held) == (False, True, True)
    assert (loops.level.mode, loops.level.op, loops.header.mode, loops.header.op) == (
        "MAN", 100.0, "MAN", 0.0)
    assert s.results["324E003"].header.forward_kgh == 0.0
    assert s.results["324E003"].header.recycle_kgh > 0.0
    assert not apply_command(s.plant, dict(type="hic335602_set", op=0.0)).ok
    _cmd(s, type="keyswitch_set", id="HS-335201A", on=True)
    _run(s, 10.0)
    assert t.flag_35_4.latched and s.results["324E003"].header.lv_a_position_pct == 0.0
    _cmd(s, type="r323_ctrl_set", id="PIC-335201", mode="MAN", op=40.0)
    _run(s, 20.0)
    assert (t.flag_35_1.latched, t.flag_35_4.latched, t.p002_held) == (False, False, False)
    assert s.plant.operator["HIC-335602"] == 100.0
    _cmd(s, type="hic335602_set", op=0.0)
    _cmd(s, type="r323_ctrl_set", id="PIC-335201", mode="CAS")
    # LIC-324501's set point tracked the drained level in MAN: the operator enters it again.
    _cmd(s, type="r323_ctrl_set", id="LIC-324501", mode="AUTO", sp=54.7)
    _cmd(s, type="keyswitch_set", id="HS-335201A", on=False)
    _run(s, 120.0)
    assert t.actions == HEALTHY_35 and not _packet(s)["trip_latched"]["35_4"]
    assert s.results["324E003"].header.forward_kgh > 0.5 * s.results["324E003"].m_402_kgh > 0.0
    # Trip 35.3 stopped 335P002, so FIC-335405 was clamped and stands in MAN at 0 %, and FFIC-335406's
    # ratio tracked the achieved 0 (AC4 PC35.2.13): no UF85 until the operator returns FIC-335405 to
    # CAS and enters the ratio again, at most RAT H.
    fic, station = s.plant.loops["335"][1].loop, s.plant.loops["335"][0]
    assert (s.results["335"].delivered_kgh, fic.mode, fic.op) == (0.0, "MAN", 0.0)
    assert station.sp == pytest.approx(0.0, abs=1e-12)    # FT-335405's lag decaying toward 0
    _cmd(s, type="r323_ctrl_set", id="FIC-335405", mode="CAS")
    _cmd(s, type="r323_ctrl_set", id="FFIC-335406", mode="AUTO", sp=0.0050)   # decision 327's basis
    _run(s, 120.0)
    assert s.results["335"].delivered_kgh > 0.95 * 0.0050 / FFIC_335406_RAT_DES * UF85_DES_KGH


def test_a_save_made_before_the_trips_loads_with_them_healthy():
    """Decision 228's migration: a save lacking the trips' unit and the four overrides is filled
    from the present model's seed, and the plant then runs with no trip."""
    sch, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    units, operator = doc["state"]["a"]["units"]["$d"], doc["state"]["a"]["operator"]["$d"]
    del units[TRIPS_35]
    for t in TRIP_35_HAND_SWITCHES:
        del operator[f"HS-{t}"]
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    assert back.units[TRIPS_35].actions == HEALTHY_35
    assert all(back.operator[f"HS-{t}"] is False for t in TRIP_35_HAND_SWITCHES)
    s = Scheduler(sch, back)
    _run(s, 1.0)
    assert back.units[TRIPS_35].actions == HEALTHY_35


#: Decision 322: the motive valves' strokes on the engine's 4.0 bar g header and what the
#: separators' loops do 300 s after each step from the seed run 60 s. HIC-329605 holds above its
#: design 69.06 % and loses 324F001's vacuum below about 66 %; HIC-329606 holds above about 76 %
#: of its design 80.16 % and loses 324F003's below, the plant's 40.5 % on its 44.3 % (As-Built
#: §CLXII.3). (Decision 251's steps were 64 / 55 % and 40 / 38 %.) Decision 324: above the design
#: stroke the valve pulls deeper, 324F001 0.330 to 0.326 bar a at 75 % while PIC-324202 opens its
#: bleed (As-Built Part CLXIII); held, it stayed at 0.330 on decision 322's curves.
MOTIVE_STEPS = [
    ("hic9605_set", 75.0, "E001", "PIC_324202", "PT_324202", "deeper"),
    ("hic9605_set", 60.0, "E001", "PIC_324202", "PT_324202", "lost"),
    ("hic9606_set", 76.0, "E003", "PIC_324203", "PT_324203", "held"),
    ("hic9606_set", 68.0, "E003", "PIC_324203", "PT_324203", "lost"),
]


@pytest.mark.parametrize("kind, op, stage, pic, pt, lost", MOTIVE_STEPS,
                         ids=[f"{k}_{o:.0f}" for k, o, *_ in MOTIVE_STEPS])
def test_the_motive_valves_hold_and_lose_the_vacuums_on_their_curves_decision_322(
        kind, op, stage, pic, pt, lost):
    """Decision 322, As-Built §CLXII.3. On the plant, 5 November 2026, HIC-329605 held 324F001's
    vacuum at 64 % and lost it at 55 %, HIC-329606 held 324F003's at 40 % and lost it at 38 %; the
    deduced curves put those losses on the engine's strokes. At the held stroke the bleed takes the
    step and the vacuum stays; at the lost stroke the separator's pressure rises and its PIC closes
    the bleed, and stage 1's loss reaches 323F010 (PT-323204), whose vapour 324E002 condenses beside
    324F001's. Decision 324: opened past its design stroke HIC-329605 pulls 324F001 deeper
    (``lost`` == "deeper"), the bleed opening and 323F010 following."""
    s = Scheduler(*build_plant())
    _run(s, 60.0)
    seed = _packet(s)
    _cmd(s, type=kind, op=op)
    _run(s, 300.0)
    p = _packet(s)
    p0, p1 = seed["EVAP_324"][stage][pt], p["EVAP_324"][stage][pt]
    op0, op1 = seed["EVAP_324"][stage][pic]["op"], p["EVAP_324"][stage][pic]["op"]
    if lost == "lost":
        assert p1 - p0 > 0.015 and op0 - op1 > 4.0
    elif lost == "deeper":
        assert 0.002 <= p0 - p1 <= 0.010 and 0.5 <= op1 - op0 <= 5.0
    else:
        assert abs(p1 - p0) <= 0.003 and abs(op1 - op0) <= 1.5
    if kind == "hic9605_set":
        t0, t1 = seed["RECIRC_323"]["F010"]["P_bara"], p["RECIRC_323"]["F010"]["P_bara"]
        if lost == "lost":
            assert t1 - t0 > 0.003
        elif lost == "deeper":
            # 323F010 follows 324E002 down with 324F001: 0.460 to 0.459 bar a (decision 324).
            assert 0.0 < t0 - t1 <= 0.003
        else:
            assert abs(t1 - t0) <= 0.001
