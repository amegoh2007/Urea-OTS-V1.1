"""The process-data audit of session 154, pinned (As-Built Part CLXVI).

What this pins
--------------
The audit compared the data the simulator runs on with the plant's documents. This module holds
the comparisons that came out equal, with the document values written here as literals, so that a
later edit to ``ureasim/data`` that departs from a document fails here instead of passing unseen.
No test reads the document archive (decisions 210 and 218): every value below was read from the
document named beside it.

1. **Tuning (audit item 5).** Every row of the plant DCS tuning table
   (`References/Master_PID_Tuning_Constants.md`, consolidated summary table) whose loop the
   simulator models: the table's gain and integral time are the code's, and where decision 10 reads
   the gain per cent of span, the code's gain is the table's times 100 over the transmitter span.
2. **Spans (audit item 3).** The transmitter ranges that the decision-10 gains are divided by,
   against Uhde's instrument loop summaries UD-MR-3xx-EC-0001 rev 01, line D07, read on the page
   image (the PDF page is given). Since session 156 also the level transmitters' tap distances,
   line B44, which their spans in metres are, and the densities of line D09 that turn a span in
   metres into one in kilograms.
3. **Residence times (audit item 4).** 322R001's liquid residence from its datasheet span over
   PFD 207's volume flow, and 328C003's hour, the licensor's "nearly one hour".
4. **Indicator positions (audit item 3, decision 328).** TT-323005, TT-323010 and TT-323014 bind
   to the state on the line Uhde's loop summary puts each on; since session 156 also the boxes of
   units 324, 328 and 335 the audit read.
"""

from __future__ import annotations

import math

import pytest

from ureasim.data import (
    console_packet,
    desorption_train,
    unit_320,
    unit_321,
    unit_322_loop,
    unit_322c001,
    unit_322e001,
    unit_322e001_bundle,
    unit_322e006,
    unit_322e003,
    unit_322f001,
    unit_322r001,
    unit_323,
    unit_323c003,
    unit_323c005,
    unit_323d002,
    unit_323e003,
    unit_323e011,
    unit_324,
    unit_324_train,
    unit_328c002,
    unit_328c003,
    unit_328c004,
    unit_328d001,
    unit_328d003,
    unit_329_ccw,
    unit_329_network,
    unit_335,
)

# --------------------------------------------------------------------------------------------
# 1. The DCS tuning table's rows, as printed: (gain, integral time [s]).
# Source: `References/Master_PID_Tuning_Constants.md`, consolidated summary table.
# --------------------------------------------------------------------------------------------

TABLE = {
    "FFIC-321404A": (1.00, 100.0), "FFIC-321404B": (1.00, 90.0),
    "FIC-323401": (0.10, 7.0), "FIC-323402": (0.10, 7.0), "FIC-323418": (1.00, 100.0),
    "FIC-324401": (0.40, 30.0), "FIC-328402": (0.75, 60.0), "FIC-328405": (0.20, 15.0),
    "FIC-328406": (0.75, 80.0), "FIC-329401": (0.30, 100.0), "FIC-329402": (0.40, 200.0),
    "FIC-329409": (0.60, 250.0),
    "LIC-322501": (0.20, 280.0), "LIC-322502": (1.00, 100.0), "LIC-323501": (1.20, 100.0),
    "LIC-323503": (1.80, 120.0), "LIC-323505": (1.00, 100.0), "LIC-324501": (0.85, 200.0),
    "LIC-328501": (1.00, 300.0), "LIC-328503": (1.50, 180.0), "LIC-328504": (0.20, 300.0),
    "LIC-328505": (1.45, 180.0), "LIC-329503": (2.00, 200.0), "LIC-329504": (2.50, 500.0),
    "LIC-329505": (2.50, 60.0),
    "PIC-322201": (6.00, 30.0), "PIC-323202B": (1.00, 100.0), "PIC-323203": (0.60, 100.0),
    "PIC-324202": (2.00, 200.0), "PIC-324203": (2.00, 200.0), "PIC-328202": (2.50, 200.0),
    "PIC-328203": (1.50, 50.0), "PIC-329202": (0.65, 30.0), "PIC-329203": (0.30, 75.0),
    "PIC-329204": (1.80, 100.0), "PIC-329207A": (6.00, 150.0), "PIC-329207B": (4.00, 150.0),
    "PIC-329207C": (4.00, 200.0), "PIC-329208": (0.20, 60.0), "PIC-329212": (0.65, 130.0),
    "PIC-335201": (0.65, 40.0),
    "SIC-321950": (4.00, 35.0), "SIC-321951": (1.20, 50.0), "SIC-323901": (1.10, 30.0),
    "SIC-323902": (1.10, 30.0),
    "TIC-323007": (2.00, 500.0), "TIC-323013": (1.00, 100.0), "TIC-324001": (1.50, 320.0),
    "TIC-324002": (2.00, 300.0), "TIC-328002": (3.00, 500.0), "TIC-329005": (1.50, 300.0),
}

#: The table's rows the simulator does not model, and why: unit 335's granulation loops beyond
#: the melt header and the dosing (outside the plant scope, `project.md` §1), and AIC-335701 /
#: FIC-335407, the granulation scrubbers' urea solution return.
OUT_OF_SCOPE = {
    "AIC-335701", "FIC-335407", "LIC-335501", "LIC-335505", "LIC-335508", "LIC-335509",
    "PIC-335203", "PIC-335225", "TIC-335001", "TIC-335003", "TIC-335013", "TIC-335015",
    "TIC-335017", "TIC-335020", "TIC-335103",
}

