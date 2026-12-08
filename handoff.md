# handoff.md — Open Issues for the Human Engineer

Tracker for `Urea Simulator V1.2` (a copy of V1.1 at commit 5ddc107, decision 251). It holds **open** items only, each as its **current state**: the
problem, its acceptance tests, what is established, the open options, the next step. A session rewrites
an item's state in place and appends no session paragraph (`CLAUDE.md` §3a). Close an item by deleting it;
its closure is recorded in the session's As-Built Part. Ceiling: 300 lines.

**Last updated:** 2026-12-08, session 157.

**Section A** — issues created by the V1.1 rewrite.
**Section B** — physics gaps inherited from V1 that the rewrite carries forward. Port V1's behaviour
exactly, including the compromise, and keep the item open here.
**Section C** — calibration deferrals: the port reproduces V1 knowingly and the correction waits on the
process engineer's decision.

History, frozen: `docs/history/handoff-record-to-session-95.md` holds the closure schedule, the closed
items' summaries, B-118's chronicle (sessions 76 to 95) and every data-gap row's full search record.

---

# Section A — Rewrite issues

*None open.*

---

# Section B — Physics gaps inherited from V1

### B-118 — Below 100 % load the engine holds no steady state on the plant's reactor window

*Raised 2026-10-30, session 76. Phase 7. Record: As-Built Parts LXXXIX to CLXI; decisions 177, 180, 181, 188,
190, 259 to 284, 286, 288, 290 to 293, 295 to 301, 303 and 307 to 320.*

**Problem.** The plant runs for hours at reduced load. The committed engine, ramped from its design seed, does not:
at 70-85 % trip 22.1 in 20-80 minutes, or with 22.2 removed (decision 189) SV32064 lifts and 21.x and 22.1 latch
(§CXV.12), else 322R001 collapses (TT-322005 158-172 C); at 90-95 % a cold branch, TT-322005 168-178 C.

**Acceptance tests (decision 180).** The 100 % design pin held to the bit, and five plant holds on the
plant's own handles, TT-322005 inside Book2's band (+/- 2 K) over the whole hold (decision 269), the rise's
departure within 1.0 K of Book2's (decision 274) and no trip:

| Hold | Source | Plant values |
|---|---|---|
| 92.3 % | `References/DCS Trends/Book2.xlsx`, 755 samples | TT-322005 182.6 C, AY-322701 3.25, PT-329201 137.4 bar, PIC-329204 18.2 bar g, PT-329207 4.11 bar g, TIC-329005 90.0 C, HIC-322604 51.5 %, TT-322002 166.75 C, TT-322004 166.6 C, FY-329403 52.09-55.08 t/h |
| 69.3 %, 3 h | Book2's dwell (As-Built Part C, §CIV.1) | TT-322005 181.5 C, PIC-329204 16.6 bar g, TIC-329005 94.1 C, HV-322602 40 %, HVGT-322605 36.1 %, HIC-322604 46.5 %, AY-322701 3.19, PT-329201 132.1 bar g, PT-329207 4.398 bar g |
| 90.5 %, 2 h 46 min | `Data/Trends 511.2026`, 5 November 2026 (§CV.2-3) | TT-322005 not logged; HV-322602 = 65.4 % (L / 101.95 %)^1.6 |
| 74.4 %, 72 min | the same | TIC-329005 98.3 C, HV-322602 35-40 %, PT-329201 132.5-133.5 bar g at 69-75 % |
| 68.9 %, 46 min | the same | the same |

Licensor's windows (Operating Manual III §5.2): N/C 2.90-3.10, TT-322005 180-183 C, PT-329201 136-143 bar. A-34's atoms
close tick by tick on a turndown (`Tests and Reports/tests/phase7/test_loop_atoms.py`, §CX.1). Decision 190 adds the procedure's criteria (a)-(d) and (f); decision 196 fails a hold on a relief's lift. Decision 313 adds no boil-cap riding, a healthy 322E001 and no late runaway through 24 000 s; decision 314 pins its bounds (zero top boil, TT-322004 in [150, 178] C, FY-329403 in [L - 0.12, L + 0.05] of design, LT-322501 under 95 %, nothing held in the tubes, no trip or relief).

**Established. Do not measure these again; cite the section.**

* The cold branch's term is 322R001's carbamate source, 322E002's gas CO2 less the off-gas CO2; the flash loses
  half its CO2 gas per kelvin of TT-322010 (§CVI.1-4); on the holdup bundle it fails first at 92.3 % (§CXIV.6).
* The low holds' latch (session 95's collapse: 322E002's feed N/C through 3.0 onto the low-N/C branch, a
  recycle of 14-21 minutes, §CVIII.3, §CX.8) is the loop's missing species state: with 322R001's liquor
  carried by species it does not come at 74.4, 69.3 or 68.9 %, and with the product unscaled the hump goes
  (§CXIII.3, §CXIV.3, §CXIV.6). 322E003's flood and vent are its symptoms (§CV.3, §CVII.5).
* Measured and not the cause (Part XCI, §XCIV.2-4, §XCV.3, §XCVI.2, Part CIV, §CIII.7, §CVII, §CX.8, §CXII.7-8,
  §CXIV.3): TT-322011's vent top, 322E002's over-quench, 322E001's overhead and bottoms terms, 322E003, the ramp, the
  slip gain at 70 %, P6, E0, E1eu, the ratio's floor, the AT trim. Rejected: P5 (§CVI.5); unbundled: S2 (§CVII).
