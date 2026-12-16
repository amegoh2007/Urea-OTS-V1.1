"""Unit 335's design data: the UF85 dosing — FFIC-335406 over FIC-335405 and 335P002A / B — and the
urea melt main header — PIC-335201, the twelve header valves, HV-335602 and 335P001A / B.

What this is for
----------------
The anti-caking additive UF85, a urea-formaldehyde precondensate, is dosed into the urea melt on
its way to the granulator (PFD 697 into 402G, making 609), its flow held in ratio to the melt by
FFIC-335406 trimming FIC-335405, the metering pumps' flow loop (decided 2026-10-16, `project.md`
decision 123: the dosing runs live on LV-324501A's route, where V1 keeps it interlocked).

The PFD's 697 and 402G rows are the granulation section's own design case: 85 405 kg/h of melt is
2 050 t/d, the granulator's 2 000 MTPD (`References/324-1b Equipment Descriprion and Datasheet
3.md`, its introduction), not the urea plant's 1 750. At the plant's design drain, 75 938 kg/h
(V1's reconciled 402), the PFD's ratio doses 617.1 kg/h — the operating manual's 625 kg/h
(`References/Urea_Operating_Manual_Helwan.md` §2.6) — so FIC-335405 is seeded there and the
design holds; the pumps' stroke law stays anchored on the PFD's 694 kg/h at V1's 50 %.

Source: `References/Combined_1750_MTPD_100% load_PFD TablesProcess_Data.md` (streams 402G, 609,
697); V1 ``backend/main.py`` 3404-3411 (the rows, the ratio, the 50 % stroke) and ``State.__init__``
6803-6814 (the two loops' tunings and limits). Neither loop has a row in the plant DCS's tuning
table (`References/Master_PID_Tuning_Constants.md`); Uhde's functional diagrams for unit 335
(UD-MR-335-FF-0002, read from the scans) draw no other structure for them. FFIC-335406's faceplate
in the plant DCS is a ratio station, and the plant runs it as one (decided 2026-10-28, handoff B-116
(a), `project.md` decision 160); FIC-335405 keeps V1's tuning (data gap 9 closed as built, decision 257).
"""

from __future__ import annotations

import math

from ureasim.core.packet import normalise_solution_mass_fraction as _w_norm
from ureasim.core.units_of_measure import ATM_BARA
from ureasim.data.control_valves import HV_335602, LV_324501A
from ureasim.data.unit_324 import (
    E003_T_DES_C,
    E003_W_UREA_DES,
    F003_P_DES_BARA,
    LV_324501_DP_DES_BAR,
    LV_324501_P_UP_BARA,
    LV_324501_RHO_KGM3,
    P2_DES_KGH,
    PIC_335201_DES_BARG,
)
from ureasim.data.valve_sizing import design_stroke_pct, full_stroke_m3h

#: PFD 402G, the raw melt into unit 335 at the granulation case [kg/h].
PFD_402G_KGH = 85405.0

#: PFD 697, UF85 into the melt [kg/h], its temperature [deg C] and density [kg/m3] (1305 at 40 C,
#: the stream's; 1320 is the tank transmitter's SG calibration, V1's note), and its mass fractions,
#: the PFD's 60 % formaldehyde, 25 % urea, 15 % water.
PFD_697_KGH = 694.0
PFD_697_T_C = 40.0
PFD_697_RHO_KGM3 = 1305.0
W_697 = _w_norm(dict(Urea=25.0, H2O=15.0, HCHO=60.0))

#: The dosing ratio, UF85 per kilogram of melt [-]: the PFD's 697 over 402G (V1 ``R324_UF_RATIO``;
#: the DCS ratios on FQI-335401, the melt's flow).
UF_RATIO_DES = PFD_697_KGH / PFD_402G_KGH

#: The UF85 the ratio doses at the plant's design drain [kg/h], 617.1: FIC-335405's seed.
UF85_DES_KGH = UF_RATIO_DES * P2_DES_KGH

#: FIC-335405's stroke at the PFD's 694 kg/h [%] (V1 ``R324_FIC405_OP_DES``): the metering pumps'
#: delivery is linear in it, V1's ``_fic_flow``, the flow transmitter lagged 5 s.
FIC_335405_OP_DES_PCT = 50.0
FT_335405_TAU_S = 5.0

#: FFIC-335406, the ratio master: V1's tuning on the ratio itself, its output the ratio the slave is
#: asked for, 0 to 0.05 (V1 ``State.FFIC_335406``).
FFIC_335406_KC = 0.5
FFIC_335406_TI_S = 60.0
FFIC_335406_RATIO_HI = 0.05

