"""Unit 335's UF85 dosing — FFIC-335406 over FIC-335405 and the metering pumps 335P002A / B.

What this models
----------------
The anti-caking additive UF85 dosed into the urea melt ahead of the granulator, in ratio to the
melt LV-324501A sends forward. FFIC-335406, the ratio master, reads the achieved ratio — the UF85
FT-335405 measures over the melt's flow (FQI-335401) — and asks FIC-335405, the metering pumps'
flow loop, for the ratio times the melt. No melt forward (V1: LV-324501B selected) is the hard
permissive: the pumps stop whatever the controllers say, the master freezes and FT-335405 decays to
zero. FQI-335401 sits on the riser right after LV-324501A, ahead of the header valves and HV-335602
(P&ID 130), so the ratio's base is LV-324501A's whole raw flow, 402G; LV-324501B's recycle beside
it carries none (`uf85_split_step`, AC4's header; decided 2026-11-14, decision 224).

    melt 402G --LV-324501A--> selector --> 609 to 335
                                 ^
    335D007 --335P002A/B (FIC-335405) <-- ratio x melt -- FFIC-335406 <-- FT-335405 / FQI-335401

Equations (V1's ``step_uf85_cascade``):

    ratio_PV = 1000 . PV_405 / m_402                     (0 on route B or with no melt)
    SP_405   = max(OP_406 . m_402, 0) / 1000            [t/h], with FIC-335405 in CAS
    m_uf     = 694 . OP_405 / 50                          [kg/h], FT-335405 lagged 5 s

the master tracking the achieved ratio while its slave is out of cascade (`control.ratio`). The
delivered UF85 joins the forward melt at LV-324501's selector, ``uf_ratio = m_uf / m_402``
(`melt_route.melt_route`): 609 = 402G + 697, at the sensible-heat-weighted temperature.

On the plant FFIC-335406 is the ratio station its faceplate in the plant DCS shows (decided
2026-10-28, handoff B-116 (a), `project.md` decision 160): no controller, FIC-335405's set point
the ratio set point times the melt,

    SP_405   = clamp(RAT . m_urea / (1000 . 0.6), OUT L, OUT H)   [t/h], RAT within RAT L to RAT H
    m_urea   = m_402 . AY-324701 / 100,   ratio_PV = 1000 . 0.6 . PV_405 / m_urea

the ratio formaldehyde per urea, AC4's FY-335405 over FY-335401 (decided 2026-12-06, decision 327,
B-159; PC35.2.13, `data.unit_335.UF85_HCHO_FRACTION`), AY-324701 AC4's PC29.4.4 (decision 332); its
ratio set point tracking the achieved ratio while FIC-335405 is out of cascade
(`control.ratio.RatioStation`). V1's PI master on the ratio is ``ffic_335406(station=False)``,
which the equivalence harness keeps.

FIC-335405 runs on AC4's FY-335405 (decided 2026-12-16, decision 339, B-165): its PV, set point and
limits are formaldehyde t/h, FT-335405's UF85 times 0.6 (PC35.2.13 .10, p. 265), and FFIC-335406's
output is that set point, the station's factor 1 / 1000. The pumps' delivery is still the UF85
their stroke passes; only the measurement carries the 0.6, and V1's tuning carries onto it as
Kc / 0.6, so the loop moves as before. ``fic_335405(hcho=False)`` is V1's loop on the UF85 itself.

    PV_405   = 0.6 . m_uf / 1000                          [t/h formaldehyde], FY-335405
    SP_405   = clamp(RAT . m_urea / 1000, OUT L, OUT H)

Where this unit departs from V1 — decided 2026-10-16 (`project.md` decision 123)
-----------------------------------------------------------------------------------
V1 ports the whole cascade and its selector but never runs them: its ``step_sim`` calls
``step_uf85_cascade(s, m_402g, True, dt)``, the recycle permissive forced, and
``route_lv324501(..., uf_ratio=0.0)`` ("UF85 deferred (granulation off)"), so FIC-335405 sits at 0 %
and the product is the raw melt. The port runs the cascade on the live route, LV-324501B its only
interlock, and the selector on what the pumps deliver. FIC-335405 is seeded at the ratio on the
plant's design drain, 617.1 kg/h at 44.46 % (`data.unit_335.UF85_DES_KGH`), where V1 seeds the
granulation case's 694 kg/h at 50 %, so the design holds; ``Uf85Dosing(m_uf_kgh=694.0)`` is V1's
seed.

Source
------
V1 ``backend/main.py`` ``step_uf85_cascade`` (6008-6074), ``route_lv324501`` (2436-2516), its call
(10006-10032), the seeds in ``State.__init__`` (6803-6814). The design data are in
`ureasim.data.unit_335`.
"""

