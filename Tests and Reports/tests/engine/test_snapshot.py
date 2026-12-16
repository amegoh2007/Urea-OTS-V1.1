"""Exercise snapshots — `ureasim.engine.snapshot`.

The one property that matters: a plant restored from a snapshot runs, tick for tick, to the bit,
what the saved plant would have run. Pinned here on the assembled plant mid-transient, through
the JSON text and through a file, with the letdown's cache cleared so no hidden memory carries
the answer; then the refusals: a foreign class, a damaged document, a different model, a
reference to an object the save does not hold. A save made before a piece of the model was removed
still loads, its retired state dropped (`data.retired_state`), and so does every shipped exercise; a
save made before the melt header was computed loads, its added state filled from the present model
and its boundary header handed to the computed one (decision 226), LV-324501A opening at the stroke
that passes the save's drain on the header it restores (decision 238).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ureasim.data import unit_335 as u335
from ureasim.data.faceplates import P002_DELIVERY_TAG
from ureasim.data.unit_328d003 import M744_DES_KGH
from ureasim.engine import snapshot
from ureasim.engine.historian import flatten
from ureasim.engine.plant import build_plant
from ureasim.engine.scheduler import Scheduler
from ureasim.thermo import condensing_letdown


def _disturbed(ticks: int):
    """The plant, HV-322605 throttled and 329P006A stopped, ``ticks`` into the transient."""
    sch, plant = build_plant()
    s = Scheduler(sch, plant)
    plant.operator["HIC-322605"] = 45.0
    plant.loops["322E003"][0].p329p006a = False
    for _ in range(ticks):
        s.tick()
    return sch, s


def _run(sch, plant, ticks: int) -> list:
    s = Scheduler(sch, plant)
    return [flatten(s.tick().results) for _ in range(ticks)]


def test_a_restored_plant_replays_to_the_bit(tmp_path):
    """Saved 30 s into a transient, the plant and its restored copy then run 30 s more: every
    published value equal on every tick, through the text and through a file."""
    sch, s = _disturbed(300)
    text = snapshot.dumps(s.plant, note="HV-322605 45 %, tempered water lost")
    path = tmp_path / "exercise.json"
    snapshot.save(s.plant, str(path))
    original = _run(sch, s.plant, 300)
    for restored in (snapshot.loads(text, build_plant()[1]),
                     snapshot.load(str(path), build_plant()[1])):
        condensing_letdown._CACHE.clear()
        assert restored.clock.tick == 300
        assert _run(sch, restored, 300) == original


def test_shared_objects_stay_shared_and_values_exact():
    """An object reached twice comes back once; tuples, mapping proxies, non-text keys and
    non-finite floats come back as themselves."""
    _, plant = build_plant()
    plant.boundary["probe"] = {"inf": float("inf"), "t": (1.0, 2.5), (1, 2): "k"}
    plant.boundary["same"] = plant.boundary["probe"]
    back = snapshot.loads(snapshot.dumps(plant))
    assert back.boundary["same"] is back.boundary["probe"]
    assert back.boundary["probe"] == {"inf": float("inf"), "t": (1.0, 2.5), (1, 2): "k"}
    assert type(back.tears.inert_706_kmolh) is type(plant.tears.inert_706_kmolh)
    assert back.units["322R001"].t_nodes_c == plant.units["322R001"].t_nodes_c


def test_a_foreign_object_is_refused_on_save():
    _, plant = build_plant()
    plant.boundary["bad"] = object()
    with pytest.raises(snapshot.SnapshotError, match="cannot be saved"):
        snapshot.dumps(plant)


def test_a_save_that_fails_leaves_the_exercise_that_was_there(tmp_path):
    """The file was opened, and so emptied, before the plant was encoded: a refused save
    destroyed the exercise it was to replace."""
    path = tmp_path / "exercise.json"
    _, plant = build_plant()
    snapshot.save(plant, str(path))
    before = path.read_bytes()
    plant.boundary["bad"] = object()
    with pytest.raises(snapshot.SnapshotError):
        snapshot.save(plant, str(path))
    assert path.read_bytes() == before and [p.name for p in tmp_path.iterdir()] == ["exercise.json"]


def test_a_damaged_or_foreign_document_is_refused():
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    with pytest.raises(snapshot.SnapshotError, match="not a snapshot"):
        snapshot.loads("{not json")
    with pytest.raises(snapshot.SnapshotError, match="version"):
        snapshot.loads(json.dumps({**doc, "version": 99}))
    doc["state"]["a"]["clock"] = {"$o": "os:system", "$id": 999999, "a": {}}
    with pytest.raises(snapshot.SnapshotError, match="not a ureasim class"):
        snapshot.loads(json.dumps(doc))


def test_a_snapshot_from_a_different_model_is_refused_with_the_difference():
    """A unit the present model lacks, or an attribute renamed, names the first difference."""
    _, plant = build_plant()
    del plant.units["322E003"]
    with pytest.raises(snapshot.SnapshotError, match=r"plant\.units"):
        snapshot.loads(snapshot.dumps(plant), build_plant()[1])
    _, plant = build_plant()
    lp = plant.units["PT-329201"]
    object.__setattr__(lp, "p_old_bara", lp.p_syn_bara)
    with pytest.raises(snapshot.SnapshotError, match="PT-329201"):
        snapshot.loads(snapshot.dumps(plant), build_plant()[1])


#: The shipped exercises, the intro's LOAD list's fixed half (decision 171).
SCENARIOS = Path(__file__).resolve().parents[3] / "scenarios"
#: A shipped exercise's first tick against the header it adopts [bar]: the header solve's own
#: convergence; measured within 9.7e-11 on all six (As-Built §CXXVI.7). Since decision 325 PIC-335201
#: answers the first tick's move of E1 by its gain (PI on the deviation): 3.9e-8 at most on the six.
PASSING_TICK1_BAR = 1e-7

#: The class path a snapshot names for the synthesis trips.
SYNTHESIS_TRIPS = "ureasim.engine.plant.synthesis_loop:SynthesisTrips"


def _objects(data, out):
    """Every tagged object in an encoded state, by its class path."""
    if isinstance(data, dict):
        if "$o" in data:
            out.setdefault(data["$o"], []).append(data)
        for v in data.values():
            _objects(v, out)
    elif isinstance(data, list):
        for v in data:
            _objects(v, out)
    return out


def _ids(data):
    """Every ``$id`` in an encoded state."""
    if isinstance(data, dict):
        own = [data["$id"]] if "$id" in data else []
        return own + [i for v in data.values() for i in _ids(v)]
    if isinstance(data, list):
        return [i for v in data for i in _ids(v)]
    return []


def test_a_save_holding_trip_22_2_loads_without_it():
    """Decision 189: a save made while the model had trip 22.2 — latched, as a save taken over the
    loop's old high-high would hold it — loads, the record dropped, the trips' shape the model's."""
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    (trips,) = _objects(doc["state"], {})[SYNTHESIS_TRIPS]
    trips["a"]["i_22_2"] = {"$o": "ureasim.control.interlocks:BandedInterlock",
                            "$id": max(_ids(doc["state"])) + 1,
                            "a": {"live": True, "latched": True, "trip_at": 155.0,
                                  "reset_below": 148.0}}
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    syn = back.units["SYN-TRIPS"]
    assert not hasattr(syn, "i_22_2") and set(syn.latched) == {"21_2", "21_8", "21_10"}