#: FFIC-335406 on its faceplate in the plant DCS (photograph of 24 October 2026, `References/Gaps
#: Closure/Gaps/20261024_034014.jpg`, "UF/US RATIO CTRL."): a ratio station with no PI of its own,
#: OUT = RAT . MV + BIAS — what FIC-335405 is asked for [t/h] on the urea solution's flow [t/h]
#: — RAT 0.0000 to 0.0080, OUT 0.00 to 0.80 t/h, BIAS 0.0 (decided 2026-10-28, handoff B-116 (a),
#: decision 26's class). The photograph's RAT, 0.0032 on 89.9 t/h, is that night's setting. The ratio
#: is formaldehyde per urea (decided 2026-12-06, decision 327, B-159): see FFIC_335406_RAT_DES; OUT is
#: then FY-335405's formaldehyde [t/h] (decision 339).
FFIC_335406_RAT_LO = 0.0
FFIC_335406_RAT_HI = 0.0080
FFIC_335406_OUT_LO_TH = 0.0
FFIC_335406_OUT_HI_TH = 0.80

#: FY-335405's formaldehyde share of the UF85 FT-335405 measures [-]: AC4 PC35.2.13 (UD-MR-G00-FF-0004
#: pp. 264-266, read on the images), FY-335405 = FT-335405 x 1.305 x 0.6, the density times this
#: share; the PFD's 697 is 60 % HCHO (W_697). FFIC-335406's base FY-335401 = FT-335401 x 1.22 x
#: AY-324701 / 100 is the urea the melt carries, AY-324701 the software function of PT-324204 and
#: TIC-324002 (UD-MR-324-FS-0001; `References/Mapping of Evaporation Section.md`), the engine's soft
#: sensor until decision 332, AC4's own formula since (ay_324701_ac4_pct).
UF85_HCHO_FRACTION = 0.6

#: AY-324701 on AC4's own formula (decided 2026-12-11, decision 332, B-161): AC4 PC29.4.4 (UD-MR-G00-FF-0004
#: p. 180, read on the image at 250 dpi; UD-MR-324-FF-0002 p. 4, whose boxes print TT-324001 and
#: PT-324201 where p. 180 wires TT-324002 and PT-324204, the function sheet's slip). Antoine's water
#: constants [kPa, deg C], PT-324204's gauge offset [bar], the bar-to-kPa factor, the stage-2
#: parameter Q, the activity fit's coefficient and exponent, and the molar masses of water and urea.
AY_ANTOINE_A = 16.2886
AY_ANTOINE_B = 3816.44
AY_ANTOINE_C = 227.02
AY_PT_OFFSET_BAR = 1.01325
AY_KPA_PER_BAR = 100.0
AY_Q_STAGE2 = 0.9
AY_X_COEFF = 1.06425
AY_X_EXPONENT = 0.92498
AY_M_WATER = 18.016
AY_M_UREA = 60.056


def ay_324701_ac4_pct(t_c: float, p_bara: float) -> float:
    """AY-324701 as AC4 computes it from TT-324002 and PT-324204 [wt %].

    Process utility
    ---------------
    The urea strength of the melt leaving 324F003, the second-stage separator, read off its
    temperature and vacuum: the base FFIC-335406 doses formaldehyde against (PC35.2.13). A
    water-activity fit on the separator's pressure over pure water's vapour pressure; urea and
    biuret are counted together, so at the design it reads above the PFD's urea alone.

    Equation (p. 180, blocks .1 to .16)
    --------
        P_water = exp(A - B / (TT + C))                                  [kPa]
        x_water = 1.06425 (Q . 100 (PT + 1.01325) / P_water)^0.92498     [-]
        C_water = 100 . 18.016 x / (18.016 x + 60.056 (1 - x))           [wt %]
        AY      = 100 - C_water

    PT is PT-324204 in bar g, so PT + 1.01325 is ``p_bara`` less the model's atmosphere plus
    AC4's. A non-positive pressure, where block .8's logarithm reports ERR, and a zero
    denominator in block .15 read 0 %: a model clause, a melt with no urea, which doses nothing.
    """
    p_kpa = (p_bara - ATM_BARA + AY_PT_OFFSET_BAR) * AY_KPA_PER_BAR
    if p_kpa <= 0.0:
        return 0.0
    p_water_kpa = math.exp(AY_ANTOINE_A - AY_ANTOINE_B / (t_c + AY_ANTOINE_C))
    x_water = AY_X_COEFF * math.exp(AY_X_EXPONENT * math.log(AY_Q_STAGE2 * p_kpa / p_water_kpa))
    denominator = AY_M_WATER * x_water + AY_M_UREA * (1.0 - x_water)
    if denominator == 0.0:
        return 0.0
    return 100.0 - 100.0 * AY_M_WATER * x_water / denominator