* Boundary facts: each handle starts on the design seed and moves as a departure with the load (§CVI.5, §CVII.1).
  FFIC-321404's plant 2.115 is 2.047-2.053 on the engine's basis (§XCIII.3); HV-322605's Book2 36.1 % is 43.27 % here
  (§CIV.1); FT-329403 is stream 901, 60.85 t/h at design (§XCVIII.2); LT-329501 cannot reach Book2's 7 % (§XCVI.2).
* The procedure (§CXV.14): L1, L6, L3 (bundle A) and L2's raise are needed, L12's shown by the engine; L3 is not
  fulfilled (B-136); L2's one-sided response is B-125's edge (§CXVII.4, correcting §CXV.4); (e) is met on no engine;
  the L2 board loop as approved fails (§CXV.7); the seed carries the 2 700-3 000 s mode and wanders (§CXLIX.4; documented, decision 302, §CLVII.3).
* The holdup bundle (scratch; §CXV.6a, §CXVII.2-9, §CXVIII.6-11): cold branch on 322E001's `g_hc`, low holds on its
  feed-deficit rise, 322R001 at 60 % of equilibrium (licensor 95 %). Bundle A (decision 181; P1, P4, the 322F001 lift,
  slip gain 4.0) passes 92.3 % only (§CXII.10, §CXIV.6). S + B on UA as built settles at 92.3 % on the plant's signs;
  below 90.5 % every hold is 7.3-9.8 K cold; with the header rule 69.3 % misses (§CXIX.6, Part CXXII, §CXLVI-CL).
* 322R001 on the engine's step (§CL.3): one stable root at every load (decision 280); the loss is the boundary,
  322E002's split first (92.3 % -1.10 K, 69.3 % -7.46 K), the plant's split the seed's by assumption (gap 17); no share
  fits the rise under the cap (decision 284); cap released the share is 0.165-0.174 on law B's floor, a model clause
  (decision 295); the floor binds in no hold (decision 298).
* The boil cap (Part CLIII; decisions 286, 288, 301): 23 kJ/mol, 0.532 K/bar, rejected by Book2 in every band but
  80.4 %; built with a 3.5 K margin [E] (§CLVII.2; N100B the paired reference); it moves no reduced-load hold.
* 322E002's steam pressure (§CLVI.2, §CLVII.4-5): PIC-329207 is Uhde's handle, moved by Book2's departure (decision
  303: 4.347 bar g at 69.3 %). Book2 [I]: at 94.2 % TT-322005 +3.0 K/bar, TT-322010 +4.4, the rise -1.4; the share gain
  at most 0.01-0.03 share/bar, against S's 0.37. In the loop at 69.3 % neither P145 nor S145 holds the band (§CLVII.5).

**Decision 300 ruled (decision 310): option 2, a labelled trim on the committed tree; S + B retired (311), E146
rejected (312).** Session 146's runaway (§CLIX.2, decision 316). EU147, the UA trim on 322E002's own throughput, is inert
at 92.3 % and at 69.3 % stalls 322F001 without the lift, as the no-trim control does (§CLIX.3-7).

**Decision 315's base (Parts CLX, CLXI; decisions 314 to 320).** The lift, P4 (w-gated, 318) and 322E002's UA on
L_fresh, each gated on w(L_fresh), n 0.77, bit-identical to N100B at 100 % (Z148, EU148_100, Z149, B149_100). With EU148
92.3 % runs cold (rise -3.20 K) with TT-322004 182 C and 69.3 % boils into the low-N/C branch, trip at 7 180 s (§CLX.4).
With B-136 (b) on (319, beta 1.00) both fall cold, as rise off on P1 did (§CXVIII.11): 92.3 % 173.9-175.2 C (rise
-8.55 K), TT-322004 167-169 C; 69.3 % 176 C at the ramp end to 154 C, trip 22.1 at 6 740 s (§CLXI.4). In the 92.3 % hold
the share is above the seed's and 322R001's off-gas CO2 1.61 of it (a hold budget; the initiator is not traced). The
unit sweep of n x beta_phi (320), on the arms' snapshots and on Book2's bands, returns no pair: ds/dP 0.055-0.16 share/bar;
at beta 0.10 the flash's own part is 0.022-0.028 and the saturation law's zero margin adds 0.049-0.065 (§CLXI.5).
Stopped at Step 3; no Gate A reduced arm, Gate B, C or SD149 run. w = 1 on a shut-down plant unmeasured past 610 s.

**Open options** (the engineer's): stop the Option 2 line here; beta_phi with a decision 297 saturation margin (whether
the two meet the slope together is [I], unmeasured) and a trim at 322R001's own boundary; Gate A at a disclosed pair
outside the rule; or wait on gap 1 (Körting) and gap 17 (row 30). Law B stays in its departure form (307).

**Since decision 325** a rig that crosses trip 35.1 or 35.4, or LY-324501's L2 stop, leaves LIC-324501, PIC-335201 and
FIC-335405 in MAN; the rig restores them as an operator would (§CLXIV.4).

**Next step.** N100B is no longer the 100 % reference (decision 322 moves the seed within its wander, §CLXII.5). The engineer's choice on §CLXI.4-5; any Gate A pair then 92.3 % to 14 400 s and 69.3 % to 24 000 s,
decision 277's feed rule and 253's header rule on every arm, and Gate C's SD149 before any build (318).

**B-120 folded in (decisions 177, 181).** V1's stripper slip gain drives a loop mode (§XCVIII.3, §CIII.7, §CXIV.7,
§CXVII.6); the gain stays 4.0.

### B-125 — 322E002's saturation law has no margin at the design and contradicts Book2