#: The class paths a snapshot names for stage 2 and its loops.
SECOND_EVAPORATOR = "ureasim.units.evaporation.second_evaporator:SecondEvaporator"
SECOND_EVAPORATOR_LOOPS = "ureasim.units.evaporation.second_evaporator:SecondEvaporatorLoops"
MELT_HEADER = "ureasim.units.finishing.melt_header:MeltHeader"


def _before_the_header(plant, stroke=75.0, p_barg=3.6):
    """``plant``'s save as the model before decision 224 wrote it: no header valves, HIC-335602,
    header state or PIC-335201; the header a boundary value; LIC-324501's output LV-324501's
    stroke."""
    doc = json.loads(snapshot.dumps(plant))
    state = doc["state"]
    operator = state["a"]["operator"]["$d"]
    for key in ("GRANULATION-HEADERS", "HIC-335602"):
        del operator[key]
    state["a"]["boundary"]["$d"]["PIC-335201.barg"] = p_barg
    objects = _objects(state, {})
    (unit,) = objects[SECOND_EVAPORATOR]
    for key in ("ac4_header", "header"):
        del unit["a"][key]
    (loops,) = objects[SECOND_EVAPORATOR_LOOPS]
    del loops["a"]["header"]
    loops["a"]["level"]["a"]["op"] = stroke
    return json.dumps(doc)


def test_a_save_made_before_the_melt_header_loads_on_the_computed_one():
    """Decision 226: the save's load, its drain on V1's selector at the save's 75 % stroke, 98.65 %
    of PFD 402, brings ten valves online, whose header passing it stands at 3.406 bar g,
    PIC-335201's history on it; LIC-324501's output is the 30.31 % whose E1 is that header;
    HIC-335602 takes its seed and the boundary header is gone. Decision 238: PIC-335201's output and
    LV-324501A's position stand at the 78.21 % that passes the load at that header (the save's 75 %
    before it), and the header holds on the first tick; the plant then runs."""
    _, plant = build_plant()
    back = snapshot.loads(_before_the_header(plant), build_plant()[1])
    loops, unit = back.loops["324E003"][0], back.units["324E003"]
    p = pytest.approx(3.4063, abs=1e-4)
    assert loops.header.op == pytest.approx(78.2055, abs=1e-4)
    assert loops.level.op == pytest.approx(30.3138, abs=1e-4)
    assert unit.header.lv_a_position_pct == loops.header.op
    assert (loops.header.pv, loops.header.pv1, loops.header.pv2, unit.header.p_barg) == (p, p, p, p)
    assert loops.header.sp == p and unit.ac4_header is True and loops.header.mode == "CAS"
    assert (back.operator["GRANULATION-HEADERS"], back.operator["HIC-335602"]) == (10, 0.0)
    assert "PIC-335201.barg" not in back.boundary
    adopted = unit.header.p_barg
    sch, _ = build_plant()
    s = Scheduler(sch, back)
    assert s.tick().results["324E003"].header.p_barg == pytest.approx(adopted, abs=1e-9)
    for _ in range(9):
        s.tick()