#: Each modelled row's code constants: (module, gain constant, integral constant, the gain
#: constant's relation to the table's gain). "table" = the row's number itself; a float = the
#: factor decision 10 multiplies the table's gain by (100 over the span, or the output's span
#: over the PV's where V1 carries the output in engineering units). A dict key selects one leg.
_K = 100.0
ROWS = {
    "FFIC-321404A": (unit_321, "FFIC_321404A_KC", "FFIC_321404A_TI_S", "table"),
    "FFIC-321404B": (unit_321, "FFIC_321404B_KC", "FFIC_321404B_TI_S", "table"),
    "FIC-323401": (unit_328d003, "FIC_323401_KC", "FIC_323401_TI_S", _K / 4.0),
    "FIC-323402": (unit_328d003, "FIC_323402_KC", "FIC_323402_TI_S", _K / 3.3),
    "FIC-323418": (unit_323e011, "FIC_323418_KC", "FIC_323418_TI_S", _K / 10.0),
    "FIC-324401": (unit_323, "FIC_324401_KC", "FIC_324401_TI_S", _K / unit_323.FT_324401_SPAN_TH),
    "FIC-328402": (unit_328d003, "FIC_328402_KC", "FIC_328402_TI_S", _K / 70.0),
    "FIC-328405": (unit_328d003, "FIC_328405_KC", "FIC_328405_TI_S", _K / 2.3),
    "FIC-328406": (unit_328d003, "FIC_328406_KC", "FIC_328406_TI_S", _K / 60.0),
    "FIC-329401": (unit_328c004, "FIC_329401_KC", "FIC_329401_TI_S", _K / 12000.0),
    "FIC-329402": (unit_328c003, "FIC_329402_KC", "FIC_329402_TI_S", _K / 1800.0),
    "FIC-329409": (unit_329_ccw, "FIC_329409_KC", "FIC_329409_TI_S", _K / 486.0),
    "LIC-322501": (unit_322e001, "LIC_322501_KC", "LIC_322501_TI", "table"),
    "LIC-322502": (unit_322c001, "LIC_322502_KC", "LIC_322502_TI_S", "table"),
    "LIC-323501": (unit_323, "LIC_323501_KC", "LIC_323501_TI_S", "table"),
    "LIC-323503": (unit_323e011, "LIC_323503_KC", "LIC_323503_TI_S", "table"),
    "LIC-323505": (unit_323, "LIC_323505_KC", "LIC_323505_TI_S", "table"),
    "LIC-324501": (unit_324, "LIC_324501_KC", "LIC_324501_TI_S", "table"),
    "LIC-328501": (unit_328d001, "LIC_328501_KC", "LIC_328501_TI_S", "table"),
    "LIC-328503": (unit_328c002, "LIC_328503_KC", "LIC_328503_TI_S", "table"),
    "LIC-328504": (unit_328c003, "LIC_328504_KC", "LIC_328504_TI_S", "table"),
    "LIC-328505": (unit_328c004, "LIC_328505_KC", "LIC_328505_TI_S", "table"),
    "LIC-329505": (unit_324, "LIC_329505_KC", "LIC_329505_TI_S", "table"),
    "PIC-322201": (unit_322c001, "PIC_322201_KC", "PIC_322201_TI_S", _K / 28.0),
    "PIC-323202B": (unit_323e003, "PIC_323202_KC", "PIC_323202_TI_S", _K / 5.0),
    "PIC-323203": (unit_323e011, "PIC_323203_KC", "PIC_323203_TI_S", _K / 1.0),
    "PIC-324202": (unit_324, "PIC_324202_KC", "PIC_324202_TI_S", _K / 1.0),
    "PIC-324203": (unit_324, "PIC_324203_KC", "PIC_324203_TI_S", _K / 2.0),
    "PIC-328202": (unit_328d001, "PIC_328202_KC", "PIC_328202_TI_S", _K / 10.0),
    "PIC-328203": (unit_328c003, "PIC_328203_KC", "PIC_328203_TI_S", _K / 40.0),
    "PIC-329202": (unit_323, "PIC_329202_KC", "PIC_329202_TI_S", _K / 6.0),
    "PIC-329203": (unit_324, "PIC_329203_KC", "PIC_329203_TI_S", _K / 6.0),
    "PIC-329204": (unit_329_network, "PIC_329204_KC", "PIC_329204_TI_S", _K / 40.0),
    "PIC-329207A": (unit_329_network, ("PIC_329207_KC", "A"), ("PIC_329207_TI_S", "A"), _K / 6.0),
    "PIC-329207B": (unit_329_network, ("PIC_329207_KC", "B"), ("PIC_329207_TI_S", "B"), _K / 6.0),
    "PIC-329207C": (unit_329_network, ("PIC_329207_KC", "C"), ("PIC_329207_TI_S", "C"), _K / 6.0),
    "PIC-329208": (unit_323, "PIC_329208_KC", "PIC_329208_TI_S", _K / 6.0),
    "PIC-329212": (unit_324, "PIC_329212_KC", "PIC_329212_TI_S", _K / 16.0),
    "PIC-335201": (unit_335, "PIC_335201_KC", "PIC_335201_TI_S", _K / 4.0),
    "SIC-321950": (unit_321, "SIC_321950_KC", "SIC_321950_TI_S",
                   unit_321.PUMP_RATED_RPM / 180.0),
    "SIC-321951": (unit_321, "SIC_321951_KC", "SIC_321951_TI_S",
                   unit_321.PUMP_RATED_RPM / 180.0),
    "SIC-323901": (unit_323e003, "SIC_323901_KC", "SIC_323901_TI_S", "table"),
    "SIC-323902": (unit_323e003, "SIC_323901_KC", "SIC_323901_TI_S", "table"),
    "TIC-323007": (unit_323, "TIC_323007_KC", "TIC_323007_TI_S", 6.0 / 160.0),
    "TIC-323013": (unit_323e003, "TIC_323013_KC", "TIC_323013_TI_S", _K / 100.0),
    "TIC-324001": (unit_324, "TIC_324001_KC", "TIC_324001_TI_S", 6.0 / 160.0),
    "TIC-324002": (unit_324, "TIC_324002_KC", "TIC_324002_TI_S", 16.0 / 160.0),
    "TIC-328002": (unit_328d001, "TIC_328002_KC", "TIC_328002_TI_S", _K / 160.0),
    "TIC-329005": (unit_329_ccw, "TIC_329005_KC", "TIC_329005_TI_S", _K / 200.0),
}


def _get(module, ref):
    """A data constant, or one leg of a dict-valued constant."""
    if isinstance(ref, tuple):
        return getattr(module, ref[0])[ref[1]]
    return getattr(module, ref)


def test_every_table_row_is_modelled_or_out_of_scope() -> None:
    """Every row of the tuning table is accounted for: a modelled loop or a declared exclusion."""
    assert set(ROWS) | {"LIC-329503", "LIC-329504"} == set(TABLE)
    assert not (set(TABLE) & OUT_OF_SCOPE)


@pytest.mark.parametrize("tag", sorted(ROWS))
def test_loop_runs_its_table_row(tag: str) -> None:
    """Each modelled loop runs its table row: the integral time as printed, and the gain as
    printed or per cent of span (decision 10, decision 77)."""
    gain, ti_s = TABLE[tag]
    module, kc_ref, ti_ref, relation = ROWS[tag]
    assert _get(module, ti_ref) == pytest.approx(ti_s, rel=1e-12)
    expected = gain if relation == "table" else gain * relation
    assert _get(module, kc_ref) == pytest.approx(expected, rel=1e-9)


def test_derivative_is_the_tables() -> None:
    """The table's TD is 0 or -1 (no derivative) on every modelled row but LIC-322501's 1.0 s,
    which runs behind its 1.0 s filter (decision 77). The built plant's loops were read in session
    154: none runs a derivative but LIC-322501."""
    assert unit_322e001.LIC_322501_TD_S == 1.0
    assert unit_322e001.LIC_322501_TF_S == 1.0


def test_steam_drum_level_loops_run_their_rows() -> None:
    """LIC-329503 and LIC-329504 run their rows through ``LIC_TUNING`` (no ``_KC`` constant)."""
    for tag in ("LIC-329503", "LIC-329504"):
        assert unit_329_network.LIC_TUNING[tag] == pytest.approx(TABLE[tag])


# --------------------------------------------------------------------------------------------
# 2. Spans, against Uhde's loop summaries, line D07, read on the page image (session 154).
# (constant, module, document, PDF page, lower, upper)
# --------------------------------------------------------------------------------------------