*Raised 2026-11-11, session 97 (§CVIII.4). Decisions 97 and 135's law.* `saturation_fraction` loses 1.54 %
of all condensation per bar its deficit stands above zero, and the deficit is zero at the design. As
built it gives 0.857 at Book2's 92.3 % band and 0.798 at 69.3 %, where the plant condenses fully (the melt
N/C taken as AY-322701 + 0.2, an inference). The outlet temperature is an NTU quench of a 350 K spike.
Established: the deficit is +6.4 to +11.2 bar at Book2's five bands (§CX.8); on the 74.4 % ramp the K_N line is
the whole deficit through the N/C hump and makes the fraction's dip, not the hump (§CXI.2, §CXII.7). E1eu, Extended
UNIQUAC's shape on both sides, needs a 4.38 bar margin set by the 69.3 % band; it holds the fraction at 1 on the seed
and through the hump, does not initiate B-118's collapse, is not bit-identical on the seed (§CXII.2-3), and changes
no hold scored alone or on B-126's holdup (§CXII.7, §CXIV.3, §CXIV.6). Step L2's one-sided response is this edge
(§CXVII.4). Rise off (§CXVIII.11): on P1 the edge alone loses 322R001 at 92.3 and 69.3 %, its UA on its own feed
sooner, its split on Book2's departures boils 1.4 t/h at 92.3 %; the split is ill-conditioned at every load
(§CXIX.6, §CXIX.8). S, the split from the duty with the outlet on the melt's bubble line (§CXXII.3, §CXXII.6): alone
it moves neither the rise nor the latch at 92.3 or 69.3 %, on UA as built or P1 (on P1 at 69.3 % the top boils 9-11
t/h); with B-118's B on UA as built and 322E001's lean rise on it stands at 92.3 % (13.24 K). S on design references
(§CXLVI.6-7) is the design point to the bit at t = 0; with B, the lean rise off, on UA as built it settles at 92.3 % on
every plant sign; on Book2's UA exponent, 0.50 (§CXLVI.2), it rings (§CXLVI.12, .14). Decided (decision 264): (c),
S with B, measured inside B-118; 322E002's UA as built, the clamp rejected (decision 267). On the 100 % seed S alone
(on N100A) fails decision 259 on 16 tags over 15 000 s by a growing oscillation (TT-322011 to 8.4 K, AT-322701 0.072,
FT-329403 3.0 t/h; §CXLIX.4); with the holdup and the other four laws the residue is small and fails decision 278's paired test where the arm holds still and N100A wanders (§CL.2).
At unit level on Book2's bands (§CLI.5) as built and E1eu coincide on the quench's outlet (saturation 0.99-1.0);
with the outlet held on Book2's departure the law separates them (as built 0.957 at 94.2 %, 0.895 at 69.3 %, on a
boundary other than the 0.857 / 0.798 above; E1eu 1.0, 0.956) and the shares by 0.02-0.03; S at unit level raises the share where S in the loop lowered it
(unexplained). The cap-released share (§CLIV.6) rests on law B's floor and is not a target; scored as a record
(§CLIV.7), no closure lies within 0.02 of it at 94.2 or 69.3 %, the quench and the held outlet bracketing it. No
closure is ranked. The zero-margin class is adopted as "find and measure" (decision 297): this law is an instance (on
the slope on 827 of N100A's 1 500 samples, deficit to 0.058 bar), its margin sourced or measured before any build.
Located (§CLVI.2, unit level [I], on a boundary S made): on U693's turndown boundary the law as built (and E1eu, its saturation 1.0 there)
does not answer 322E002's steam pressure, the plant's handle (share 0.004, +0.008 per bar; the NTU quench 3.6-4.0 K over
the shell), where at the design boundary it answers 0.12 per bar; S answers 0.37 per bar. Target (§CLVII.4, [I], Book2's
regression): the plant's outlet TT-322010 +4.4 K/bar at 94.2 % (boot +3.5..+5.8), +2.4 pooled 69.3-100.3 %, its gas
share under 0.01-0.03 share/bar; S has no outlet term and overshoots in the loop (§CLVII.5). Under E-U at 69.3 % the
law binds (0.894 to 0.944; §CLVIII.4, §CLVIII.6); under EU147 on the committed tree at 69.3 % 0.748 to 1, not the
lever there (sat 1 moves n = 0.75's share by 0.002; §CLIX.4-6). On Book2's bands with beta_phi 0.10 the law
carries 66-72 % of the share's pressure slope, 0.049-0.065 share/bar (§CLXI.5). Next step: B-118's.

### B-126 — 322R001's 136 t of liquor has no composition

*Raised 2026-11-11, session 97 (§CVIII.5).* `reactor_inventory.py:328-329` sends on the tick's reaction product scaled
to the hydraulic outflow: 305 s after a 20 % CO2 cut the overflow carries 2 933 kmol/h more N and 576 more C than the
reaction produced (§CXII.9, §CXIII.2). The loop's 153 t of liquor holds no species (§CXIII.3). Measured in scratch (Part
CXIV): (b), the holdup's species in twelve compartments, closes to 6e-14 kmol a tick; the 74.4 % hump falls 3.649 to
3.197, the latch goes at 74.4, 69.3 and 68.9 %, and 92.3 and 90.5 % fall onto the cold branch (322E001's `g_hc`,
§CXV.6a); 849 seed leaves differ. Its low holds rest on 322E001's feed-deficit rise and the 69.3 % one boils
(§CXVII.2, §CXVII.6): not a build candidate as measured. The 5 s cycle below N/C 3.0 (A-57, kept as built, decision
232) runs on this path's missing holdup; a 60 s lag on the overflow slows it (§CXXXIII.4-5). Options: (a) keep as
built; (b) the bundle with the change that holds 322R001 (B-118), a seed criterion restated first; (c) C2's second
half; (d) the loop's other holdups (H5). On V1.2's seed (b) differs in 11 248 leaves and keeps every published tag
inside its last displayed digit over 600 s: the criterion it needs is a display-resolution one, the process engineer's
to restate (§CXLVI.8). Every session 134 arm carries it (§CXLVI.12-13).
Decided (decision 265): (b), measured on decision 259's seed criterion, every published tag within its display step
over 14 400 s; not built. On the 100 % seed the holdup alone (on N100A) fails it on 22 tags over 15 000 s by a
growing oscillation (LT-322504 to 8.2 %, PV-329207B 9.6, FT-329407 5.4 t/h; §CXLIX.4); with S the residue is §CL.2's
(the arm still where N100A wanders). Next step: B-118's.

### B-136 — Step L3 is not fulfilled: 322E001's bottoms run hot at reduced load

*Raised 2026-11-13, session 105 (As-Built §CXV.11; decision 190).* L3 lowers the stripper's steam to prevent the
hydrolysis of urea and the loss of pressure in the recirculation section. On every engine TT-322004 rises with the
load cut, 9-12 K at 90-92 % and 20-25 K at 69-74 %, where the plant's falls 1.4 K at 94.2 % and 5.7 K at 69.3 %
(§C.2, §CXVII.4). Established: 322E001 hydrolyses 1.9-2.4 times the seed's urea at 90-92 % and 5.3-7.1 times at
the low holds; biuret 0.8-1.4 wt %; 323D001 at 2.5-2.9 bar a against 3.20 with PIC-323202 and PIC-323203 shut. The
term is V1's feed-deficit rise (§XCVI.2): the unit alone gives 201 C at the plant's 69.3 % against 162 C, and V1's
0.7 K/K on the steam is the plant's (§CXVII.3). Option (b) measured on the holdup bundle (§CXVII.6): rise off,
TT-322004 falls 1.5 K at 92.4 % and 5.5 K at 69.6 %, the hydrolysis stays at 1.0-1.4 times the seed's per unit
load, and all five holds are lost. Acceptance: the plant's TT-322004, the hydrolysis per tonne at the seed's or
below, 323D001 at its set point, the 100 % pin to the bit. With S + B (session 134, §CXLVI.13), (b) gives TT-322004
-1.7 K at 92.3 %, -2.1 to -2.3 K at 90.5 %, -4.6 K at 74.4 % and -9.5 to -10.4 K at 69.3-68.9 %: the plant's sign,
0.8-1.8 times its size.
Lead (§CXLI.7): the plant's notebooks close 322E001's lower shell-condensate block valve at 100 % load and below. On
the new stripper's GA the outlets are N6A at EL +7154 and N6B at +6554; N6B shut leaves 0.866 of the tubes active
(calculated, §CXLVI.9). If the design duty is on that area, nothing changes below 100 %; if on the full area, the lean
rise returns at 74.4 % and below, tried only on a ringing law (§CXLVI.14). Which reading holds is the process
engineer's. Decided (decision 266): (b), the rise off, measured only together with decision 263's refit of 322R001.
Gated on w(L_fresh) on decision 315's base (decision 319, §CLXI.4, scratch): TT-322004 167-169 C at 92.3 % (the
plant's sign), 137 C at 69.3 % as the loop falls cold. Next step: B-118's.

### B-158 — 324E005's vent law floors stage 2 near its design vacuum, so HIC-329606 cannot deepen it

*Raised 2026-11-26, session 151 (As-Built Part CLXIII; decision 324).* V1's anchored vent law (`vacuum_condenser.vent_moles`)
puts 324E005's condensable fraction at the PFD's 0.973 at 0.131 bar a and raises it as p_des / p; at its 40 C design cold end
it reaches 1 at 0.1275 bar a, where the condenser vents its whole inlet. Stage 2 therefore sits 3.5 mbar above its floor at the
design: with PIC-324203 shut PT-324204 reads 0.127-0.128 at HIC-329606 80 to 100 %, on decision 322's curves, on decision 324's
and with 324F004's capacity tripled; only 324E006 answers the valve (0.30 to 0.24 bar a). The floor falls when 324E005 unloads:
HIC-329605 opened with its bleed shut takes PT-324204 to 0.095 (stage 1 boils more of the water), and session 93's both-bleeds-
shut arm read 0.102 (§CV.5). The plant read 0.10 bar a at 324E005 on 7 November at its design stroke and 101.7 % load.
Acceptance: HIC-329606 above its design stroke moves PT-324204 as the plant's does; the design pin to the bit. Open options
(the engineer's): (a) keep V1's law (as built); (b) anchor the vent on 324E005's measured cold end and cooling water (checklist
row 13, data gap 3), which moves the floor with the season. Next step: the readback's row 13.

### B-161 — AY-324701 on AC4's own formula reads urea and biuret together

*Raised 2026-12-06, session 153 (As-Built Part CLXV; decision 327).* FFIC-335406's base takes AY-324701 from the engine's
soft sensor, V1's anchored equilibrium (97.71 % at the design). AC4 PC29.4 (UD-MR-G00-FF-0004 p. 180; UD-MR-324-FF-0002
p. 4) computes it from TT-324002 and PT-324204: P_water = exp(16.2886 - 3816.44 / (T + 227.02)) kPa, x_water = 1.06425
(0.9 . 100 (PT + 1.01325) / P_water)^0.92498, C_water by the water and urea molar masses, AY = 100 - C_water: 98.6 % at
140 C and 0.131 bar a (calculated), the PFD's urea and biuret together. On it the design ratio would be 0.004944, not
0.004990. Related residual: on the plant FIC-335405A controls FY-335405, formaldehyde t/h (p. 266); the model's
FIC-335405 runs in UF85 t/h, and the station's OUT 0-0.80 t/h is read on that basis. Acceptance: the console's
PY-324701 and the station's base on one formula; the design dose to the bit. Options: (a) keep V1's soft sensor (as
built); (b) build AC4's formula for PY-324701 and the base. Next step: the process engineer's ruling.