#: AY-324701 at the design [wt %]: AC4's formula at 324E003's 140 C and 324F003's 0.131 bar a,
#: 98.61 (calculated).
AY_324701_DES_PCT = ay_324701_ac4_pct(E003_T_DES_C, F003_P_DES_BARA)

#: V1's soft sensor at the design [wt %]: the PFD's 402G urea strength, where it is anchored.
AY_324701_SOFT_DES_PCT = 100.0 * E003_W_UREA_DES

#: FFIC-335406's ratio at the design, formaldehyde per urea [-], 0.004944 (calculated): the PFD's
#: UF85 per melt carried onto AC4's basis (decision 327) on AC4's AY at the design (decision 332),
#: inside the faceplate's RAT 0 to 0.0080; 0.004990 on V1's soft sensor.
FFIC_335406_RAT_DES = UF_RATIO_DES * UF85_HCHO_FRACTION / (AY_324701_DES_PCT / 100.0)

#: FIC-335405, the slave: V1's tuning on its PV in t/h of UF85, set point 0 to 1 t/h, output 0 to 100 %
#: (V1 ``State.FIC_335405``). On FY-335405 (decision 339) the loop carries both on formaldehyde,
#: Kc / 0.6 and SP H x 0.6 (``uf85_dosing.fic_335405``).
FIC_335405_KC = 100.0
FIC_335405_TI_S = 15.0
FIC_335405_SP_HI_TH = 1.0

# ======================================================================================
# The urea melt main header, 80-US12-335114 (decided 2026-11-14, decision 224)
# ======================================================================================

#: The header valves: twelve DN25 three-way valves, each feeding two of the granulator's 24
#: injection headers (P&ID 130, UD-VT-335-FB-0004, "12x2 HEADERS"; Operating Manual III pages 1-92
#: to 1-94), and the count online at the design seed, ten: on the plant's coefficient ten valves pass
#: the design drain at 3.5 bar g, and the 7 November 2026 live row ran ten at 63.5 m3/h (As-Built
#: §CXVI.5; the process engineer's seed, 2026-11-14).
HEADER_VALVES_MAX = 12
HEADER_VALVES_DES = 10

#: The design header [bar g] (V1's approved G12 datum, ``unit_324.PIC_335201_DES_BARG``), the same in
#: bar a on the engine's atmosphere, and the design melt in it, PFD 402 at the loop summary's
#: 1221 kg/m3 [m3/h], 62.19.
HEADER_P_DES_BARG = PIC_335201_DES_BARG
HEADER_P_DES_BARA = HEADER_P_DES_BARG + ATM_BARA
HEADER_Q_DES_M3H = P2_DES_KGH / LV_324501_RHO_KGM3

#: PT-335201, the header's transmitter: 0 to 4 bar g (UD-MR-335-EC-0001 rev 01, P 335201, PDF page
#: 159, read on the image).
PT_335201_SPAN_BAR = 4.0

#: PIC-335201 on the DCS tuning table's row (`References/Master_PID_Tuning_Constants.md`: 0.65,
#: 40.0 s, TD 0.0 s, DZ 2.0 %), the gain per cent of PT-335201's span (decisions 10 and 21): 0.65 x
#: 100 / 4 = 16.25 % per bar. Reverse acting (AC4 PC35.2, PIDCON65, REVACT 1): a header above its set
#: point closes LV-324501A. The table's 2 % deadband is not modelled (decision 93's class).
PIC_335201_KC = 0.65 * 100.0 / PT_335201_SPAN_BAR
PIC_335201_TI_S = 40.0
PIC_335201_TD_S = 0.0
PIC_335201_DZ_BAR = 0.0

#: AC4 PC35.2.2 (UD-MR-G00-FF-0004, 02-Mar-2008, PDF pages 249 to 252): LIC-324501's output X feeds
#: two FUNG-1V characterisers on one X table. Element .3's Y table, then .9 (divide by 100) and .10
#: (add 2.8), give PIC-335201's external set point, E1 = 2.8 + min(X / 50, 1) bar g; element .6's
#: gives LV-324501B's stroke, 2 (X - 50) on X 50 to 100. The application software is the
#: as-configured value; the functional diagram UD-MR-324-FF-0002 draws 0.8 in place of 2.8
#: (As-Built §CXX.4).
PC35_XTAB = (0.0, 50.0, 100.0, 100.0)
PC35_E1_YTAB = (0.0, 100.0, 100.0, 100.0)
PC35_E1_DIVISOR = 100.0
PC35_E1_BIAS_BARG = 2.8
PC35_LVB_YTAB = (0.0, 0.0, 100.0, 100.0)