SPANS = [
    ("PT_324203_SPAN_BAR", unit_324, "UD-MR-324-EC-0001", 29, -1.0, 1.0),
    ("PT_324202_SPAN_BAR", unit_324, "UD-MR-324-EC-0001", 27, -1.0, 0.0),
    ("TT_324001_SPAN_C", unit_324, "UD-MR-324-EC-0001", 38, 0.0, 160.0),
    ("PT_328203_SPAN_BAR", unit_328c003, "UD-MR-328-EC-0001", 51, 0.0, 40.0),
    ("FT_329402_SPAN_KGH", unit_328c003, "UD-MR-329-EC-0001", 13, 0.0, 1800.0),
    ("FT_329401_SPAN_KGH", unit_328c004, "UD-MR-329-EC-0001", 10, 0.0, 12000.0),
    ("PT_329205_SPAN_BAR", unit_329_network, "UD-MR-329-EC-0001", 106, 0.0, 16.0),
    ("PT_323203_SPAN_BAR", unit_323e011, "UD-MR-323-EC-0001", 88, 0.0, 1.0),
    ("FT_328405_SPAN_M3H", unit_328d003, "UD-MR-328-EC-0001", 25, 0.0, 2.3),
    ("FT_329409_SPAN_M3H", unit_329_ccw, "UD-MR-329-EC-0001", 18, 0.0, 500.0),
    # Session 156 (As-Built Part CLXVIII), read on the page image.
    ("PT_329202_SPAN_BAR", unit_323c003, "UD-MR-329-EC-0001", 100, 0.0, 6.0),
    ("TT_324002_SPAN_C", unit_324, "UD-MR-324-EC-0001", 39, 0.0, 160.0),
    ("FT_323418_SPAN_M3H", unit_323e011, "UD-MR-323-EC-0001", 29, 0.0, 10.0),
    ("FT_324401_SPAN_M3H", unit_323d002, "UD-MR-324-EC-0001", 11, 0.0, 110.0),
    ("ST_323901_SPAN_RPM", unit_323e003, "UD-MR-323-EC-0001", 138, 0.0, 145.0),
    ("SI_321950_SPAN_RPM", unit_321, "UD-MR-321-EC-0001", 70, 0.0, 180.0),
    ("FY_321404_SPAN", unit_321, "UD-MR-321-EC-0001", 8, 0.0, 4.0),
]


@pytest.mark.parametrize("name, module, doc, page, lo, hi", SPANS,
                         ids=[s[0] for s in SPANS])
def test_span_is_the_loop_summary_range(name, module, doc, page, lo, hi) -> None:
    """The span the loop's gain is divided by is the transmitter's calibrated range."""
    assert getattr(module, name) == pytest.approx(hi - lo, rel=1e-12), (doc, page)


#: Level transmitters (session 156): (span constant [m], density constant [kg/m3] or None, module,
#: document, PDF page, line B44's nozzle distance [mm], line D09's density [kg/m3] or None).
LEVEL_SPANS = [
    ("LT_322502_SPAN_M", None, unit_322c001, "UD-MR-322-EC-0001", 68, 800.0, None),
    ("LT_323501_SPAN_M", None, unit_323c003, "UD-MR-323-EC-0001", 65, 2000.0, None),
    ("LT_323502_SPAN_M", None, unit_323e003, "UD-MR-323-EC-0001", 67, 1910.0, None),
    ("LT_323503_SPAN_M", "LT_323503_RHO_KGM3", unit_323e011, "UD-MR-323-EC-0001", 68, 1310.0, 1065.0),
    ("LT_323505_SPAN_M", None, unit_323, "UD-MR-323-EC-0001", 71, 2900.0, None),
    ("LT_328501_SPAN_M", None, unit_328d001, "UD-MR-328-EC-0001", 39, 1510.0, None),
    ("LT_328503_SPAN_M", "LT_328503_RHO_KGM3", unit_328c002, "UD-MR-328-EC-0001", 41, 1200.0, 923.0),
    ("LT_328504_SPAN_M", "LT_328504_RHO_KGM3", unit_328c003, "UD-MR-328-EC-0001", 43, 1000.0, 908.0),
    ("LT_328505_SPAN_M", "LT_328505_RHO_KGM3", unit_328c004, "UD-MR-328-EC-0001", 45, 1000.0, 923.0),
]


@pytest.mark.parametrize("name, rho, module, doc, page, b44_mm, d09", LEVEL_SPANS,
                         ids=[s[0] for s in LEVEL_SPANS])
def test_level_span_is_the_tap_distance(name, rho, module, doc, page, b44_mm, d09) -> None:
    """A level loop's 0-100 % spans its transmitter's taps: the span in metres is line B44's
    nozzle distance, and the density that makes it kilograms is line D09's."""
    assert getattr(module, name) == pytest.approx(b44_mm / 1000.0, rel=1e-12), (doc, page)
    if rho is not None:
        assert getattr(module, rho) == d09, (doc, page)


def test_lt_323507_density_is_its_d09() -> None:
    """LT-323507 is a DP cell on chemical seals: its summary prints no B44, a 0-100 % range and D09
    1151 kg/m3 (UD-MR-323-EC-0001, PDF p. 74). The level's span is 323D002's Compartment I volume
    on that density, the PFD's (As-Built §CLXVIII.4)."""
    from ureasim.data.design_point import R323_D002_RHO
    assert R323_D002_RHO == 1151.0


def test_fic_328404_keeps_its_faceplate_range() -> None:
    """FT-328404's loop summary prints 0-5 m3/h (UD-MR-328-EC-0001, PDF p. 23); the DCS
    faceplate's 0-8.0 m3/h is decided (decisions 76 and 77's class). The audit leaves it."""
    assert unit_328d001.FT_328404_SPAN_M3H == 8.0