def _before_the_positioner(plant, op=77.0, mode=None, pumps=True):
    """``plant``'s save as decision 224's model wrote it: PIC-335201's output ``op``, no position."""
    doc = json.loads(snapshot.dumps(plant))
    doc["state"]["a"]["operator"]["$d"]["335P001"] = pumps
    objects = _objects(doc["state"], {})
    (header,) = objects[MELT_HEADER]
    del header["a"]["lv_a_position_pct"]
    (loops,) = objects[SECOND_EVAPORATOR_LOOPS]
    loops["a"]["header"]["a"]["op"] = op
    if mode is not None:
        loops["a"]["header"]["a"]["mode"] = mode
    return json.dumps(doc)


def test_a_save_made_before_the_positioner_opens_the_valve_on_the_headers_drain():
    """Decisions 236 and 238: a save made on decision 224's header holds PIC-335201's output, here
    77 %, and no position for LV-324501A, and is refused as it stands; on load PIC-335201's output
    and the position stand at the stroke that passes what the ten valves take at the saved 3.5 bar g,
    the design's 79.09 % to the bit, and the header holds on the first tick (before decision 238 the
    valve stood on the save's 77 %)."""
    _, plant = build_plant()
    text = _before_the_positioner(plant)
    with pytest.raises(snapshot.SnapshotError):
        snapshot.check_compatible(snapshot.decode_state(json.loads(text)["state"]), build_plant()[1])
    back = snapshot.loads(text, build_plant()[1])
    assert (back.units["324E003"].header.lv_a_position_pct, back.loops["324E003"][0].header.op) == (
        u335.LV_324501A_HEADER_OP_DES_PCT, u335.LV_324501A_HEADER_OP_DES_PCT)
    sch, _ = build_plant()
    s = Scheduler(sch, back)
    assert s.tick().results["324E003"].header.p_barg == pytest.approx(3.5, abs=1e-9)
    for _ in range(9):
        s.tick()


def test_a_save_made_before_the_positioner_in_man_keeps_its_output():
    """Decision 238: PIC-335201 in MAN in the save, its 77 % the operator's: LV-324501A stands on it
    as saved, PIC-335201 still in MAN."""
    _, plant = build_plant()
    back = snapshot.loads(_before_the_positioner(plant, mode="MAN"), build_plant()[1])
    loops = back.loops["324E003"][0]
    assert back.units["324E003"].header.lv_a_position_pct == 77.0 == loops.header.op
    assert loops.header.mode == "MAN"


def test_a_save_made_before_the_positioner_with_both_pumps_stopped_keeps_its_output():
    """Decision 238: 335P001A and B both stopped in the save, PIC-335201's 77 % the loop's own, not a
    drain: LV-324501A stands on it as saved."""
    _, plant = build_plant()
    back = snapshot.loads(_before_the_positioner(plant, pumps=False), build_plant()[1])
    assert back.operator["335P001"] is False
    assert back.units["324E003"].header.lv_a_position_pct == 77.0 == back.loops["324E003"][0].header.op


def test_a_save_made_while_lv_324501a_travels_keeps_its_position_and_replays():
    """Decision 236: saved 0.5 s after an eleventh header valve came online, LV-324501A stands
    1.31 % behind PIC-335201's output (1.3097 since decision 325's PI on the deviation); restored, the position and the output come back as saved,
    and the header then replays the saved plant's to the bit."""
    sch, plant = build_plant()
    s = Scheduler(sch, plant)
    s.tick()
    plant.operator["GRANULATION-HEADERS"] = 11
    for _ in range(5):
        s.tick()
    saved = (plant.units["324E003"].header.lv_a_position_pct, plant.loops["324E003"][0].header.op)
    assert saved[1] - saved[0] == pytest.approx(1.3097, abs=1e-4)
    back = snapshot.loads(snapshot.dumps(plant), build_plant()[1])
    assert (back.units["324E003"].header.lv_a_position_pct,
            back.loops["324E003"][0].header.op) == saved
    runs = []
    for p in (plant, back):
        condensing_letdown._CACHE.clear()
        sc = Scheduler(sch, p)
        runs.append([vars(sc.tick().results["324E003"].header).copy() for _ in range(100)])
    assert runs[0] == runs[1]