#: LIC-324501's output at the design seed [%]: the X at which E1 is the design header,
#: (3.5 - 2.8) x 50 = 35.0 (`units.finishing.melt_header` checks E1(X) == 3.5 to the bit at import).
LIC_324501_X_DES_PCT = round((HEADER_P_DES_BARG - PC35_E1_BIAS_BARG) * PC35_XTAB[1]
                             * PC35_E1_DIVISOR / PC35_E1_YTAB[1], 9)

#: 335P001A / B, the melt pumps (KSB, UD-AU-335-EC-0039): the head curve as read on the scanned
#: datasheet, H = H0 - c (Q / Q_ref)^2 [m, m3/h] — shut-off about 71 m, the duty marker about 80 m3/h
#: and 65 m on the middle of the three curves (As-Built §CXIX.4). Checked on KSB's factory tests
#: K 77746 / 77747 (UD-AU-335-DZ-0026-012 pp. 25, 29; the 213 mm impeller) and kept (decision 247):
#: its slope at the header's design flow is the test's; its shut-off stands 2.0-2.3 m above the
#: test's 68.7-69.0 m (As-Built §CXXXVIII.1). Only the curve's droop enters the header: LV-324501A's
#: inlet is the design's, moved by the head the flow costs.
P001_H0_M = 71.0
P001_DROOP_M = 5.0
P001_Q_REF_M3H = 80.0

#: LV-324501A on the header (decided 2026-11-15, decision 237): its inlet at design is the loop
#: summary's 6.9 bar a (L 324501, sheet 2/4), so its differential on the design header is 6.9 less
#: 4.51 bar a, 2.39 bar, where the sheet's sizing case runs it to 3.7 bar a, 3.2 bar
#: (``unit_324.LV_324501_DP_DES_BAR``, which the seal's blow-through and V1's side keep). The header's
#: design stroke is where the trim passes the design drain across that differential (decision 150's
#: rule), 79.09 % — the same trim as 75.35 % across 3.2 bar. On the 5 November 2026 trends the plant
#: runs LV-324501A within 1.5 % of this form at four windows, where the sheet's 3.2 bar on the
#: 3.5 bar g header (an inlet of 7.71 bar a) runs it 2.4 to 4.3 % low (As-Built §CXXIII.9).
LV_324501A_DP_DES_BAR = LV_324501_P_UP_BARA - HEADER_P_DES_BARA
LV_324501A_HEADER_OP_DES_PCT = design_stroke_pct(
    LV_324501A, P2_DES_KGH * math.sqrt(LV_324501A.normal_case.rho / LV_324501_RHO_KGM3)
    * math.sqrt(LV_324501_DP_DES_BAR / LV_324501A_DP_DES_BAR))

#: LV-324501A's positioner [s]: the valve follows PIC-335201's output as a first-order lag. No
#: document gives it — PIC-335201's filter is 0.0 s (the tuning table), PT-335201's loop sheet prints
#: no damping, AC4's cycle time is not in the archive and Flowserve gives only the trip closure, under
#: 3 s — so it is the process engineer's stand-in (2026-11-15, decision 236; data gap 12 closed as built
#: on sensitivity, decision 257), the
#: better of 1 and 2 s on the 5 November 2026 header steps at 13:30:06 and 13:30:48 (As-Built
#: §CXXIII.9): the dip's ratio and PIC-335201's output kick.
LV_324501A_TAU_S = 1.0

#: HV-335602 on Flowserve's Pos. 150 (``control_valves.HV_335602``): its downstream pressure [bar a]
#: and differential [bar] on its one case, and what it passes wide open across that differential at
#: the melt's density [kg/h], m = Kv sqrt(rho dP) moved from the sheet's SG 0.751 to 1221 kg/m3 as
#: LV-324501B's capacity is (``unit_324.LV_324501B_FULL_KGH``). Its stroke times [s]: "Fast Open
#: 3 sec., Slow Close 25 sec." (UD-MR-335-EC-0001, H 335602, pages 79 and 80; the sheet's Herion
#: regulating valve for slow closing).
HV_335602_P_DOWN_BARA = HV_335602.normal_case.p2_bara
HV_335602_DP_CASE_BAR = HV_335602.normal_case.p1_bara - HV_335602.normal_case.p2_bara
HV_335602_FULL_KGH = full_stroke_m3h(HV_335602) * math.sqrt(
    HV_335602.normal_case.rho * LV_324501_RHO_KGM3)