from __future__ import annotations

from dataclasses import dataclass

from ureasim.control.process_loop import FlowLoop, ProcessLoop
from ureasim.control.ratio import BASE_FLOW_FLOOR, RatioMaster, RatioStation
from ureasim.data.unit_335 import (
    FFIC_335406_KC,
    FFIC_335406_OUT_HI_TH,
    FFIC_335406_OUT_LO_TH,
    FFIC_335406_RAT_HI,
    FFIC_335406_RAT_LO,
    FFIC_335406_RATIO_HI,
    FFIC_335406_TI_S,
    FIC_335405_KC,
    FIC_335405_OP_DES_PCT,
    FIC_335405_SP_HI_TH,
    FIC_335405_TI_S,
    FT_335405_TAU_S,
    PFD_697_KGH,
    AY_324701_DES_PCT,
    FFIC_335406_RAT_DES,
    UF85_DES_KGH,
    UF85_HCHO_FRACTION,
    UF_RATIO_DES,
)
from ureasim.units.evaporation.melt_route import MeltRoute, melt_route, melt_split

#: kg/h per t/h: FIC-335405 runs in t/h, as V1's loop does.
KG_PER_T = 1000.0

#: FFIC-335406's factor: its ratio, formaldehyde per urea, times the urea [kg/h] gives the
#: formaldehyde it asks FIC-335405 for [t/h], FY-335405's unit (decisions 327 and 339). A save made
#: before decision 327 carries 1 / KG_PER_T on a UF85 slave, UF85 per melt; one made before decision
#: 339, 1 / (KG_PER_T . 0.6), the UF85 that formaldehyde comes in.
STATION_FACTOR = 1.0 / KG_PER_T

#: FIC-335405's design flow on V1's basis, the UF85 itself [t/h]: a slave whose design flow is this
#: runs on UF85, as V1's and every save made before decision 339 do.
UF85_DESIGN_FLOW_TH = PFD_697_KGH / KG_PER_T


@dataclass(frozen=True)
class Uf85Result:
    """One tick of the dosing, in the fields V1's cascade returns, and the selector it feeds."""

    #: The achieved ratio FFIC-335406 read [-], the ratio it commands [-] and FIC-335405's set
    #: point [t/h]: formaldehyde on FY-335405 (decision 339), UF85 on V1's loop (``hcho=False``).
    measured_ratio: float
    ratio_command: float
    flow_setpoint_th: float
    #: What the metering pumps delivered [kg/h], PFD 697.
    delivered_kgh: float
    #: True when LV-324501B or no melt has stopped the pumps.
    interlocked: bool
    #: LV-324501's selector with the UF85 joined: 609 forward on route A.
    route: MeltRoute
    #: AY-324701, the melt's urea strength the station's base was taken on [wt %] (decision 327).
    ay_324701_pct: float = AY_324701_DES_PCT


def ffic_335406(station: bool = True) -> RatioStation | RatioMaster:
    """FFIC-335406, the UF85-to-melt ratio, in AUTO on the PFD's ratio (V1's seed): the ratio
    station of its faceplate in the plant DCS, FIC-335405's set point its output in t/h (decided
    2026-10-28, handoff B-116 (a)); ``station`` False is V1's PI master on the ratio."""
    r = UF_RATIO_DES
    if station:
        # Formaldehyde per urea, AC4's basis (decision 327): the output the formaldehyde asked for
        # [t/h], FY-335405's unit (decision 339).
        return RatioStation(
            tag="FFIC-335406", sp=FFIC_335406_RAT_DES,
            op=UF85_DES_KGH / KG_PER_T * UF85_HCHO_FRACTION,
            pv=FFIC_335406_RAT_DES, sp_lo=FFIC_335406_RAT_LO, sp_hi=FFIC_335406_RAT_HI,
            op_lo=FFIC_335406_OUT_LO_TH, op_hi=FFIC_335406_OUT_HI_TH,
            factor=STATION_FACTOR)
    return RatioMaster(loop=ProcessLoop(
        tag="FFIC-335406", Kc=FFIC_335406_KC, Ti=FFIC_335406_TI_S, Td=0.0, act=+1.0,
        mode="AUTO", op=r, sp=r, pv=r, pv1=r, pv2=r, op_lo=0.0, op_hi=FFIC_335406_RATIO_HI,
        sp_lo=0.0, sp_hi=FFIC_335406_RATIO_HI))