#: Vessel dimensions (session 156, B-163's row 1), read on the datasheet's page image:
#: (constant, module, document, page, value as printed [m]). `References/Datasheets/<file>`.
DIMENSIONS = [
    ("LIQ_H_M", unit_322r001, "322R001 Datasheet", 6, 25.000),           # T.L. to T.L.
    ("ID_MM", unit_322r001, "322R001 Datasheet", 3, 2950.0),             # line 21, mm
    ("LT_SPAN_M", unit_322r001, "322R001 Datasheet", 6, 1.500),          # LT-322504's span
    ("C002_ID_M", unit_328c002, "328C002 328C004 Datasheet", 2, 1.250),  # line 27
    ("C002_SHELL_M", unit_328c002, "328C002 328C004 Datasheet", 2, 10.470),
    ("C002_H_NLL_M", unit_328c002, "328C002 328C004 Datasheet", 7, 1.150),   # 725 + 425
    ("LT_328503_TAP_LO_M", unit_328c002, "328C002 328C004 Datasheet", 6, 0.300),  # N7B 13 330 - T.L. 13 030
    ("C004_ID_M", unit_328c004, "328C002 328C004 Datasheet", 3, 1.250),
    ("C004_SHELL_M", unit_328c004, "328C002 328C004 Datasheet", 3, 13.030),
    ("C004_H_NLL_M", unit_328c004, "328C002 328C004 Datasheet", 7, 0.920),   # 510 + 410
    ("LT_328505_TAP_LO_M", unit_328c004, "328C002 328C004 Datasheet", 6, 0.210),  # N11B
    ("C003_ID_M", unit_328c003, "328C003 Datasheet", 2, 1.950),          # As-Built §CXXXVIII.2
    ("C003_SHELL_M", unit_328c003, "328C003 Datasheet", 2, 20.850),
    ("C001_ID_UP_M", unit_322c001, "322C001 Database", 2, 0.576),       # lines 27-28
    ("C001_SHELL_UP_M", unit_322c001, "322C001 Database", 2, 1.900),
    ("C001_ID_LO_M", unit_322c001, "322C001 Database", 2, 0.922),
    ("C001_SHELL_LO_M", unit_322c001, "322C001 Database", 2, 4.150),
    ("LT_322502_TAP_LO_M", unit_322c001, "322C001 Database", 5, 0.200),  # N9B above the bottom
    ("E006_AREA_M2", unit_322e006, "322E006 Database", 2, 6.44),          # line 3, m2
    ("F010_ID_M", unit_323, "323F010 Datasheet", 2, 3.478),             # lines 21-22
    ("F010_SHELL_M", unit_323, "323F010 Datasheet", 2, 2.437),
    ("F004_ID_M", unit_323e011, "323F004 Datasheet", 2, 1.384),
    ("F004_SHELL_M", unit_323e011, "323F004 Datasheet", 2, 1.800),
    ("D001_VOL_M3", unit_323e003, "323D001 Datasheet", 2, 11.10),         # line 19, m3
    ("C005_ID_M", unit_323c005, "323C005 Database", 2, 1.180),            # line 27
    ("D011_ID_M", unit_323e011, "UD-AU-323-EC-0006", 2, 1.334),           # lines 21-22
    ("D011_SHELL_M", unit_323e011, "UD-AU-323-EC-0006", 2, 1.800),
    ("E011_SHELL_ID_M", unit_323e011, "UD-AU-323-EC-0010", 2, 0.800),     # line 42
    ("E011_TUBE_L_M", unit_323e011, "UD-AU-323-EC-0010", 2, 5.900),       # line 35, eff.
    ("E011_N_TUBES", unit_323e011, "UD-AU-323-EC-0010", 2, 382),          # line 34
    ("E011_TUBE_OD_M", unit_323e011, "UD-AU-323-EC-0010", 2, 0.025),      # line 36
    ("D002_DLL_M", unit_323d002, "UD-AU-323-TL-0001", 1, 4.95),           # design data, note 14
    ("D002_REF_EL_M", unit_323d002, "UD-AU-323-TL-0001", 1, 0.800),       # ref. level +800
    ("F001_VOL_M3", unit_324, "UD-AU-324-DZ-0006-001", 1, 70.5),         # nominal volume, body
    ("D001_ID_M", unit_329_network, "UD-AU-322-EC-0009", 2, 3.470),       # 322D001A / B
    ("D001_CYL_M", unit_329_network, "UD-AU-322-EC-0009", 2, 5.300),
    ("D005_ID_M", unit_329_network, "329D005 Datasheet", 2, 1.760),
    ("D005_LEN_M", unit_329_network, "329D005 Datasheet", 2, 5.000),
    ("D005_CAP_M3", unit_329_network, "UD-AU-329-DZ-0001-015", 9, 13.80),  # 13 835 l, new
    ("D009_ID_M", unit_329_network, "329D009 datasheet", 2, 1.776),
    ("D009_LEN_M", unit_329_network, "329D009 datasheet", 2, 2.600),
    ("V_R001_M3", unit_322_loop, "UD-AU-322-DZ-0006-003, read in session 40", 0, 185.4),  # no page
]


def test_stripper_bundle_is_resta_6355() -> None:
    """322E001's 2,950-tube replacement as As-Built §LXXXVII.1 read it (decision 154): Resta 6355-A1
    (tubes, 31 x 2.5 mm, 6.000 m), the GA (1 724 m2, 28.83 m3 tube side), 6355-A9 (channel 2 425 mm)."""
    b = unit_322e001_bundle.BUNDLE
    assert (b.n_tubes, b.tube_od_m, b.tube_wall_m, b.tube_l_eff_m) == (2950, 0.031, 0.0025, 6.000)
    assert (b.surface_m2, b.tube_side_m3) == (1724.0, 28.83)
    assert b.sump_area_m2 == pytest.approx(math.pi * 0.25 * 2.425 ** 2, rel=1e-12)


@pytest.mark.parametrize("name, module, doc, page, value", DIMENSIONS,
                         ids=[d[0] for d in DIMENSIONS])
def test_dimension_is_the_datasheets(name, module, doc, page, value) -> None:
    """A holdup, level or volume constant is the vessel's datasheet dimension."""
    assert getattr(module, name) == pytest.approx(value, rel=1e-12), (doc, page)


# --------------------------------------------------------------------------------------------
# 3. Residence times.
# --------------------------------------------------------------------------------------------

def test_reactor_residence_is_span_volume_over_pfd_207() -> None:
    """322R001's design residence: its measured span volume over PFD 207's flow on its density (the PFD
    prints 228.5 m3/h), about
    44.9 minutes (datasheet geometry, `unit_322r001`)."""
    assert unit_322r001.VDOT_DES_M3H == pytest.approx(228.5, rel=1e-3)
    assert unit_322r001.TAU_TOT_MIN == pytest.approx(
        unit_322r001.V_SPAN_M3 / unit_322r001.VDOT_DES_M3H * 60.0, rel=1e-12)
    assert 44.0 < unit_322r001.TAU_TOT_MIN < 46.0


def test_hydrolyser_residence_is_the_licensors_hour() -> None:
    """328C003 holds its design feed an hour (V1's R328_AI701_TAU_S), inside the vessel's
    1 950 mm x 20 850 mm shell: the licensor's "nearly one hour", the column nearly flooded."""
    assert unit_328c003.C003_TAU_DES_S == 3600.0
    shell_m3 = math.pi / 4.0 * 1.950 ** 2 * 20.850
    assert unit_328c003.C003_VOL_M3 == pytest.approx(shell_m3, rel=1e-6)
    assert 0.6 < unit_328c003.C003_M_DES_KG / unit_328c003.C003_FULL_KG < 1.0



