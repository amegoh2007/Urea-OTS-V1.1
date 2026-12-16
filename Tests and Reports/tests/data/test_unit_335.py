"""AY-324701 on AC4's own formula (decision 332, As-Built Part CLXXII).

AC4 PC29.4.4 (UD-MR-G00-FF-0004 p. 180) computes AY-324701 from TT-324002 and PT-324204; it is
FFIC-335406's urea base (PC35.2.13, p. 264) and the console's PY-324701. V1 published its soft
sensor there, anchored on the PFD's urea strength: a decided divergence, both sides asserted.
"""

from __future__ import annotations

import math

import pytest

from ureasim.core.units_of_measure import ATM_BARA
from ureasim.data import unit_335 as u
from ureasim.data.unit_324 import E003_T_DES_C, E003_W_UREA_DES, F003_P_DES_BARA
from ureasim.engine.plant.evaporation import ay_324701_pct


def test_ac4s_formula_at_the_design():
    """140 C and 0.131 bar a: P_water 361.5 kPa, x_water 0.0449, AY 98.61 %, urea and biuret
    together; the design ratio 0.0049443 formaldehyde per urea, against 0.0049899 on V1's soft
    sensor's 97.71 %."""
    p_water = math.exp(u.AY_ANTOINE_A - u.AY_ANTOINE_B / (E003_T_DES_C + u.AY_ANTOINE_C))
    x = u.AY_X_COEFF * (u.AY_Q_STAGE2 * 100.0 * (F003_P_DES_BARA - ATM_BARA + u.AY_PT_OFFSET_BAR)
                        / p_water) ** u.AY_X_EXPONENT
    assert p_water == pytest.approx(361.5, abs=0.1)
    assert x == pytest.approx(0.0449, abs=1e-4)
    assert u.AY_324701_DES_PCT == u.ay_324701_ac4_pct(E003_T_DES_C, F003_P_DES_BARA)
    assert u.AY_324701_DES_PCT == pytest.approx(98.6101, abs=1e-4)
    assert u.AY_324701_SOFT_DES_PCT == 100.0 * E003_W_UREA_DES == pytest.approx(97.71, abs=1e-2)
    assert u.FFIC_335406_RAT_DES == pytest.approx(0.0049443, abs=1e-7)
    assert u.FFIC_335406_RAT_DES * u.AY_324701_DES_PCT == pytest.approx(
        u.UF_RATIO_DES * u.UF85_HCHO_FRACTION * 100.0, rel=1e-15)


def test_ac4s_formula_off_the_design():
    """The fit is a vacuum separator's: at 100 C and 1 bar a it reads 13.9 %, at 90 C negative
    (the dosing then takes no urea and doses nothing); a non-positive pressure, block .8's ERR,
    reads 0 %."""
    assert u.ay_324701_ac4_pct(100.0, 1.0) == pytest.approx(13.896, abs=1e-3)
    assert u.ay_324701_ac4_pct(90.0, 1.0) < 0.0
    assert u.ay_324701_ac4_pct(140.0, ATM_BARA - u.AY_PT_OFFSET_BAR) == 0.0
    assert u.ay_324701_ac4_pct(140.0, 0.10) > u.ay_324701_ac4_pct(140.0, 0.131)


def test_ac4s_ay_against_v1s_soft_sensor_decided_divergence():
    """Decision 332: the engine reads AC4's formula, which does not see the melt's composition;
    ``ac4=False`` is V1's soft sensor, which reads 97.71 % on the PFD's melt at the design and
    follows the melt's urea."""
    w = E003_W_UREA_DES
    assert ay_324701_pct(w, E003_T_DES_C, F003_P_DES_BARA) == u.AY_324701_DES_PCT
    assert ay_324701_pct(0.5, E003_T_DES_C, F003_P_DES_BARA) == u.AY_324701_DES_PCT
    soft = ay_324701_pct(w, E003_T_DES_C, F003_P_DES_BARA, ac4=False)
    assert soft == pytest.approx(97.71, abs=1e-2)
    assert ay_324701_pct(0.5, E003_T_DES_C, F003_P_DES_BARA, ac4=False) < soft
