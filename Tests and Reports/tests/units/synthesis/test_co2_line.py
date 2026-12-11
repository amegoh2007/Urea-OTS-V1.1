"""`ureasim.units.synthesis.co2_line` — PIC-322203's AC4 PC22.2.2 logic (handoff B-164, decision 329).

What this pins
--------------
Trip 21.2 puts PIC-322203 in BAL at 40 % for 10 s, and BAL's end returns it in AUTO (AC4 pp. 35-37);
with the line below its set point and the vent within 2 % of shut its integral is blocked and cleared.
``ac4_pc22_2_2=False`` is V1's line, which the equivalence harness keeps.
"""

from __future__ import annotations

from ureasim.data.unit_320 import (
    CO2_DES_KGH,
    PIC_322203_BAL_S,
    PIC_322203_BALREF_PCT,
    PIC_322203_KC,
)
from ureasim.units.synthesis.co2_line import CO2FeedLine, vent_pressure_loop

DT = 0.1
SYN_BARA = 144.0


def _trip(ac4: bool, mode: str = "AUTO"):
    line, pic = CO2FeedLine(), vent_pressure_loop()
    line.ac4_pc22_2_2 = ac4
    pic.set_mode(mode)
    for _ in range(50):
        line.step(pic, CO2_DES_KGH / 1000.0, SYN_BARA, DT)
    out = []
    for _ in range(140):
        r = line.step(pic, 0.0, SYN_BARA, DT, trip_21_2=True)
        out.append((pic.op, pic.mode, r.vent_opening_pct))
    return out


def test_trip_21_2_balances_pic_322203_at_40_pct_for_10_s_then_auto():
    ticks = round(PIC_322203_BAL_S / DT)
    out = _trip(True, mode="MAN")
    assert all(op == PIC_322203_BALREF_PCT for op, _, _ in out[:ticks])
    assert out[ticks - 1][1] == "AUTO" and out[ticks][0] < PIC_322203_BALREF_PCT
    assert out[-1][0] == 0.0          # the line below its set point, the vent back on its seat


def test_v1s_line_has_no_trip_balance():
    assert all(op == 0.0 for op, _, _ in _trip(False))


def test_the_integral_block_holds_the_vent_on_its_proportional_part_near_shut():
    """Below the set point with OUTP < 2 % the output is Kc (SP - PV) clamped, 0 at the seed."""
    line, pic = CO2FeedLine(), vent_pressure_loop()
    line.step(pic, CO2_DES_KGH / 1000.0, SYN_BARA, DT)
    assert pic.int_blocked and pic.op == 0.0
    pic.op = 1.0                       # an output inside the band; the block takes it to P alone
    line.step(pic, CO2_DES_KGH / 1000.0, SYN_BARA, DT)
    assert pic.int_blocked and pic.sp > pic.pv
    assert pic.op == max(-PIC_322203_KC * (pic.sp - pic.pv), 0.0) == 0.0


def test_turning_ac4s_logic_off_drops_its_integral_block():
    """A line switched to V1's logic after a tick on AC4's (a restore, a harness) runs V1's loop at
    once: the block AC4's side left is dropped, not held."""
    line, pic = CO2FeedLine(), vent_pressure_loop()
    line.step(pic, CO2_DES_KGH / 1000.0, SYN_BARA, DT)
    assert pic.int_blocked
    line.ac4_pc22_2_2 = False
    line.step(pic, CO2_DES_KGH / 1000.0, SYN_BARA, DT)
    assert not pic.int_blocked