#: Decision 328: each tag, the packet path its console boxes bind, and the line it sits on in
#: UD-MR-323-EC-0001 rev 01 (PDF page, read on the page image) and P&ID 103/1.
POSITIONS = {
    "TT-323005": ("LPCC_3232.E003.TT_323005", "100-GCB4-323204, 323D001's gas outlet", 147),
    "TT-323010": ("ABSORB_328.C001.TT_323010", "150-AW4-322101, 322C001's bottoms (PFD 756)", 152),
    "TT-323014": ("RECIRC_323.F004.TT_323014", "150-US4-323253, 323F004's liquor outlet", 159),
    # Session 156 (As-Built §CLXVIII.4), units 324, 328 and 335, UD-MR-3xx-EC-0001 read on the image.
    "TT-328006": ("DESORB_328.C004.TT_328006", "100-CPP3-328102, CPP out of 328E007 (328 p. 67)", 67),
    "TT-329007": ("DESORB_328.D001.TT_329007", "250-WR1-329157, WR from 328E004 (329 p. 169)", 169),
    "FT-335401": ("EVAP_324.E003.FT_335401", "80-US12-335114, US to 335R001A / B (335 p. 31)", 31),
    "TIC-328002": ("DESORB_328.D001.TIC_328002.pv", "100-ACA5-328022, 328P002A / B suction (328 p. 63)", 63),
    # PIC-328202's tap is on 328C002's AW feed (3.5 bar a); `Mapping of Desorber Hydrolyzer unit.md`:
    # it "indicates and controls pressure in 328C002", the state the loop reads.
    "PIC-328202": ("DESORB_328.D001.PIC_328202.pv", "100-AW4-328066, AW to 328C002, 3.5 bar a (328 p. 49)", 49),
    # FT-328401 on 328P002's discharge; the same mapping puts it on stream 776 to 323E003.
    "FT-328401": ("DESORB_328.D001.flow776_m3h", "80-ACA3-328023, 328P002A / B discharge (328 p. 20)", 20),
    "LT-328507": ("ABSORB_328.D003.LT_328507_open_loop", "328D003, the NH3 water tank (328 p. 47)", 47),
    # V1's binds (overlays.js), kept: each stage is one pressure node, so the sibling's key holds
    # the same value (PT-324201 on 324F001, p. 26; PT-324204 on 324F003, p. 31).
    "PT-324201": ("EVAP_324.E001.PT_324202", "324F001, the first stage's separator (324 p. 26)", 26),
    "PT-324204": ("EVAP_324.E003.PT_324203", "324F003, the second stage's separator (324 p. 31)", 31),
}


@pytest.mark.parametrize("tag", sorted(POSITIONS))
def test_indicator_binds_the_state_on_its_line(tag: str) -> None:
    """Every console box with a listed tag reads the unit whose line the loop summary puts the
    transmitter on, and each is drawn at least once."""
    from ureasim.data import screen_layout

    binds = [e["bind"] for els in screen_layout.OVERLAYS.values() for e in els
             if e.get("tag") == tag]
    assert binds and set(binds) == {POSITIONS[tag][0]}


# --------------------------------------------------------------------------------------------
# 5. The PFD values held in dicts and dataclasses (session 156, B-163's row 1), against the 1750
#    MTPD stream table as printed: liquid rows mass per cent, vapour rows mole per cent.
# --------------------------------------------------------------------------------------------