def test_a_restored_exercise_stops_on_the_limit_the_model_holds_now(monkeypatch):
    """Decision 217: the four AC4 low-level stops read their L2 from `data.low_level_stops` on every
    tick, so a save carries each stop's switch, not its stand-in. Restored after the limit changes
    (here LT-328501's raised to 99 %, above the drum's design level), 328P002 stops on the new
    limit on the first tick; the others, at their stand-in, run on."""
    from ureasim.units.desorption import reflux_drum
    sch, plant = build_plant()
    text = snapshot.dumps(plant)
    monkeypatch.setattr(reflux_drum, "L2_PCT", {"LT-328501": 99.0})
    back = snapshot.loads(text, build_plant()[1])
    Scheduler(sch, back).tick()
    assert back.units["328D001"].p002_stopped
    assert not (back.units["328C002"].p006_stopped or back.units["328C004"].p007_stopped
                or back.units["324E003"].p001_stopped)


def test_a_reference_to_an_object_the_save_does_not_hold_is_refused():
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    doc["state"]["a"]["clock"] = {"$r": 999999}
    with pytest.raises(snapshot.SnapshotError, match="refers to object 999999"):
        snapshot.loads(json.dumps(doc))


@pytest.mark.parametrize("path", sorted(SCENARIOS.glob("*.json")), ids=lambda p: p.stem)
def test_every_shipped_exercise_loads_and_holds_no_retired_state(path):
    """The six shipped exercises carry no trip 22.2 record (cut from them on 2026-11-12) and load on
    the present model. Saved before decision 212, five lack 322P002's field-set delivery and load it
    from the seed, the PFD's 744; load105_conversion, re-saved by decision 323 (its motive strokes
    opened, handoff A-64), carries it at that seed value. Saved before decision 228, each lacks PC35's
    trips or holds them healthy, and loads them healthy."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    (trips,) = _objects(doc["state"], {})[SYNTHESIS_TRIPS]
    assert "i_22_2" not in trips["a"]
    assert (P002_DELIVERY_TAG in path.read_text(encoding="utf-8")) is (path.stem == "load105_conversion")
    back = snapshot.load(str(path), build_plant()[1])
    assert set(back.units["SYN-TRIPS"].latched) == {"21_2", "21_8", "21_10"}
    assert back.operator[P002_DELIVERY_TAG] == M744_DES_KGH
    assert back.units["335-TRIPS"].actions.p002_permit and not back.operator["HS-335201A"]


@pytest.mark.parametrize("path", sorted(SCENARIOS.glob("*.json")), ids=lambda p: p.stem)
def test_every_shipped_exercise_runs_trip_21_2_on_the_sheets_timers(path):
    """Decisions 229 and 231: a save carries its timers, so the six shipped exercises were moved onto
    PC21's 5:0, 15:0 and 5:0 with the seed, and 21.2's three onto TOFF (decision 249); each restores
    them settled and holds the flags on its first tick (321P002B runs, so its run timer is settled;
    321P002A is stopped, its count at 0)."""
    from ureasim.control.interlocks import OffDelayTimer
    from ureasim.data.unit_322_loop import (TRIP_21_2_P001_TD_S, TRIP_21_2_PUMPS_TD_S,
                                            TRIP_21_8_RUN_TD_S)
    back = snapshot.load(str(path), build_plant()[1])
    u = back.units["SYN-TRIPS"].unit21
    assert (TRIP_21_2_PUMPS_TD_S, TRIP_21_2_P001_TD_S, TRIP_21_8_RUN_TD_S) == (300.0, 900.0, 300.0)
    seed = build_plant()[1].units["SYN-TRIPS"].unit21
    assert ((seed.td_pumps_s, seed.t_pumps.td_s, seed.td_p001_s, seed.t_p001.td_s, seed.td_run_s,
             seed.t_run_a.td_s, seed.t_run_b.td_s) == (300.0, 300.0, 900.0, 900.0, 300.0, 300.0, 300.0))
    assert ((u.td_pumps_s, u.t_pumps.td_s, u.t_pumps.remaining_s, u.td_p001_s, u.t_p001.td_s,
             u.t_p001.remaining_s) == (300.0,) * 3 + (900.0,) * 3)
    assert all(isinstance(t, OffDelayTimer) for t in (u.t_pumps, u.t_p001, u.t_fy))
    assert ((u.td_run_s, u.t_run_a.td_s, u.t_run_a.elapsed_s, u.t_run_b.td_s, u.t_run_b.elapsed_s)
            == (300.0, 300.0, 0.0, 300.0, 300.0))
    Scheduler(build_plant()[0], back).tick()
    assert not any(back.units["SYN-TRIPS"].latched.values())


@pytest.mark.parametrize("path", sorted(SCENARIOS.glob("*.json")), ids=lambda p: p.stem)
def test_every_shipped_exercise_opens_on_the_header_it_restores(path):
    """Decision 238: each shipped exercise, saved before decision 224, opens LV-324501A at the stroke
    that passes its drain at the header it adopts, and the first tick's header stands on that header
    (decision 226's kept stroke dipped it 0.10 to 0.45 bar, As-Built §CXXVI.4)."""
    back = snapshot.load(str(path), build_plant()[1])
    adopted = back.units["324E003"].header.p_barg
    sch, _ = build_plant()
    s = Scheduler(sch, back)
    assert s.tick().results["324E003"].header.p_barg == pytest.approx(adopted, abs=PASSING_TICK1_BAR)


def test_a_save_made_on_v1s_lt_323503_reading_restates_lic_323503_between_the_taps():
    """Decision 233: a save made before LI-323503 read between its taps lacks 323E011's ``taps`` and
    holds LIC-323503 on V1's reading, its set point 50 % and its last PV 40 %. On load the unit reads
    between the taps and each is restated as the tap reading of the holdup it stood for: the set point
    the design holdup's 26.77 %, the PV 0.8 of it; the first tick from the design holdup moves
    nothing."""
    from ureasim.data.unit_323e011 import D011_M_DES_KG, LT_323503_DES_PCT, lt_323503_pct
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (unit,) = objects["ureasim.units.recirc.flash_condenser:FlashCondenser"]
    del unit["a"]["taps"]
    (lic,) = [o for o in objects["ureasim.control.process_loop:ProcessLoop"]
              if o["a"]["tag"] == "LIC-323503"]
    lic["a"].update(sp=50.0, pv=40.0, pv1=50.0, pv2=50.0)
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    loop = back.loops["323E011"][1]
    assert back.units["323E011"].taps is True
    assert (loop.sp, loop.pv1, loop.pv2) == (LT_323503_DES_PCT,) * 3
    assert loop.pv == lt_323503_pct(0.8 * D011_M_DES_KG)
    loop.pv = loop.sp
    op = loop.op
    Scheduler(build_plant()[0], back).tick()
    assert loop.op == op


def test_a_save_made_on_v1s_lt_323501_reading_restates_lic_323501_between_the_taps():
    """Decision 241: a save made before LI-323501 read between its taps lacks 323C003's ``taps`` and
    holds LIC-323501 on V1's reading, its set point 60 % and its last PV 50 %. On load the unit reads
    between the taps and each is restated as the tap reading of the holdup it stood for: the set point
    the design holdup's 40 %, the PV the tap reading of a half-full holdup's 2942.2 kg; the first tick
    from the design holdup moves nothing."""
    from ureasim.data.unit_323c003 import C003_M_FULL_KG, LT_323501_DES_PCT, lt_323501_pct
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (unit,) = objects["ureasim.units.recirc.rectifying_column:RectifyingColumn"]
    del unit["a"]["taps"]
    (lic,) = [o for o in objects["ureasim.control.process_loop:ProcessLoop"]
              if o["a"]["tag"] == "LIC-323501"]
    lic["a"].update(sp=60.0, pv=50.0, pv1=60.0, pv2=60.0)
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    loop = back.loops["323C003"][2]
    assert back.units["323C003"].taps is True
    assert (loop.sp, loop.pv1, loop.pv2) == (LT_323501_DES_PCT,) * 3
    assert loop.pv == lt_323501_pct(0.5 * C003_M_FULL_KG) == pytest.approx(18.083, abs=1e-3)
    loop.pv = loop.sp
    op = loop.op
    Scheduler(build_plant()[0], back).tick()
    assert loop.op == op


def test_a_save_made_on_v1s_lt_328503_reading_restates_lic_328503_between_the_taps():
    """Decision 243: a save made before LI-328503 read between its taps lacks 328C002's ``taps`` and
    holds LIC-328503 on V1's reading, its set point 50 % and its last PV 40 %. On load the unit reads
    between the taps and each is restated as the tap reading of the holdup it stood for: the set point
    the design holdup's 70.83 %, the PV 0.8 of it, 47.46 %; the first tick from the design holdup
    moves nothing."""
    from ureasim.data.unit_328c002 import C002_M_DES_KG, LT_328503_DES_PCT, lt_328503_pct
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (unit,) = objects["ureasim.units.desorption.first_desorber:FirstDesorber"]
    del unit["a"]["taps"]
    (lic,) = [o for o in objects["ureasim.control.process_loop:ProcessLoop"]
              if o["a"]["tag"] == "LIC-328503"]
    lic["a"].update(sp=50.0, pv=40.0, pv1=50.0, pv2=50.0)
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    loop = back.loops["328C002"][0]
    assert back.units["328C002"].taps is True
    assert (loop.sp, loop.pv1, loop.pv2) == (LT_328503_DES_PCT,) * 3
    assert loop.pv == lt_328503_pct(0.8 * C002_M_DES_KG) == pytest.approx(47.46, abs=1e-2)
    loop.pv = loop.sp
    op = loop.op
    Scheduler(build_plant()[0], back).tick()
    assert loop.op == op


def test_a_save_made_on_v1s_lt_328505_reading_restates_lic_328505_between_the_taps():
    """Decision 244: a save made before LI-328505 read between its taps lacks 328C004's ``taps`` and
    holds LIC-328505 on V1's reading, its set point 50 % and its last PV 40 %. On load the unit reads
    between the taps and each is restated as the tap reading of the holdup it stood for: the set point
    the design holdup's 71.00 %, the PV 0.8 of it, 45.64 %; the first tick from the design holdup
    moves nothing."""
    from ureasim.data.unit_328c004 import C004_M_DES_KG, LT_328505_DES_PCT, lt_328505_pct
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (unit,) = objects["ureasim.units.desorption.second_desorber:SecondDesorber"]
    del unit["a"]["taps"]
    (lic,) = [o for o in objects["ureasim.control.process_loop:ProcessLoop"]
              if o["a"]["tag"] == "LIC-328505"]
    lic["a"].update(sp=50.0, pv=40.0, pv1=50.0, pv2=50.0)
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    loop = back.loops["328C004"][0].lic_328505
    assert back.units["328C004"].taps is True
    assert (loop.sp, loop.pv1, loop.pv2) == (LT_328505_DES_PCT,) * 3
    assert loop.pv == pytest.approx(lt_328505_pct(0.8 * C004_M_DES_KG), abs=1e-12)
    assert loop.pv == pytest.approx(45.64, abs=1e-2)
    loop.pv = loop.sp
    op = loop.op
    Scheduler(build_plant()[0], back).tick()
    assert loop.op == op


def test_a_save_made_on_v1s_lt_328504_reading_restates_lic_328504_between_the_taps():
    """Decision 246: a save made before LI-328504 read between its taps lacks 328C003's ``taps`` and
    holds LIC-328504 on V1's reading, its set point 50 % and its last PV 49.5 %. On load the set point
    stays at 50 % (the design holdup reads the N.L.L., mid-span, on either law) and the PV, 340.6 kg
    below the design holdup, is restated to 37.44 %; the first tick from the design holdup moves
    nothing."""
    from ureasim.data.unit_328c003 import C003_M_DES_KG, LT_328504_DES_PCT, lt_328504_pct
    _, plant = build_plant()
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (unit,) = objects["ureasim.units.desorption.hydrolyser:Hydrolyser"]
    del unit["a"]["taps"]
    (lic,) = [o for o in objects["ureasim.control.process_loop:ProcessLoop"]
              if o["a"]["tag"] == "LIC-328504"]
    lic["a"].update(sp=50.0, pv=49.5, pv1=50.0, pv2=50.0)
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    loop = back.loops["328C003"][0].lic_328504
    assert back.units["328C003"].taps is True
    assert (loop.sp, loop.pv1, loop.pv2) == (LT_328504_DES_PCT,) * 3 == (50.0,) * 3
    assert loop.pv == pytest.approx(lt_328504_pct(0.99 * C003_M_DES_KG), abs=1e-12)
    assert loop.pv == pytest.approx(37.44, abs=1e-2)
    loop.pv = loop.sp
    op = loop.op
    Scheduler(build_plant()[0], back).tick()
    assert loop.op == op


@pytest.mark.parametrize("path", sorted(SCENARIOS.glob("*.json")), ids=lambda p: p.stem)
def test_every_shipped_exercise_carries_ffic_335406_onto_formaldehyde_per_urea(path):
    """Decision 327: saved on UF85 per melt, each exercise's FFIC-335406 is carried onto AC4's basis
    on restore, its ratio about 0.0050 inside RAT H, and FIC-335405 onto FY-335405 (decision 339),
    so the pumps deliver on the first tick what the save delivered, within 1e-6, and FT-335405 reads
    it as formaldehyde, 0.6 of the UF85."""
    from ureasim.units.finishing.uf85_dosing import STATION_FACTOR
    saved = snapshot.decode_state(json.loads(path.read_text(encoding="utf-8"))["state"])
    pv_saved = saved.loops["335"][1].loop.pv
    assert saved.loops["335"][0].factor == 1.0 / 1000.0
    assert saved.loops["335"][1].design_flow == u335.PFD_697_KGH / 1000.0
    schedule, ref = build_plant()
    back = snapshot.load(str(path), ref)
    station, slave = back.loops["335"]
    assert station.factor == STATION_FACTOR and 0.0049 < station.sp < u335.FFIC_335406_RAT_HI
    assert slave.design_flow == u335.PFD_697_KGH / 1000.0 * u335.UF85_HCHO_FRACTION
    Scheduler(schedule, back).tick()
    assert slave.loop.pv == pytest.approx(pv_saved * u335.UF85_HCHO_FRACTION, rel=1e-6)


def test_a_save_made_on_v1s_soft_ay_carries_ffic_335406_onto_ac4s_ay():
    """Decision 332: a save made before AY-324701 ran on AC4's formula lacks 324E003's ``ac4_ay`` and
    holds FFIC-335406 on the soft sensor's design ratio, 0.004990. On load the set point and reading
    are scaled by the soft sensor over AC4's AY on the saved stage 2, to 0.0049438. A save keeps
    stage 2's holdup, 0.97700 urea, not the last tick's melt, 0.97710, on which the dosing step read the
    soft sensor; so the flow set point FFIC-335406 hands FIC-335405 on the first tick is 9.5e-5 below
    what the save, run on, hands it (0.06 kg/h of UF85 on 617), measured, not closed."""
    from ureasim.engine.plant.evaporation import ay_324701_pct
    schedule, plant = build_plant()
    station = plant.loops["335"][0]
    rat_soft = u335.UF_RATIO_DES * u335.UF85_HCHO_FRACTION / u335.E003_W_UREA_DES
    station.sp = station.pv = rat_soft
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (unit,) = objects["ureasim.units.evaporation.second_evaporator:SecondEvaporator"]
    del unit["a"]["ac4_ay"]
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    station = back.loops["335"][0]
    assert back.units["324E003"].ac4_ay is True
    assert rat_soft == pytest.approx(0.0049899, abs=1e-7)
    e003 = back.units["324E003"]
    soft, ac4 = (ay_324701_pct(e003.w["Urea"], e003.t_c, e003.p_bara, ac4) for ac4 in (False, True))
    assert station.sp == pytest.approx(rat_soft * soft / ac4, rel=1e-12)
    assert station.sp == pytest.approx(0.0049438, abs=1e-7)
    plant.units["324E003"].ac4_ay = False          # the save, run on as it was made
    Scheduler(schedule, plant).tick()
    Scheduler(schedule, back).tick()
    saved, carried = plant.loops["335"][1].loop.sp, back.loops["335"][1].loop.sp
    assert carried / saved - 1.0 == pytest.approx(-9.479e-5, abs=1e-7)


@pytest.mark.parametrize("w_urea", [0.0, 0.05])
def test_a_save_on_an_empty_or_weak_melt_keeps_ffic_335406_inside_rat_h(w_urea):
    """Decision 327's migration on a stage 2 with no urea or 5 %: the scale 0.6 / (AY / 100) is
    large, and the carried ratio set point is held at RAT H, the faceplate's limit, and the plant
    then runs a tick. Run on V1's soft sensor, the AY that reads the melt's urea; AC4's (decision
    332) reads the separator's temperature and pressure alone."""
    from ureasim.engine.plant.evaporation import adopt_ratio_basis
    from ureasim.units.finishing.uf85_dosing import STATION_FACTOR
    schedule, plant = build_plant()
    station = plant.loops["335"][0]
    station.factor, station.sp, station.pv = 1.0 / 1000.0, u335.UF_RATIO_DES, u335.UF_RATIO_DES
    plant.units["324E003"].w["Urea"] = w_urea
    plant.units["324E003"].ac4_ay = False
    adopt_ratio_basis(plant)
    assert station.factor == STATION_FACTOR and station.sp == u335.FFIC_335406_RAT_HI
    Scheduler(schedule, plant).tick()
    assert 0.0 <= station.sp <= u335.FFIC_335406_RAT_HI


@pytest.mark.parametrize("t_c, p_bara", [(90.0, 1.0), (30.0, 1.0)])
def test_a_save_on_a_cold_atmospheric_stage_2_keeps_ffic_335406_inside_rat_h(t_c, p_bara):
    """Decision 327's migration on AC4's AY (decision 332) with stage 2 broken to atmosphere: at
    90 C AC4's formula reads -554 % and the base is floored, at 30 C it reads 146.5 % and PC35.2.13's
    switch takes the whole melt; either way the carried set point stays inside RAT H, and a tick runs."""
    from ureasim.data.unit_335 import ay_324701_ac4_pct
    from ureasim.engine.plant.evaporation import adopt_ratio_basis
    schedule, plant = build_plant()
    station = plant.loops["335"][0]
    station.factor, station.sp, station.pv = 1.0 / 1000.0, u335.UF_RATIO_DES, u335.UF_RATIO_DES
    e003 = plant.units["324E003"]
    e003.t_c, e003.p_bara = t_c, p_bara
    assert ay_324701_ac4_pct(t_c, p_bara) == pytest.approx({90.0: -554.475, 30.0: 146.539}[t_c],
                                                           abs=1e-3)
    adopt_ratio_basis(plant)
    assert u335.FFIC_335406_RAT_LO <= station.sp <= u335.FFIC_335406_RAT_HI
    Scheduler(schedule, plant).tick()
    assert 0.0 <= station.sp <= u335.FFIC_335406_RAT_HI


@pytest.mark.parametrize("path", sorted(SCENARIOS.glob("*.json")), ids=lambda p: p.stem)
def test_every_shipped_exercise_takes_decision_329s_controls(path):
    """Saved before decision 329, the six shipped exercises lack the integral block; on load they run
    the present PIDCON configuration (SIC-323901 / 902 among the 37) and AC4's external output limits,
    and the new edges start from the plant as saved, so a restore fires no balance and no block."""
    from ureasim.data.pidcon import EXTERNAL_OUTPUT_LIMITS, PIDCON_LOOPS
    from ureasim.engine.command import faceplates
    assert "int_blocked" not in path.read_text(encoding="utf-8")
    back = snapshot.load(str(path), build_plant()[1])
    loops = faceplates(back)
    assert all(loops[t].pidcon for t in PIDCON_LOOPS)
    assert all((loops[t].op_lo, loops[t].op_hi) == lim for t, lim in EXTERNAL_OUTPUT_LIMITS.items())
    line = back.units["320K002"]
    assert line.trip_21_2_prev is bool(back.units["SYN-TRIPS"].trip_21_2) and line.pic_bal_s == 0.0
    assert back.units["328C004"].lic_505_block_s == 0.0


def test_a_save_made_before_at_322701s_dead_time_starts_its_sample_loop_empty():
    """Decision 337: a save made before AT-322701 ran on its sample loop's dead time lacks the
    indicators' ``at_322701_dead_time`` and holds V1's lagged value under "AT322701". On load the
    switch is the present model's and the loop starts empty: the first tick reads the live N/C."""
    from ureasim.units.synthesis.indicators import AT_322701_DT_KEY
    schedule, plant = build_plant()
    Scheduler(schedule, plant).tick()
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (unit,) = objects["ureasim.units.synthesis.indicators:SynthesisIndicators"]
    del unit["a"]["at_322701_dead_time"]
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    ind = back.units["322-DISPLAY"]
    assert ind.at_322701_dead_time is True
    ind.lag_state.pop(AT_322701_DT_KEY)            # the save's store, made before the key existed
    ind.lag_state["AT322701"] = 3.1
    carried = Scheduler(schedule, back).tick().results["322-DISPLAY"].at_322701
    run_on = Scheduler(schedule, plant).tick().results["322-DISPLAY"].at_322701
    assert carried == run_on != 3.1


def test_a_save_on_fic_335405s_uf85_runs_on_fy_335405_as_it_was_saved():
    """Decision 339: a save made between decisions 327 and 339 holds FIC-335405 on the UF85 (its
    design flow 0.694 t/h, the gain V1's, its PIDCON ramps 0.1 / 0.6) and FFIC-335406's factor
    1 / 600. On load the loop and the station's output are carried onto formaldehyde t/h, and the
    plant then runs as the present one: the same loop to rounding, the same UF85 delivered."""
    from ureasim.units.finishing.uf85_dosing import STATION_FACTOR
    schedule, plant = build_plant()
    Scheduler(schedule, plant).tick()
    f = u335.UF85_HCHO_FRACTION
    doc = json.loads(snapshot.dumps(plant))
    objects = _objects(doc["state"], {})
    (flow,) = [o for o in objects["ureasim.control.process_loop:FlowLoop"]
               if o["a"]["loop"]["a"].get("tag") == "FIC-335405"]
    flow["a"]["design_flow"] = u335.PFD_697_KGH / 1000.0
    flow["a"]["_lag_state"]["$d"]["pv"] /= f
    loop = flow["a"]["loop"]
    for name in ("sp", "pv", "pv1", "pv2", "sp_lo", "sp_hi", "speed1", "speed2", "wsp"):
        loop["a"][name] /= f
    loop["a"]["Kc"] *= f
    (station,) = [o for o in objects["ureasim.control.ratio:RatioStation"]
                  if o["a"]["tag"] == "FFIC-335406"]
    station["a"]["op"] /= f
    station["a"]["factor"] = 1.0 / (1000.0 * f)
    back = snapshot.loads(json.dumps(doc), build_plant()[1])
    b_station, b_slave = back.loops["335"]
    p_station, p_slave = plant.loops["335"]
    assert b_station.factor == STATION_FACTOR
    assert b_slave.design_flow == pytest.approx(p_slave.design_flow, rel=1e-15)
    for name in ("sp", "pv", "Kc", "sp_hi", "speed1", "speed2", "wsp"):
        assert getattr(b_slave.loop, name) == pytest.approx(getattr(p_slave.loop, name), rel=1e-14)
    carried = Scheduler(schedule, back).tick().results["335"]
    run_on = Scheduler(schedule, plant).tick().results["335"]
    assert carried.delivered_kgh == pytest.approx(run_on.delivered_kgh, rel=1e-12)
