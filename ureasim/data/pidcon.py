"""The plant DCS's PIDCON settings for the loops whose AC4 blocks were read on the page images.

What this holds
---------------
The ABB Advant AC 400 PC element PIDCON is the controller behind every regulatory loop of Uhde's
application software (AC4). Five of its properties differ from V1's engineering-unit I-PD loop
(`control.process_loop.ProcessLoop`), and the engine runs them on the loops listed here (decided
2026-12-05, decision 325, the process engineer's "repair all gaps found" on the controls audit):

  * the PI part acts on the control deviation, the D part on the measured value (DERIV 0);
  * AUTOSP tracks the measured value in MAN (TRACKA 1, TRACKB 2);
  * entering E1 (CAS) the working set point starts at the measured value and ramps to the external
    reference at SPEED2 (TRACKC 1); the AUTO set point ramps at SPEED1;
  * CLAMP forces the output to CLAMPREF at SPEED4 in mode MAN CL, and MAN remains when it drops;
  * a measured-value error (AIERR) forces MAN.

Source
------
ABB 3BSE 003 852R0001 Rev A, Functional Units Part 4, Chapter 2 PIDCON (UD-MR-G00-DZ-0045-007): the
control algorithm Fig. 2-14 and G(s) (PDF pp. 37-38), the mode table Fig. 2-13 (p. 31), clamping (p. 29),
the terminal list (p. 54: SPEED1 in engineering units per second, SPEED4 in per cent per second) and
the tracking tables (p. 58). The SPEED values per block: UD-MR-G00-FF-0004 rev 01 (AC4), read on the
page images: PC24.2.1 p. 97 (PIC-324202), PC24.2.2 p. 98 (LIC-323507), PC24.2.3 p. 99 (FIC-324401),
PC24.2.4 p. 100 (PIC-324203), PC29.2.2 p. 147 (PIC-329203), PC29.2.19 p. 174 (PIC-329212), PC29.4.3
p. 179 (TIC-324001), PC29.4.4 p. 181 (TIC-324002), PC35.2.1 p. 249 (LIC-324501), PC35.2.2 p. 252
(PIC-335201), PC35.2.13 p. 266 (FIC-335405A). Every one of the eleven is TRACKA 1, TRACKB 2, DERIV 0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from types import MappingProxyType

__all__ = ["PidconSettings", "PIDCON_LOOPS", "UF85_PER_HCHO"]

#: UF85 per formaldehyde [-]: FY-335405 is FT-335405 x 1.305 x 0.6 (AC4 PC35.2.13 .10, p. 265), the
#: formaldehyde in the UF85; the model's FIC-335405 runs on the UF85 itself (decision 160), so a rate
#: in t/h of formaldehyde is 1 / 0.6 times that in t/h of UF85. source = AC4 p. 265; PFD 697's 60 %.
UF85_PER_HCHO = 1.0 / 0.6


@dataclass(frozen=True)
class PidconSettings:
    """One PIDCON's ramps: SPEED1, the AUTO set point's [PV unit / s]; SPEED2, the E1 working set
    point's [PV unit / s]; SPEED4, the output's toward CLAMPREF [% / s]. ``inf`` is no ramp."""

    speed1: float
    speed2: float = math.inf
    speed4: float = math.inf


#: The loops that run as PIDCON, by tag, with their ramps from the AC4 sheet named in the module
#: docstring. A block's SPEED in its PV's engineering unit is carried onto the model's PV unit where
#: the two differ: FIC-324401 runs in t/h on FT-324401's 0-110 m3/h at 1151 kg/m3 (1.151 t/m3);
#: FIC-335405 in t/h of UF85 against FY-335405's t/h of formaldehyde (``UF85_PER_HCHO``).
PIDCON_LOOPS = MappingProxyType({
    "LIC-324501": PidconSettings(speed1=100.0, speed4=100.0),
    "PIC-335201": PidconSettings(speed1=10.0, speed2=10.0, speed4=10.0),
    "PIC-324202": PidconSettings(speed1=2.5, speed4=2.5),
    "PIC-324203": PidconSettings(speed1=2.5, speed4=2.5),
    "LIC-323507": PidconSettings(speed1=100.0, speed4=100.0),
    "FIC-324401": PidconSettings(speed1=110.0 * 1.151, speed2=110.0 * 1.151, speed4=110.0),
    "TIC-324001": PidconSettings(speed1=160.0, speed4=160.0),
    "TIC-324002": PidconSettings(speed1=160.0, speed4=160.0),
    "PIC-329203": PidconSettings(speed1=6.0, speed2=6.0, speed4=6.0),
    "PIC-329212": PidconSettings(speed1=6.0, speed2=6.0, speed4=6.0),
    "FIC-335405": PidconSettings(speed1=0.1 * UF85_PER_HCHO, speed2=0.1 * UF85_PER_HCHO,
                                 speed4=10.0),
})