#: (module, constant, key or None, PFD stream, the stream's component rows as printed [%]).
#: 743's row is not pinned under 744: `console_packet.STREAM_PCT["744"]` carries PFD 743's
#: composition, V1's registry row (As-Built §CLXVIII.6), raised under B-163.
COMPOSITIONS = [
    (desorption_train, 'W_S738', None, '738', {'CO2': 3.71, 'H2O': 90.24, 'NH3': 5.23, 'Urea': 0.82}),
    (desorption_train, 'W_S775', None, '775', {'CO2': 23.63, 'H2O': 47.1, 'NH3': 29.2, 'Urea': 0.07}),
    (desorption_train, 'W_S743', None, '743', {'CO2': 0.11, 'H2O': 98.5, 'NH3': 0.63, 'Urea': 0.76}),
    (desorption_train, 'W_S747', None, '747', {'CO2': 0.02, 'H2O': 99.02, 'NH3': 0.97}),
    (unit_322c001, 'W_S755', None, '755', {'CO2': 3.81, 'H2O': 91.13, 'NH3': 4.17, 'Urea': 0.89}),
    (unit_323, 'W_S319_TAB', None, '319', {'Biuret': 0.37, 'CO2': 0.66, 'H2O': 26.35, 'NH3': 0.88, 'Urea': 71.74}),
    (unit_323, 'W_S331', None, '331', {'Biuret': 0.41, 'H2O': 55.0, 'HCHO': 0.23, 'Urea': 44.37}),
    (unit_323, 'W_S317', None, '317', {'Biuret': 0.42, 'CO2': 0.02, 'H2O': 19.47, 'HCHO': 0.00797, 'NH3': 0.08, 'Urea': 80.0}),
    (unit_323c003, 'S208_MASS_PCT', None, '208', {'Biuret': 0.24, 'CO2': 10.28, 'H2O': 25.68, 'N2': 0.02, 'NH3': 7.92, 'O2': 0.00498, 'Urea': 55.85}),
    (unit_323c003, 'W_S314_TAB', None, '314', {'Biuret': 0.36, 'CO2': 1.05, 'H2O': 27.72, 'NH3': 2.13, 'Urea': 68.74}),
    (unit_323c005, 'PFD_341_MOL_PCT', None, '341', {'CO2': 1.17, 'H2O': 8.21, 'N2': 68.04, 'NH3': 5.05, 'O2': 17.53}),
    (unit_323c005, 'PFD_702_MOL_PCT', None, '702', {'CO2': 0.14, 'H2O': 6.35, 'N2': 3.3, 'NH3': 89.4, 'O2': 0.81}),
    (unit_323c005, 'PFD_703_MOL_PCT', None, '703', {'CO2': 1.47, 'H2O': 93.78, 'N2': 0.08, 'NH3': 4.45, 'O2': 0.02, 'Urea': 0.2}),
    (unit_323c005, 'PFD_708_MOL_PCT', None, '708', {'CO2': 0.46, 'H2O': 91.45, 'N2': 4.68, 'NH3': 2.17, 'O2': 1.24}),
    (unit_322e003, 'WASH_MASSPCT', None, '308', {'CO2': 38.49, 'H2O': 30.83, 'NH3': 30.61, 'Urea': 0.07}),
    (unit_322e003, 'OFFGAS_MOLPCT', None, '204', {'CH4': 5.93, 'CO2': 2.22, 'H2': 3.14, 'H2O': 0.26, 'N2': 68.81, 'NH3': 8.26, 'O2': 11.39}),
    (unit_323e003, 'W_308', None, '308', {'CO2': 38.49, 'H2O': 30.83, 'NH3': 30.61, 'Urea': 0.07}),
    (unit_323e003, 'W_718B', None, '718B', {'CO2': 17.38, 'H2O': 57.24, 'NH3': 25.21, 'Urea': 0.18}),
    (unit_323e003, 'W_776', None, '776', {'CO2': 23.63, 'H2O': 47.1, 'NH3': 29.21, 'Urea': 0.06}),
    (unit_323e003, 'W_734', None, '734', {'CO2': 3.71, 'H2O': 90.24, 'NH3': 5.23, 'Urea': 0.82}),
    (unit_324, 'W_S401_TAB', None, '401', {'Biuret': 0.69, 'H2O': 4.97, 'HCHO': 0.00948, 'NH3': 0.03, 'Urea': 94.31}),
    (unit_324, 'W_S402_TAB', None, '402', {'Biuret': 0.85, 'H2O': 1.39, 'HCHO': 0.0099, 'NH3': 0.04, 'Urea': 97.71}),
    (unit_328d001, 'W786_DES', None, '786', {'CO2': 0.61, 'H2O': 6.31, 'NH3': 93.08}),
    (unit_335, 'W_697', None, '697', {'H2O': 15.0, 'HCHO': 60.0, 'Urea': 25.0}),
    (unit_322f001, 'MOTIVE_MASS_PCT', None, '113', {'CH4': 0.15, 'H2': 0.01, 'H2O': 0.08, 'N2': 0.04, 'NH3': 99.67}),
    (unit_320, 'CO2_FEED_MOLFRAC', None, '107', {'CO2': 95.24, 'H2O': 0.61, 'N2': 3.55, 'O2': 0.6}),
    (console_packet, 'STREAM_PCT', '341', '341', {'CO2': 1.17, 'H2O': 8.21, 'N2': 68.04, 'NH3': 5.05, 'O2': 17.53}),
    (console_packet, 'STREAM_PCT', '343', '343', {'CO2': 3.71, 'H2O': 90.24, 'NH3': 5.23, 'Urea': 0.82}),
    (console_packet, 'STREAM_PCT', '702', '702', {'CO2': 0.14, 'H2O': 6.35, 'N2': 3.3, 'NH3': 89.4, 'O2': 0.81}),
    (console_packet, 'STREAM_PCT', '703', '703', {'CO2': 1.47, 'H2O': 93.78, 'N2': 0.08, 'NH3': 4.45, 'O2': 0.02, 'Urea': 0.2}),
    (console_packet, 'STREAM_PCT', '705', '705', {'CO2': 0.82, 'H2O': 96.77, 'N2': 0.07, 'NH3': 2.07, 'O2': 0.02, 'Urea': 0.25}),
    (console_packet, 'STREAM_PCT', '708', '708', {'CO2': 0.46, 'H2O': 91.45, 'N2': 4.68, 'NH3': 2.17, 'O2': 1.24}),
    (console_packet, 'STREAM_PCT', '709', '709', {'CO2': 3.54, 'H2O': 87.58, 'N2': 0.33, 'NH3': 7.48, 'O2': 0.09, 'Urea': 0.98}),
    (console_packet, 'STREAM_PCT', '714', '714', {'CO2': 3.88, 'H2O': 87.98, 'N2': 0.61, 'NH3': 7.37, 'O2': 0.16}),
    (console_packet, 'STREAM_PCT', '717', '717', {'CO2': 2.22, 'H2O': 89.93, 'N2': 5.05, 'NH3': 1.49, 'O2': 1.34}),
    (console_packet, 'STREAM_PCT', '719', '719', {'CO2': 3.5, 'H2O': 91.75, 'NH3': 4.08, 'Urea': 0.66}),
    (console_packet, 'STREAM_PCT', '720', '720', {'CO2': 3.92, 'H2O': 88.73, 'NH3': 3.68, 'Urea': 3.68}),
    (console_packet, 'STREAM_PCT', '721', '721', {'CO2': 8.54, 'H2O': 84.87, 'NH3': 6.59}),
    (console_packet, 'STREAM_PCT', '755', '755', {'CO2': 3.81, 'H2O': 91.13, 'NH3': 4.17, 'Urea': 0.89}),
    (console_packet, 'STREAM_PCT', '756', '756', {'CO2': 3.79, 'H2O': 91.18, 'NH3': 4.2, 'Urea': 0.84}),
    (console_packet, 'STREAM_PCT', '759', '759', {'CO2': 2.27, 'H2O': 96.31, 'NH3': 1.42}),
    (console_packet, 'STREAM_PCT', '783', '783', {'N2': 79.06, 'O2': 20.94}),
    (console_packet, 'STREAM_PCT', '784', '784', {'N2': 79.06, 'O2': 20.94}),
    (console_packet, 'STREAM_PCT', '797', '797', {'CH4': 6.47, 'CO2': 0.05, 'H2': 3.43, 'H2O': 2.28, 'N2': 75.15, 'NH3': 0.18, 'O2': 12.44}),
    (unit_324_train, 'PFD_324_MOL_PCT', '703', '703', {'CO2': 1.47, 'H2O': 93.78, 'N2': 0.08, 'NH3': 4.45, 'O2': 0.02, 'Urea': 0.2}),
    (unit_324_train, 'PFD_324_MOL_PCT', '706', '706', {'CO2': 3.81, 'H2O': 29.39, 'N2': 38.64, 'NH3': 17.91, 'O2': 10.26}),
    (unit_324_train, 'PFD_324_MOL_PCT', '709', '709', {'CO2': 3.54, 'H2O': 87.58, 'N2': 0.33, 'NH3': 7.48, 'O2': 0.09, 'Urea': 0.98}),
    (unit_324_train, 'PFD_324_MOL_PCT', '712', '712', {'CO2': 13.59, 'H2O': 57.87, 'N2': 2.14, 'NH3': 25.84, 'O2': 0.57}),
    (unit_324_train, 'PFD_324_MOL_PCT', '714', '714', {'CO2': 3.88, 'H2O': 87.98, 'N2': 0.61, 'NH3': 7.37, 'O2': 0.16}),
    (unit_324_train, 'PFD_324_MOL_PCT', '715', '715', {'CO2': 17.22, 'H2O': 21.22, 'N2': 39.48, 'NH3': 11.63, 'O2': 10.45}),
    (unit_324_train, 'PFD_324_MOL_PCT', '717', '717', {'CO2': 2.22, 'H2O': 89.93, 'N2': 5.05, 'NH3': 1.49, 'O2': 1.34}),
    (unit_324_train, 'PFD_324_MOL_PCT', '722', '722', {'CO2': 14.33, 'H2O': 15.15, 'N2': 54.44, 'NH3': 1.66, 'O2': 14.42}),
]


@pytest.mark.parametrize("module, name, key, stream, printed", COMPOSITIONS,
                         ids=[f"{c[1]}[{c[2]}]" if c[2] else c[1] for c in COMPOSITIONS])
def test_composition_is_the_pfds(module, name, key, stream, printed) -> None:
    """A composition literal is its PFD row: as printed, or normalised to fractions."""
    got = getattr(module, name)
    got = dict(got[key] if key is not None else got)
    got = {k: v for k, v in got.items() if v}
    # The liquor model carries no inerts: 208's dissolved N2 / O2 (0.02 / 0.005 %) are left out of
    # its literal, the only row that omits a printed component.
    if stream == "208":
        printed = {k: v for k, v in printed.items() if k not in ("N2", "O2")}
    assert set(got) == set(printed), stream
    total = sum(printed.values())
    scale = 1.0 / total if abs(sum(got.values()) - 1.0) < 1e-6 else 1.0
    for k, v in printed.items():
        assert got[k] == pytest.approx(v * scale, rel=1e-9), (stream, k)


def test_the_reactor_vectors_are_pfd_207_and_203() -> None:
    """322R001's overflow is PFD 207 (8 426.28 kmol/h, 226 151 kg/h) and its off-gas PFD 203
    (963.85 kmol/h), within the PFD's own rounding."""
    mw = {"Urea": 60.056, "Biuret": 103.081, "NH3": 17.0304, "CO2": 44.0098, "H2O": 18.0152,
          "N2": 28.0134, "O2": 31.9988, "CH4": 16.043, "H2": 2.0158}
    ov = unit_322r001.OVERFLOW_DES_KMOLH
    assert sum(ov.values()) == pytest.approx(8426.28, rel=2e-4)
    assert sum(n * mw[k] for k, n in ov.items()) == pytest.approx(226151.0, rel=2e-4)
    assert sum(unit_322r001.OFFGAS_DES_KMOLH.values()) == pytest.approx(963.85, rel=2e-4)