### B-162 — AIC-324701 over PIC-324203, and LIC-323507's output span, are not built

*Raised 2026-12-06, session 153 (Part CLXV).* The operating manual (UD-VT-G00-DC-0003, the 2nd stage evaporation) has
PIC-324203 take its set point from AIC-324701, the concentration controller, and AC4's loop list carries AIC-324701 with
AH / AL (UD-MR-G00-EC-0194); the model runs PIC-324203 in AUTO on its own set point. LIC-323507's output runs 0-150 t/h
and FIC-324401's set point to 150 t/h where AC4 scales onto FT-324401's 0-110 m3/h (126.6 t/h); left out of decision
326 because it changes the loop's gain. Acceptance: the AIC block read on its AC4 page before it is built; the design
pin to the bit. Next step: read AIC-324701's PIDCON page in UD-MR-G00-FF-0004.
### B-163 — The process-data audit's raised findings

*Raised 2026-12-06, session 154 (As-Built Parts CLXVI to CLXIX; reports `Session_154_process_data_audit`,
`Session_155_ac4_loops`, `Session_156_spans`).* The audit covers five items: equipment role, equipment data,
indicator span and position, lags and residence, and loops. Its method is §CLXVI.1.

**Established.** TT-323005, TT-323010 and TT-323014 read their own lines (decision 328, §CLXVI.5). Row 1, units 321
to 329: about 45 AC4 PIDCON blocks read on the images; every action matches; 24 loops built as PIDCON (§CLXVII);
what differs is B-164. HIC-322203 is PIC-322203's external low limit, as modelled (§CLXVII.1). The spans: every
transmitter span, level tap distance (B44) and level density (D09) equals its loop summary's image and is pinned;
two differ by decision (FT-328404's faceplate range; FT-324401's t/h on PFD 317's density); the valve spans are
valve laws, not ranges; LT-322504's and LT-322501's spans are dimensions, row 1's (§CLXVIII). The tier 2
positions: units 324, 328 and 335's 37 flagged tags read their summaries' lines; the flags are packet grouping
and the session 154 sweeps, run on these units, list nothing else (§CLXVIII.3). Each stage of 324 is one pressure
node, so PT-324201 / 202 and 203 / 204 publish one value (V1's).

**Open observation.** The rebound TT-323005 reads 74 C, the lumped 323D001 node at PFD 321's temperature; the plant's
reads 92.8 C (Book2 median, 87.3 to 142.5). A gas temperature apart from the node would be a new mechanism: measure
both sides before it goes to the process engineer. PT-328203 sits on 328C003's MP steam inlet (16.5 bar a); the model's
PIC-328203 reads the lumped vessel at V1's 16.8 bar a, the PFD's top 14.7 (§CLXVIII.3): the same question.
323D002's GA prints 81 / 307 m3 to the 4.95 m design level; the model runs the narrative's and V1's 80 / 300, also
LIC-323507's span (DP cell, no taps). The swap moves 32 of 43 tank tests (§CLXVIII.4): the process engineer's call.
The registry's "744" row carries PFD 743's composition (V1's); only the stream inspector reads it (§CLXVIII.6).
Row 1 is done: compositions, `VACUUM_CONDENSERS` and HS-335201A / B equal their documents (§CLXVIII.6). Row 2 is
done: the registry's 55 pairs and the 22 other items' 29 stream edges equal PFD No. 20, 21, 22 and 26 (§CLXVIII.7-8).
PFD 797 enters 323E003 at 1 758 kg/h (the md table's transposition of the drawing's 1 578, V1's closure); PFD No. 20
vents 797 from 322C001, so the model books it twice; its effect is not measured (§CLXVIII.8). Labels 315 / 317 / 791 and
343 through 328V001 are comment slips, no decision (§CLXVIII.7-8).

Row 4's display lags (V1's, 25-240 s): unresolvable; the 5 November traces (4.5 s) log no step and no input, the rest
sample 720 s or coarser, and no document prints a response time; data gap 18 (§CLXIX). AT-322701 (Solartron 7845,
322Y001's sample loop) runs V1's 40 s "sample dead time" as a first-order lag; raised, not built (§CLXIX.3).

**Acceptance.** Each row graded; a disagreement decided or raised; a row equal to its document pinned in the audit test.

**Next step.** Measure TT-323005, PT-328203 and 797's double booking both sides; then the four questions above.

### B-164 — The AC4 loop findings session 155 did not build

*Raised 2026-12-08, session 155 (As-Built §CLXVII.2, §CLXVII.4; register `Session_155_ac4_loops\register_ac4.md`).*
Each is a mechanism no decided class covers, or a class whose build moved a decided bound. For the process engineer.

* **SIC-323901 / 902 held off PIDCON.** As PIDCON slaves under LIC-323502 they part the seed past decision 230's bound
  (323F010's boil-off 6.023e-3 against 4.5e-3); their sheet has E1ENBL D=0 and a CLAMP on 323P001's stop, which the
  model does not stop. Options: (a) keep them on V1's loop; (b) build them and restate decision 230's bound.
* **External output limits not carried.** PIC-323202B 5-100 %, LIC-328501 0-70 %, FIC-328404 0-75 % (and PIC-323202A
  52-100 %, a block decision 13 leaves unbuilt). Options: (a) as built, 0-100 %; (b) the sheet's limits.
* **PIC-322203's anti-closure kick.** A 3 s BAL to 40 % when DEV < 0 and OUTP < 2 % (pp. 36-37). (a) not built; (b) built.
* **TIC-328012 over FIC-329402.** AC4 cascades them (pp. 166-167); the model runs FIC-329402 in CAS with no remote set
  point (V1). TIC-328012's MV is TDY-328012, a computed value not read.
* **TIC-328008's computed MV** (p. 123) and its sign against decision 160's water mol% PV; **LIC-328505 into
  FIC-328406's E1** (pp. 117-118), FIC-328406 in MAN in the model. Read the remaining routing before options are put.
* **No PIDCON machinery** on V1's `Controller` (FFIC-321404A / B, SIC-321950 / 951, LIC-322501) or the steam network's
  classes (PIC-329204 / 205 / 207, LIC-329502 to 504); PIC-329204's trip-21.2 E1 at 10 bar g and PIC-329207's start-up
  mode not audited. Class 124 applies once the machinery exists.

**Next step.** The process engineer's options on the first three; the routing reads for the rest.

---

# Section C — Calibration Deferrals

*None open.*

---

# Open data gaps

*`Claude.md` §4: a datum that `References\`, the vendor archive and the V1 source all fail to supply. The ledger was accepted by the process engineer on 2026-10-16 (decision 128); each row keeps its stand-in as built; every row's full search record is in `docs/history/handoff-record-to-session-95.md` (grep the tag before the archive is searched again).
Rows 10, 15 and 17 close on one plant DCS readback session (`Tests and Reports\reports\DCS readback checklist.md`); rows 1 and 3 on Körting's curves. Rows 4, 5, 9, 12 and 14 were closed by decisions 255 to 257 and row 16 on decision 253's condition (2026-11-19, §CXLVIII.3); the checklist's rows 6, 9, 11 and 22 and the LV-324501A step test remain as their checks. The checklist's row 14, TV-323013B's flow and differential, is decision 178's cross-check and no ledger row; its row 26, LT-328503's configured range, is decision 243's (§CXL.1).*

| # | Datum | Needed by | As built | Found so far | Route to close |
|---|---|---|---|---|---|
| 1 | 322F001's nozzle and mixing-throat geometry, loss coefficients and performance diagrams | `control/jet_pump.py`, `data/unit_322f001.py` | both areas back-solved from the licensor's design duty on open-literature loss coefficients; the design point exact, the stall margin not (B-12's 90.7 %, §LXXI.3); the lift a fixed 4.2 bar | no vendor geometry or curve in either archive (§LIX.4). The plant keeps the entrainment ratio from 69 to 102 % load, mu / mu_ref 1.031 +/- 0.044, n 15; the as-built closure stalls on that line at 69.9-80.7 %; a friction share of at least 2.41 bar of the lift passes it, a fit (§CV.3-4). Book2's points: LT-329501 11 % at HV-322602 40 % (69.3 %), 1 % at 54 % (80.4 %). LT-329501 is not in the 5 November trends, so the level term is unfitted; session 99 (§CX.9): the friction share needed is 0-2.41 bar over the 15 windows, and no level law fits Book2's four points (V1's passes 1-23 % of the plant's suction there). The suction line 150-ACA1-322004 (168.3 x 12.5) falls from 322E003/N6 at EL +21192 to 322F001/N1 at EL +8300 (isometric UD-RL-100-MB-0004 rev 03, as built), against Uhde's 10 m L.C. suction head (EC-0013) and the HP-level drawing's +10.00 m ejector (§CXXXIX.2). EC-0013 p. 2: motive 44 600 kg/h at 161.7 bar a, suction 62 000 kg/h at 141.5 bar a, mixed 145.0 bar a, "static pump head 4.2 bar g"; the ejector body (item 10) is printed Da 164 mm on a 60 mm wall (DZ-0013-003 p. 2, "ø164x60" on the as-built drawing), so its neck's bore is 44 mm, calculated; no page labels it the throat (§CXLI.7, §CXLVIII.8) | Körting's 14 diagrams, order 2/131/4/04219 (draft request: `Tests and Reports\reports\Koerting request draft s99.md`). The lift prototype is held with B-118 (decision 180). Session 135 [E] (§CXLVII.6): on a 44 mm throat no literature loss set makes the duty; K_th 0.32-0.54 does. Session 136 (§CXLVIII.8): EC-0013's row 18, "static pump head 4.2 bar g", is defined on no page; read as the lift it back-solves a 45.6 mm throat on EC-0013's densities (a 44 mm throat then needs K_th 0.13, inside the literature), the 3.5 bar pressure difference 52.4 mm; decision 272 proposed (no re-anchor; the letter asks row 18's meaning and the throat). Held with B-118; letter final: `Tests and Reports\reports\Session_135_gaps\Koerting request s135.md`. Session 147 (§CLIX.5): on the committed tree, without the lift prototype, 322E003 floods and 322F001 stalls at 69.3 % (suction 0 from 3 790-3 820 s), with or without a 322E002 trim. Session 148 (§CLX.4): with the lift prototype gated on the CO2 load (2.41 bar at w = 1) the 69.3 % ramp passes without a stall (suction 49.6-62.2 t/h); the first stalled sample is 7 180 s, the sample in which 321P002B trips (order unresolved) |
| 3 | Körting's performance curves of 324F002, 324F004 and 324F005 | `ejector_map` (the decided maps' break curves, decision 322), B-57's interpolation on the synthesized maps (§XLIX.4, §L.1) | synthesized maps, anchored on the PFD's design loads; in-situ factors 0.919, 0.336, 0.497; since decision 322 (2026-11-23, the process engineer's instruction, the documented-data search waived) each decided map breaks on a deduced curve, and since decision 324 (2026-11-26) above the duty's motive its capacity and ratio rise as the square of the motive [E], the compression ratio held at a nozzle pressure, through the plant's 5 and 7 November readings (stage 1 0.64 / 0.57 / 0.33 bar a at HIC-329605 48 / 55 / 64 % on the engine's valve law; 324E005 0.48 / 0.415 / 0.15 / 0.10 at HIC-329606 35 / 37.75 / 40.5 / 44.3 %, split between 324F004 and 324F005 and read on the plant's 44.3 % design stroke [E]), the 1-D slope above, width 1.04, the critical capacity read at the duty's motive (§CLXII.2); decision 251's bracket fit superseded | one duty point an ejector; no curve in the archive (§XLVIII.2). The plant's motive break-off, the datum a curve must meet: HIC-329605 between 55 and 64 % (HIC-329606 38-40 %) at PT-329207 4.20-4.24 bar g, 5 November 2026 13:11-13:16, 75 % load (§CV.5). On decision 322's curves (§CLXII.3), MAN at the design bleed after 900-1 200 s: stage 1 0.718 bar a at 30 %, 0.624 at 48 %, 0.568 at 55 %, 0.457 at 60 %, 0.370 at 64 %, 0.330 at 100 % (the load line), on decision 324's 0.295; bleeds shut 0.317 at the design stroke (plant 0.32) and 0.293 at 100 %, on decision 324's 0.249 (§CLXIII.6); stage 2 (HIC-329606 on the engine's 80.16 % design stroke) 0.733 at 20 %, 0.469 at 60 %, 0.421 at 66 %, 0.392 at 68 %, 0.265 at 70 %, 0.143 at 73 %, 0.131 from 76 % (the plant's 0.48 / 0.415 / 0.15 at 0.79 / 0.85 / 0.91 of its design stroke); decision 251's gave 0.345 at 55 %. The ejector file lists no curve (AB-0007); Körting's minimum motive 3.1 bar g for 324F004 / F005; Uhde's condenser cooling-water flows (§CXLI.7) are ruled out as the cause: on them the vent the ejectors draw falls by at most 4 %, and on the sheets' rises they would carry a larger duty (calculated, §CXLV.4) | Körting, orders 2/115/4/09674 and 2/232/4/00503 (the same draft); checklist row 13: 324E002's and 324E005's cold-end and cooling-water temperatures for 5 November 13:00-13:30. Session 135: letter final (`Session_135_gaps\Koerting request s135.md`); the [E] break characteristic is in §CXLVII.10 |
| 10 | LT-329505's tap elevations | LI-329505 between its taps (decision 33's class) | V1's holdup ratio; LV-329505 on Flowserve's trim (§LXVIII.5) | upper tap 324E001 / N5 at EL +15129; lower tap on the DN700 condensate pot at EL +10651 (isometric UD-RL-100-MB-0312): 4 478 mm apart. The loop summary prints 3 000 mm. The conflict is logged, not resolved (§CIII.5). Uhde's data sheet UD-MR-G00-EC-0133 p. 4: nozzle distance 3 000 mm, set range 0 to 300 mbar on 922 kg/m3, so the 4 478 mm would over-range it (§CXXVII.5); the range is 100 mbar per metre of nozzle distance, 1.11 times the head of 922 kg/m3, as LT-329504's is (§CXXVIII.5). Rosemount's factory record: 1151DP4, serial 8063396, 0 to 300 mbar (UD-MR-G00-DZ-0012-002 p. 46; a second unit keyed LT 329505 at 326 mbar is LT 323505's range, a mis-keyed tag). Hook-up K3V31 (UD-MR-G00-LD-0001 p. 76): transmitter below the taps, a vented separator pot on the upper connection, so a condensate-filled reference leg, "3000 liquid head" (§CXL.1-2). Rosemount's compliance and WIKA's seal certificates key LT 329505 with LT 328503 at 0-326 mbar, weakening the mis-keyed reading; only rev 02 of the sheets exists (§CXLI.7) | checklist row 10: the transmitter's LRV and URV decide which span its 0-100 % covers. Session 135 [E] (§CXLVII.7): on the wet leg 0-300 mbar covers the whole 3 m, or the upper 3.32 m of 4.478 m; LI-329505 is logged nowhere, so the display's scale alone moves. Decision 257 keeps the row open on the readback (ruling 8) |
| 15 | LT-329501's calibrated span and its design reading: which tap distance the 0-1 200 mbar covers, the impulse legs' fill, the level the design gives | LI-329501 between its taps (decisions 33 and 214); 322F001's suction (row 1) | V1's holdup ratio, 50 % at 3 837 kg (`data/unit_322e003` `LEVEL_NLL_PCT`, `TAU_HOLDUP_MIN`), which also sets 322F001's suction, the loop-pressure sum and the flooded-surface derate | Uhde's sheet EC-0133 p. 3 and loop summary UD-MR-329-EC-0001 p. 77 (LI, AH): L 329256, U 329257, both legs "High Pressure Condensate", 1 133 kg/m3, 141 bar a, 99 C, 0-1 200 mbar over 10 000 mm. Both impulse lines run to line 322004, 322E003's outlet to 322F001 (piping list UD-RL-G00-MB-0001 pp. 91-92, PDF 94-95); the as-built isometric UD-RL-100-MB-0004 rev 03 puts the branches at EL +8300 and +21089, 12 789 mm apart. The HP-level drawing (UD-AU-322-EC-0005 p. 27) gives 322E003's bottom part +16.65 m, not the downcomer's. MB-0415 / 0416 are field-routed; MB-0420 is the purge header from 329P004A / B. Book2 reads 1-11 % (§CXXXIX.2). Rosemount's factory record: 1151HP5, serial 8063392, 0 to 1 200 mbar (UD-MR-G00-DZ-0012-002 p. 42). Hook-up K3V91 (UD-MR-G00-LD-0001 p. 79): transmitter below both taps, "liquid head 10.000 mm", both impulse lines drawn purged through check valves from FI 329421 and FI 329422, so full of condensate, on a design drawing (§CXL.1-2); Operating Manual III pp. 1-59 and 1-83: both lines continuously injected with condensate from 329P004A / B (§CXLI.7) | checklist row 25: the configured LRV and URV and the legs' arrangement; a walk-down of the taps. Session 135 [E] (§CXLVII.7): with both legs wet (K3V91) Book2's 1-11 % is liquid 8.6-12.1 m above 322F001, on Uhde's 10 m suction head; dry, 0.1-1.2 m; the design reading not computable on V1's holdup. Session 136 (§CXLVIII.9): the wet reading with a zero LRV is withdrawn, since Book2 reads above its 13.7-17.5 % ceiling (100.3 % band mean 21.0 %, maxima to 37.2 %); dry or an elevated span remain, the readback decides (decision 273 proposed) |
| 17 | 322E002's gas-CO2 share (the CO2 it passes to 322R001 uncondensed) at 92 % and 69 % load, or its LP steam make there | B-118's decomposition of 322R001's boundary (§CL.3, §CXLIX.5) | the plant's split taken as the seed's 0.169 at every load | Book2 logs no steam-make tag: FT-329407 is the LP header's swing export to 320MT02, FY-329403 MP stream 901; both fail as proxies on the engine (§CL.4). Archive: F 329404 "CPL fr. 322E002" (UD-MR-329-EC-0001 rev 01, OCR p. 16) is a 3-6 m3/h condensate line, not in Book2; the 29-06-2025 trends hold no steam-make tag. The TT-322010 cross-check fails (§CL.4). Session 139 (decision 282, §CLI.3): no meter on the make-up 916 (the unit 329 loop summary lists none); the drums' level valves exist, LV-329504 (916) and LV-329503 (913, 329D009's cascade), their sheets in §LIII.3, and Book2 logs both outputs (LIC-329504 40.7 to 33.3 %, LIC-329503 66.3 to 57.4 % from 100.3 to 69.3 %, the level at 50 %) and PT-329207 downstream, but neither inlet pressure (loops P 329205 / P 329254 on 329D009, P 329257 / P 329258 on 329P001A/B's discharge), so no flow; the installed differentials and the rangeability are the unknowns. The reactor inverse (§CLI.4): the rise cannot be fitted below the cap; the thermowells read 0.171-0.180 at 94.2 % on law B, not identifiable at 69.3 %; not a datum; the seed's share stays a stand-in (decision 284). Cap released (§CLIV.6): the top reads 0.169-0.172 at 94.2 % and 0.165-0.174 at 69.3 % [I] with law B at its floor at every fit and the bubble line through the design top; the floor is a model clause, so not a datum; no 322E002 closure meets it (§CLIV.7) | checklist row 30: LIC-329504's and LIC-329503's outputs with each valve's inlet pressure in service (P 329257 / P 329258, P 329205 / P 329254) beside PT-329207 at 92 % and 69 %; with 959 and 913's flash they give 322D001A/B's make, and through §CL.4's duty chain the share [I] |
| 18 | The step response of the ten lagged indications of `units/synthesis/indicators.py` (TT-322012, TT-322013, TT-323001, TT-322010, the HPCC pressure, TT-322002, TT-322011 either side of HV-322604, TT-329125, AT-322701) | `data/indicator_lags.py` | V1's time constants, 25 to 240 s, taken under `Claude.md` §4 rule 3 with V1's comments; proven equal to V1 (`test_indicators_equivalence.py`, §LVIII.1) | Book2 samples every 1 008 s (5 280 rows, 2023-07-07 to 09-07); the 5 November 2026 traces (4.5 s) carry TT-322002, TT-322012 and TDY-329125 through load ramps with no step, and a fit from the load scatters 0-2 400 s (§CLXIX.2); the 28 / 29-06-2025 trends are hourly points interpolated to 30 s ("SYNTHETIC"); the 3.6.2025 start-up's ruler reads are 720 s or more apart and its 15 s grid is their linear interpolation, so no lag is identifiable (240 s settles to 98 % inside one Book2 sample). Archive: the thermowell and sensor specifications EC-0046 to EC-0061 print no response time; AT 322701 is a Solartron 7845 liquid density transducer (UD-MR-G00-DZ-0029-001 p. 22) on the N/C meter 322Y001 with a sample cooler, temperature control and flushing (UD-MR-322-EC-0001 loop X 322925-928; range 2.0-5.0, p. 4); no sample-loop transit time; the indicators' AC4 input blocks not read (§CLXIX) | checklist row 32: a 1-5 s historian export of the ten tags and their drivers across a recorded step (a load change, an HV-322604 move, a TIC-329005 set-point step) |