def fic_335405(m_uf_kgh: float = UF85_DES_KGH, hcho: bool = True) -> FlowLoop:
    """FIC-335405, the metering pumps' flow loop, in CAS, seeded delivering ``m_uf_kgh``: the
    ratio on the plant's design drain by default, the PFD's 694 kg/h at 50 % for V1's seed.

    On AC4's FY-335405 by default, formaldehyde t/h (decision 339): the flow, its set point limit
    and the measurement in the UF85's formaldehyde, the gain V1's over that share, so an error in
    UF85 moves the output as it did; ``hcho`` False is V1's loop on the UF85."""
    f = UF85_HCHO_FRACTION if hcho else 1.0
    v = m_uf_kgh / KG_PER_T * f
    loop = ProcessLoop(
        tag="FIC-335405", Kc=FIC_335405_KC / f, Ti=FIC_335405_TI_S, Td=0.0, act=+1.0, mode="CAS",
        op=FIC_335405_OP_DES_PCT * m_uf_kgh / PFD_697_KGH, sp=v, pv=v, pv1=v, pv2=v,
        op_lo=0.0, op_hi=100.0, sp_lo=0.0, sp_hi=FIC_335405_SP_HI_TH * f)
    return FlowLoop(loop=loop, design_flow=UF85_DESIGN_FLOW_TH * f,
                    op_des=FIC_335405_OP_DES_PCT, tau_s=FT_335405_TAU_S)


def slave_kg_per_t(slave: FlowLoop) -> float:
    """FIC-335405's kg/h of UF85 per t/h it measures: 1000 on V1's UF85, 1000 / 0.6 on FY-335405.

    Process utility
    ---------------
    Turns what the loop measures into the UF85 the pumps deliver and back. Read off the loop's
    own design flow, so a save carries its basis with it (decision 339); on V1's basis the factor
    is V1's 1000 to the bit."""
    if slave.design_flow == UF85_DESIGN_FLOW_TH:
        return KG_PER_T
    return KG_PER_T / UF85_HCHO_FRACTION


def _dose(master: RatioStation | RatioMaster, slave: FlowLoop, m_base: float, stop: bool,
          dt: float, ay_pct: float = AY_324701_DES_PCT
          ) -> tuple[float, float, float, float, bool, float | None]:
    """One tick of the cascade on the melt ``m_base`` [kg/h], the pumps stopped by ``stop``: the
    achieved ratio, the ratio commanded, FIC-335405's set point [t/h], the UF85 delivered [kg/h],
    the interlock, and the ratio the delivered UF85 joins the melt at (None when interlocked)."""
    if isinstance(master, RatioStation):
        return _station_dose(master, slave, m_base, stop, dt, ay_pct)
    kg_per_t = slave_kg_per_t(slave)
    result = master.step(max(slave.loop.pv * kg_per_t, 0.0), m_base, dt,
                         slave_in_cascade=slave.loop.mode == "CAS", permissive_ok=not stop)
    if result.interlocked:
        # The hard permissive: the pumps stop whatever the controllers say, and FT-335405
        # decays to zero on its own lag.
        slave.loop.op = 0.0
        slave.loop.observe(slave.force_measurement(0.0, dt))
        return 0.0, master.loop.op, 0.0, 0.0, True, None
    flow_setpoint_th = max(result.demand / kg_per_t, 0.0)
    delivered_kgh = max(slave.step(dt, cas_sp=flow_setpoint_th) * kg_per_t, 0.0)
    ratio = delivered_kgh / m_base if m_base > BASE_FLOW_FLOOR else 0.0
    return result.measured, result.command, flow_setpoint_th, delivered_kgh, False, ratio