#: 324E002 / 005 / 006 / 007 at design: (inlet, condensate, vent [kg/h], hot in, hot out [C], the
#: PFD streams 703 / 709 / 714 / 717, 719 / 720 / 721 / 759, 706 / 712 / 715 / 722; cooling water
#: [kg/h], in, out [C], PFD 1014 to 1021), then the datasheet's lines 25, 34, 35, 42 and 36
#: (`References/Datasheets/324E00x Datasheet.pdf`, p. 2, read on the image). Line 42 prints 1850 and 925
#: in its inside column and 550 and 324 in its outside column; ``shell_id_mm`` has no consumer.
VACUUM_CONDENSERS = {
    "324E002": (26840.0, 26768.0, 72.0, 116.0, 45.0, 1_591_000.0, 30.0, 40.0,
                1079.0, 2329, 5900.0, 1850.0, 25.0, 1.6),
    "324E005": (3342.0, 2758.0, 584.0, 140.0, 40.0, 415_000.0, 30.0, 34.0,
                187.0, 486, 4900.0, 925.0, 25.0, 1.6),
    "324E006": (1804.0, 1763.0, 41.0, 104.0, 41.0, 208_000.0, 30.0, 35.0,
                56.5, 250, 3600.0, 550.0, 20.0, 2.0),
    "324E007": (221.0, 190.0, 31.0, 120.0, 55.0, 23_000.0, 30.0, 35.0,
                11.0, 70, 2500.0, 324.0, 20.0, 2.0),
}


@pytest.mark.parametrize("tag", sorted(VACUUM_CONDENSERS))
def test_vacuum_condenser_is_its_pfd_and_datasheet(tag) -> None:
    r = unit_324_train.VACUUM_CONDENSERS[tag]
    got = (r.inlet_kgh, r.condensate_kgh, r.vent_kgh, r.hot_in_c, r.hot_out_c, r.cw_flow_kgh,
           r.cw_in_c, r.cw_out_c, r.area_m2, r.tube_count, r.tube_length_mm, r.shell_id_mm,
           r.tube_od_mm, r.tube_wall_mm)
    assert got == VACUUM_CONDENSERS[tag]


@pytest.mark.parametrize("tag, latch", [("HS-335201A", "35_4"), ("HS-335201B", "35_1")])
def test_hs_335201_overrides_the_trip_its_documents_name(tag, latch) -> None:
    """HS-335201A / B are DCS-software keyswitches with no loop-summary page. UD-MR-324-FF-0002
    p. 2 and the Trip 35 master (As-Built §CXVI.4, §CXXIII.6): A overrides trip 35.4 on
    LV-324501A and PIC-335201's clamp, B trip 35.1 on LV-324501B and LIC-324501's."""
    from ureasim.data import screen_layout
    els = [e for els in screen_layout.OVERLAYS.values() for e in els if e.get("tag") == tag]
    assert els and all(e["cmd"] == tag and e["latch"] == latch for e in els)
    assert all(f"LV-324501{tag[-1]}" in e["note"] for e in els)


def test_the_registry_states_are_the_pfds() -> None:
    """`console_packet.STREAM_STATES` (temperature, pressure, density), `CW_MAIN`, and the vacuum
    train's molar totals and air molar mass are the PFD's rows as printed (As-Built §CLXVIII.6)."""
    from ureasim.data import console_packet as cp
    pfd = {  # stream: (temperature [C], pressure [bar a], effective density [kg/m3])
        "341": (43.0, 1.0, 1.06), "343": (56.0, 1.0, 992.2), "702": (45.0, 1.0, 0.69),
        "703": (116.0, 0.3, 0.19), "705": (130.0, 0.3, 0.18), "706": (45.0, 0.3, 0.28),
        "708": (121.0, 1.0, 0.59), "709": (140.0, 0.1, 0.07), "712": (40.0, 0.1, 0.1),
        "714": (104.0, 0.3, 0.21), "715": (41.0, 0.3, 0.35), "717": (120.0, 1.0, 0.61),
        "719": (45.0, 0.3, 999.1), "720": (40.0, 0.1, 1014.0), "721": (41.0, 0.3, 1036.0),
        "722": (55.0, 1.0, 1.08), "744": (44.0, 1.0, 1002.0), "755": (40.0, 3.9, 1005.0),
        "756": (43.0, 3.9, 1003.0), "759": (55.0, 1.0, 989.1), "783": (32.0, 1.0, 1.15),
        "784": (32.0, 1.0, 1.15), "797": (46.0, 3.9, 3.94), "924": (146.0, 4.1, 2.2),
        "927": (146.0, 4.1, 2.2), "929": (146.0, 4.1, 2.2), "954": (46.0, 12.0, 990.32),
    }
    assert set(cp.STREAM_STATES) == set(pfd)
    for s, (t, p, rho) in cp.STREAM_STATES.items():
        assert (t in (None, pfd[s][0]), p == pfd[s][1], rho in (None, pfd[s][2])) == (True,) * 3, s
    assert cp.CW_MAIN == {"1001": (4_847_000.0, 30.0, 4.7), "1051": (4_865_000.0, 39.0, 2.2)}
    assert {k: v for k, v in unit_324_train.VAC_PFD_KMOLH.items()} == {
        "703": 1454.67, "709": 172.98, "714": 94.76, "717": 11.46}
    assert unit_324_train.VAC_AIR_MW == 28.85


# --------------------------------------------------------------------------------------------
# 6. Equipment role (session 156, B-163's row 2): each of the registry's 55 streams' source and
#    destination, as the built packet publishes them, against PFD No. 20's drawing (the synthesis
#    loop, read on the image: 107, 113, 116, 201, 202 / 205, 203, 204, 206, 207, 208, 217, the
#    shell's STLS / CPL), the `References` mapping narratives (the numbered streams) and the PFD
#    table's cooling-water rows (1014 to 1021: the even stream at 30 C is the supply); 703 = 705 +
#    790 and 343 = 756 + 702 + 708 - 341 on the PFD's own flows (As-Built §CLXVIII.7).
# --------------------------------------------------------------------------------------------

