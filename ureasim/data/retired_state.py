"""Retired and added state — what a saved exercise may carry that the present model no longer has,
and what it may lack that the present model added.

What this is
------------
An exercise saved before a piece of the model was removed still holds that piece's state. The
snapshot reader drops the attributes named here before it rebuilds an object, so the save loads
and its shape matches the present model's; every other difference is still refused (`engine.
snapshot`). A save made before a piece of state was added lacks it: the reader fills each added
operator entry and attribute named here from the present model's fresh plant, at the same path, and
hands a retired boundary value to the engine's adopter (decided 2026-11-14, decision 226). An entry
is removed only when no save in use can hold it.

Source
------
Trip 22.2, the simulator's synthesis high-high pressure trip (``SynthesisTrips.i_22_2``), removed
2026-11-12: no plant document draws it (``project.md`` decision 189; the recheck in
``D:\\Work\\reports\\Trip_22_2_recheck_s105``). Its record held only primitives and nothing else in
a save refers to it.

The 335 melt header, computed since 2026-11-14 (decision 224): PIC-335201's boundary pressure
retired, the granulator's header valves and HIC-335602 added to what the operator holds, and stage
2's header state and PIC-335201's loop added to its unit and its loops (decision 226). LV-324501A's
positioner, added to the header's state on 2026-11-15 (decision 236). AC4 PC35's trips, added as a
unit of their own with their four override switches on 2026-11-15 (decision 228).
"""

from __future__ import annotations

from types import MappingProxyType

__all__ = ["RETIRED_ATTRIBUTES", "RETIRED_BOUNDARY", "ADDED_OPERATOR", "ADDED_ATTRIBUTES",
           "ADDED_UNITS"]

#: Attributes dropped on load, by the class path a snapshot names (``module:QualifiedName``).
#: source = decision 189 (trip 22.2 removed, 2026-11-12).
RETIRED_ATTRIBUTES = MappingProxyType({
    "ureasim.engine.plant.synthesis_loop:SynthesisTrips": ("i_22_2",),
})

#: Boundary values the plant now computes, dropped on load and handed to the engine's adopter
#: (`engine.snapshot`). source = decision 224 (the melt header computed, 2026-11-14).
RETIRED_BOUNDARY = ("PIC-335201.barg",)

#: Operator entries a save made before they existed lacks, seeded from the present model.
#: source = decision 224 (the granulator's header valves and HIC-335602, 2026-11-14) and
#: decision 227 (each pump pair given a run state: its flag and its two machines) and decision 212
#: (322P002's field-set delivery, 2026-11-15) and decision 228 (PC35's override switches).
ADDED_OPERATOR = ("GRANULATION-HEADERS", "HIC-335602", "335P002", "335P002A", "335P002B", "329P003",
                  "329P003A", "329P003B", "328P007", "328P007A", "328P007B", "328P006", "328P006A",
                  "328P006B", "328P002", "328P002A", "328P002B", "323P008", "323P008A", "323P008B",
                  "323P003", "323P003A", "323P003B", "335P001", "335P001A", "335P001B",
                  "322P002-DELIVERY", "HS-335201A", "HS-335201B", "HS-335602", "HS-335620")

#: Units a save made before they existed lacks, seeded from the present model's fresh plant.
#: source = decision 228 (AC4 PC35's trips 35.1, 35.3 and 35.4, 2026-11-15).
ADDED_UNITS = ("335-TRIPS",)

#: Attributes a save made before they existed lacks, by the class path a snapshot names, filled
#: from the present model's object at the same path. source = decision 224 (2026-11-14),
#: decision 236 (LV-324501A's positioner, 2026-11-15; the engine then opens the valve at the stroke
#: that passes the save's drain, decision 238), decision 217 (the four low-level stops, 2026-11-15)
#: and decision 219 (LI-323502 between its taps, 2026-11-16) and decisions 233 and 241 (LI-323503 and
#: LI-323501 between their taps, 2026-11-16, decision 243, LI-328503, 2026-11-17, decision
#: 244, LI-328505, 2026-11-17, and decision 246, LI-328504, 2026-11-17; the engine then restates
#: each controller on the tap reading), and decision 252 (LY-324501 on AC4's formula, 2026-11-18;
#: above its floor it is the level a save holds, so nothing is restated; a save of a drained
#: separator reads the floor on load, and a 335P001 stop it holds is released if the floor stands
#: above L2 and its hysteresis), and decision 325 (the eleven PIDCON loops, 2026-12-05: a save
#: takes the present model's PIDCON settings at the same path), and decision 329 (B-164's integral
#: blocks and PIC-322203's trip balance, 2026-12-10: the engine then runs the present PIDCON
#: configuration and output limits, and takes the trip and FIC-328406's mode as they stand), and
#: decision 332 (AY-324701 on AC4's formula, 2026-12-11: the engine restates FFIC-335406's ratio), and
#: decision 333 (PIC-329204's E1 on trip 21.2 and the PIC-329207 trio on AC4 PC29.2, 2026-12-11), and
#: decision 334 (PIC-329207B's working set point, 2026-12-16), and decision 337 (AT-322701 on its
#: sample loop's dead time, 2026-12-16: the loop starts empty and passes the live N/C for 40 s), and
#: decision 338 (323D002 on its general assembly's 81 and 307 m3, 2026-12-16: a save keeps its holdups,
#: so its levels read on the larger compartments).
ADDED_ATTRIBUTES = MappingProxyType({
    "ureasim.control.process_loop:ProcessLoop": ("pidcon", "speed1", "speed2", "speed4", "wsp",
                                                 "mode1", "clamped", "int_blocked"),
    "ureasim.units.synthesis.co2_line:CO2FeedLine": ("ac4_pc22_2_2", "trip_21_2_prev", "pic_bal_s"),
    "ureasim.units.evaporation.second_evaporator:SecondEvaporatorLoops": ("header",),
    "ureasim.units.evaporation.second_evaporator:SecondEvaporator": ("ac4_header", "header",
                                                                     "l2_stop", "p001_stopped",
                                                                     "ac4_ly", "ac4_ay"),
    "ureasim.units.finishing.melt_header:MeltHeader": ("lv_a_position_pct",),
    "ureasim.units.desorption.reflux_drum:RefluxDrum": ("l2_stop", "p002_stopped"),
    "ureasim.units.desorption.first_desorber:FirstDesorber": ("l2_stop", "p006_stopped", "taps"),
    "ureasim.units.desorption.second_desorber:SecondDesorber": ("l2_stop", "p007_stopped", "taps",
                                                                "eintblk", "lic_505_block_s",
                                                                "fic_406_cas_prev"),
    "ureasim.units.desorption.hydrolyser:Hydrolyser": ("taps",),
    "ureasim.units.recirc.lp_carbamate_condenser:LpCarbamateCondenser": ("taps",),
    "ureasim.units.recirc.flash_condenser:FlashCondenser": ("taps",),
    "ureasim.units.recirc.rectifying_column:RectifyingColumn": ("taps",),
    "ureasim.units.steam.header_control:Pic329204": ("ac4_e1",),
    "ureasim.units.steam.header_control:Pic329207": ("ac4_pc29_2", "b_wsp_bara"),
    "ureasim.units.synthesis.indicators:SynthesisIndicators": ("at_322701_dead_time",),
    "ureasim.units.recirc.solution_tank:SolutionTank": ("vol_i_m3", "vol_ii_m3"),
})