def _station_dose(station: RatioStation, slave: FlowLoop, m_base: float, stop: bool,
                  dt: float, ay_pct: float = AY_324701_DES_PCT
                  ) -> tuple[float, float, float, float, bool, float | None]:
    """One tick of the dosing under FFIC-335406's ratio station (decided 2026-10-28, B-116 (a)).

    Process utility
    ---------------
    The plant's DCS multiplies rather than integrates: FIC-335405 is handed the ratio times the
    melt the moment the melt moves, and the metering pumps' own loop alone sets how fast the
    UF85 follows. The pumps stopped, or no melt, as under V1's master; the station's base flow is
    then gone, so its output in AUTO is OUT L and its ratio set point stands. The ratio is AC4's,
    the formaldehyde FY-335405 over the urea FY-335401 the melt carries at AY-324701 (decision 327).
    """
    # AC4 PC35.2.13 .3 to .5 (p. 264): AY / 100 above 1.0 is replaced by 1.0 (SW-C, ACT on I1 > I2).
    urea_kgh = m_base * (1.0 if ay_pct / 100.0 > 1.0 else ay_pct / 100.0)
    if stop or m_base <= BASE_FLOW_FLOOR or urea_kgh <= BASE_FLOW_FLOOR:
        station.pv = 0.0
        if station.mode == "AUTO":
            station.op = station.op_lo
        reading = slave.force_measurement(0.0, dt)
        if stop and slave.loop.pidcon:
            # FIC-335405A's CLAMP on its pump's run signal, CLAMPREF 0 (AC4 PC35.2.13 .13, p. 266):
            # MAN CL while the pumps are stopped, MAN when they run again (decision 325).
            slave.loop.hold(reading, 0.0, dt)
        else:
            slave.loop.op = 0.0
            slave.loop.observe(reading)
        return 0.0, station.sp, 0.0, 0.0, True, None
    # FY-335405 over FY-335401: the formaldehyde the pumps deliver over the melt's urea.
    kg_per_t = slave_kg_per_t(slave)
    measured = max(slave.loop.pv * kg_per_t, 0.0) * UF85_HCHO_FRACTION / urea_kgh
    flow_setpoint_th = station.step(measured, urea_kgh, slave_in_cascade=slave.loop.mode == "CAS")
    delivered_kgh = max(slave.step(dt, cas_sp=flow_setpoint_th) * kg_per_t, 0.0)
    return measured, station.sp, flow_setpoint_th, delivered_kgh, False, delivered_kgh / m_base


def uf85_step(master: RatioStation | RatioMaster, slave: FlowLoop, m_402_kgh: float,
              w_402: dict, t_402_c: float, recycle: bool, dt: float) -> Uf85Result:
    """Advance the dosing one tick and join what it delivers to the forward melt, on V1's
    one-way selector.

    Process utility
    ---------------
    Holds the additive in proportion to the melt as the plant's rate moves: the operator sets
    the ratio, not the flow. A melt header backing up onto LV-324501B stops the pumps at once,
    so no UF85 is dosed into melt returning to 323D002.

    Arguments
    ---------
    m_402_kgh, w_402, t_402_c
        Stage 2's drain this tick, its holdup's fractions and temperature
        (`SecondEvaporatorResult.m_402_kgh`, `.route.recycle_w`, `.route.recycle_t_c`).
    recycle
        LV-324501B selected (`SecondEvaporatorResult.recycle_selected`).
    """
    m_base = max(m_402_kgh, 0.0)
    measured, command, setpoint, delivered, interlocked, ratio = _dose(master, slave, m_base,
                                                                       recycle, dt)
    route = (melt_route(m_402_kgh, w_402, t_402_c, recycle) if ratio is None
             else melt_route(m_402_kgh, w_402, t_402_c, recycle, ratio))
    return Uf85Result(measured, command, setpoint, delivered, interlocked, route)


def uf85_split_step(master: RatioStation | RatioMaster, slave: FlowLoop, route: MeltRoute,
                    stop: bool, dt: float, ay_pct: float = AY_324701_DES_PCT) -> Uf85Result:
    """Advance the dosing one tick on stage 2's route with both valves open (AC4's header).

    Process utility
    ---------------
    The ratio's base is the raw melt LV-324501A sends up the header, FQI-335401's flow; the
    recycle LV-324501B returns beside it carries no UF85. The pumps stop with no melt forward, or
    on ``stop`` (335P002A and B stopped).

    Arguments
    ---------
    route
        Stage 2's route this tick, no UF85 joined (`SecondEvaporatorResult.route`).
    ay_pct
        AY-324701 this tick [wt %], the station's urea base (decision 327).
    """
    measured, command, setpoint, delivered, interlocked, ratio = _dose(
        master, slave, max(route.base_kgh, 0.0), stop, dt, ay_pct)
    joined = melt_split(route.base_kgh, route.recycle_kgh, route.recycle_w, route.recycle_t_c,
                        0.0 if ratio is None else ratio, route.hv_share, letter=route.route)
    return Uf85Result(measured, command, setpoint, delivered, interlocked, joined, ay_pct)


__all__ = ["KG_PER_T", "STATION_FACTOR", "UF85_DESIGN_FLOW_TH", "slave_kg_per_t", "Uf85Result",
           "ffic_335406", "fic_335405", "uf85_step", "uf85_split_step"]