#: Registry id: (source, destination), as `engine/packet/streams.py` writes them.
REGISTRY_FROM_TO = {
    'NH3_FEED': ('309E005', '321D003'),
    'PUMP_SUCT': ('321D003', '321P002 A/B'),
    'HP_DISCH': ('321P002 A/B', '322F001'),
    'CARB_RECYCLE': ('322E003', '322F001'),
    'EJ_DISCH': ('322F001', '322E002'),
    'CO2_FEED': ('320K002', '322E001'),
    'STRIP_TOP': ('322E001', '322E002'),
    'STRIP_BOT': ('322E001', 'LV-322501'),
    'HPCC_PROD': ('322E002', '322R001'),
    'HPCC_STEAM': ('322E002 shell', 'LP header'),
    'HPCC_COND': ('322D001 A/B', '322E002 shell'),
    'REACT_OVERFLOW': ('322R001', '322E001'),
    'REACT_OFFGAS': ('322R001', '322E003'),
    'SCRUB_OFFGAS': ('322E003', 'HV-322604'),
    'SCRUB_OFFGAS_LP': ('HV-322604', '322C001'),
    'CCW_SUPPLY': ('329P006 A/B', '322E003'),
    'CCW_RETURN': ('322E003', '329P006 A/B'),
    'S0204': ('HV-322604', '322C001'),
    'S0341': ('323C005', '328V001'),
    'S0343': ('323C005', '328D003 Comp II'),
    'S0702': ('323D011', '323C005'),
    'S0703': ('705 + 790', '324E002'),
    'S0705': ('324F001', '324E002'),
    'S0706': ('324E002', '324F002'),
    'S0708': ('324F002', '323C005'),
    'S0709': ('324F003', '324E005'),
    'S0712': ('324E005', '324F004'),
    'S0714': ('324F004', '324E006'),
    'S0715': ('324E006', '324F005'),
    'S0717': ('324F005', '324E007'),
    'S0719': ('324E002', '328D003 Comp I'),
    'S0720': ('324E005', '328D003 Comp I'),
    'S0721': ('324E006', '328D003 Comp I'),
    'S0722': ('324E007', 'atmosphere'),
    'S0744': ('328D003 Comp I', '322P002'),
    'S0755': ('322E006', '322C001'),
    'S0756': ('322C001', '323C005'),
    'S0759': ('324E007', '328D003 Comp I'),
    'S0783': ('atmosphere', 'PV-324203'),
    'S0784': ('atmosphere', 'PV-324202'),
    'S0797': ('322C001', 'PV-322201'),
    'S0924': ('LP steam', '324F002'),
    'S0927': ('LP steam', '324F004'),
    'S0929': ('LP steam', '324F005'),
    'S0954': ('process-condensate header', '322C001'),
    'S1014': ('1001 header', '324E002'),
    'S1015': ('324E002', '1051 header'),
    'S1016': ('1001 header', '324E005'),
    'S1017': ('324E005', '1051 header'),
    'S1018': ('1001 header', '324E006'),
    'S1019': ('324E006', '1051 header'),
    'S1020': ('1001 header', '324E007'),
    'S1021': ('324E007', '1051 header'),
    'S1001': ('cooling towers', 'CW consumers'),
    'S1051': ('CW consumers', 'cooling towers'),
}


def test_registry_from_to_is_the_pfds() -> None:
    from ureasim.engine.packet import build_packet
    from ureasim.engine.plant import build_plant
    from ureasim.engine.scheduler import Scheduler

    sch, plant = build_plant()
    s = Scheduler(sch, plant)
    s.tick()
    packet = build_packet(plant, s.results, s.tears_read, sim_mode="x1", t_wall=1.0e9,
                          health={"ok": True})
    got = {k: (rec["src"], rec["dst"]) for k, rec in packet["STREAMS"].items()}
    assert len(got) == 55 and got == REGISTRY_FROM_TO


# --------------------------------------------------------------------------------------------
# 7. Equipment role of the items no registry stream reaches (session 156, B-163's row 2): each
#    process stream into or out of units 323's recirculation, 324E001 / E003 and the 328
#    desorption train, as the schedule wires it, against PFD No. 20, 21 and 22's drawings read on
#    the image (As-Built §CLXVIII.8). The key is the reading step and its input; the value the
#    producing step and its output (a tear resolved to its writer). The model's labels 317, 324
#    and 402 are PFD 315, 317 and 791 (§CLXVIII.8); the PFD's number is given in the comment.
# --------------------------------------------------------------------------------------------

#: (reader, input): (writer, output) — PFD stream.
ROLE_EDGES = {
    ("323C003", "drain_kgh"): ("322E001", "sump.drain_kgh"),        # 208 -> 311 / 301
    ("323F004", "drain_kgh"): ("323C003", "m_314_kgh"),             # 314
    ("323E003", "m_305_kgh"): ("323C003", "m_305_kgh"),             # 305
    ("323F010", "drain_kgh"): ("323F004", "m_319_kgh"),             # 319
    ("323E011", "m_701_kgh"): ("323F004", "m_701_kgh"),             # 701
    ("323D002", "drain_kgh"): ("323F010", "m_317_kgh"),             # 315
    ("324E002-E007", "m_790_kgh"): ("323F010", "pull_kgh"),         # 790
    ("324E001", "drain_kgh"): ("323D002", "m_324_kgh"),             # 317
    ("322E003", "m_308_kgh"): ("323E003", "m_308_kgh"),             # 308 -> 310
    ("323E011", "m_321_kgh"): ("323E003", "m_321_kgh"),             # 321
    ("323E003", "m_734_kgh"): ("328D003", "m_734_kgh"),             # 734 (decision 100)
    ("323E003", "m_776_kgh"): ("328D001", "m_776_kgh"),             # 776
    ("323E003", "m_718b_kgh"): ("323E011", "m_718b_kgh"),           # 718B
    ("328D001", "m_718a_kgh"): ("323E011", "m_718a_kgh"),           # 718A, to 328E004
    ("323E011", "m_786_kgh"): ("328D001", "m_786_kgh"),             # 786
    ("323E011", "m_402_kgh"): ("328D003", "m_791_kgh"),             # 791
    ("323C005", "m_702_kgh"): ("323E011", "m_702_kgh"),             # 702
    ("324E003", "feed_kgh"): ("324E001", "m_401_kgh"),              # 401
    ("328E007", "m_735_kgh"): ("328D003", "m_735_kgh"),             # 735
    ("328E007", "m_739_kgh"): ("328C004", "m_739_kgh"),             # 739
    ("328C002", "m_738_kgh"): ("328E007", "m_738_kgh"),             # 738
    ("328C002", "m_748_kgh"): ("328C003", "m_748_kgh"),             # 748
    ("328C002", "m_750_kgh"): ("328C004", "m_750_kgh"),             # 750
    ("328C003", "m_746_kgh"): ("328C002", "m_743_kgh"),             # 743 -> 328E021 -> 746
    ("328C004", "m_749_kgh"): ("328C003", "m_747_kgh"),             # 747 -> 328E021 -> 749
    ("328D001", "m_737_kgh"): ("328C002", "m_737_kgh"),             # 737, to 328E004
    ("328D001", "m_793_kgh"): ("328D003", "m_793_kgh"),             # 793, to 328E004
    ("328D003", "m_741_kgh"): ("328C004", "m_741_kgh"),             # 741 through 328E001
    ("328C002", "m_775_kgh"): ("328D001", "m_775_prev_kgh"),        # 775, a tick late
}


def test_role_edges_are_the_pfds() -> None:
    from ureasim.engine.plant import build_plant
    from ureasim.engine.schedule import Result, State, Tear

    sch, _ = build_plant()
    wiring = {s.unit: s.wiring for s in sch.steps}
    got = {}
    for (reader, name) in ROLE_EDGES:
        src = wiring[reader][name]
        if isinstance(src, Tear):
            src = sch.tear_writes[src.name]
        assert isinstance(src, (Result, State)), (reader, name, src)
        got[(reader, name)] = (src.unit, src.field)
    assert got == ROLE_EDGES