HV_335602_OPEN_S = 3.0
HV_335602_CLOSE_S = 25.0

#: HIC-335602's seed [%]: shut, as the 5 November 2026 trends hold it in every steady window from
#: 13:36 (DCS legend, Group D, As-Built §CXVI.5).
HIC_335602_DES_PCT = 0.0

#: AC4 PC35.5.2's timer on 335P002A / B [s]: element .2, TD "10:0", ten minutes in the sheets'
#: minutes:seconds (UD-MR-G00-FF-0004 PDF page 283; the trip schedule UAN 01-3042 sheet 335/2+ row 2,
#: "with a delay of 10 min."). The scan does not resolve the element's mode; it is read as an on-delay
#: of both pumps stopped (decision 228); the element is a TOFF of either pump running (decision 249).
TRIP_35_4_P002_TD_S = 600.0

#: LVSL-324501A, LV-324501A's closed limit switch [% stroke]: at the closed end, the process
#: engineer's stand-in of 2026-11-15 (decision 228). No document gives its setting; data gap 14 closed as
#: built on sensitivity (decision 255).
LVSL_324501A_PCT = 0.0

#: The controllers' clamp references on PC35's trips [%]: LIC-324501's CLAMPREF 100 (UD-MR-324-FF-0002
#: page 2; AC4 PC35.2.1 .7, PDF page 249) and PIC-335201's 0.000000, printed on AC4 PC35.2.2 .11 (PDF
#: page 252, As-Built §CXX.4). Both read on the page images.
LIC_324501_CLAMPREF_PCT = 100.0
PIC_335201_CLAMPREF_PCT = 0.0

__all__ = [
    "HEADER_VALVES_MAX", "HEADER_VALVES_DES", "HEADER_P_DES_BARG", "HEADER_P_DES_BARA", "HEADER_Q_DES_M3H",
    "PT_335201_SPAN_BAR", "PIC_335201_KC", "PIC_335201_TI_S", "PIC_335201_TD_S",
    "PIC_335201_DZ_BAR", "PC35_XTAB", "PC35_E1_YTAB", "PC35_E1_DIVISOR", "PC35_E1_BIAS_BARG",
    "PC35_LVB_YTAB", "LIC_324501_X_DES_PCT", "P001_H0_M", "P001_DROOP_M", "P001_Q_REF_M3H",
    "LV_324501A_DP_DES_BAR", "LV_324501A_HEADER_OP_DES_PCT", "LV_324501A_TAU_S",
    "HV_335602_P_DOWN_BARA", "HV_335602_DP_CASE_BAR",
    "HV_335602_FULL_KGH", "HV_335602_OPEN_S", "HV_335602_CLOSE_S", "HIC_335602_DES_PCT",
    "TRIP_35_4_P002_TD_S", "LVSL_324501A_PCT", "LIC_324501_CLAMPREF_PCT", "PIC_335201_CLAMPREF_PCT",
    "PFD_402G_KGH", "PFD_697_KGH", "PFD_697_T_C", "PFD_697_RHO_KGM3", "W_697", "UF_RATIO_DES",
    "UF85_DES_KGH", "FIC_335405_OP_DES_PCT", "FT_335405_TAU_S", "FFIC_335406_KC",
    "FFIC_335406_TI_S", "FFIC_335406_RATIO_HI", "FFIC_335406_RAT_LO", "FFIC_335406_RAT_HI",
    "FFIC_335406_OUT_LO_TH", "FFIC_335406_OUT_HI_TH", "FIC_335405_KC", "FIC_335405_TI_S",
    "FIC_335405_SP_HI_TH", "UF85_HCHO_FRACTION", "AY_324701_DES_PCT", "FFIC_335406_RAT_DES",
    "AY_ANTOINE_A", "AY_ANTOINE_B", "AY_ANTOINE_C", "AY_PT_OFFSET_BAR", "AY_KPA_PER_BAR", "AY_Q_STAGE2",
    "AY_X_COEFF", "AY_X_EXPONENT", "AY_M_WATER", "AY_M_UREA", "ay_324701_ac4_pct",
    "AY_324701_SOFT_DES_PCT",
]
