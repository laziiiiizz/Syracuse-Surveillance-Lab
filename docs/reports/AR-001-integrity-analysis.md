# AR-001 Analysis Report: ADS-B Integrity Checks on Real Traffic near KSYR

| Item | Value |
|---|---|
| Document | AR-001, revision A, 2026-11-21 |
| Procedure | TP-001 |
| Data | OpenSky Network, 7 one-hour samples, 2026-11-08 to 2026-11-19 (UTC) |

## 1. Summary

ADS-B-only surface awareness (FAA Surface Awareness Initiative) trusts each aircraft's
self-reported position. This work adds independent checks: physics (position jumps), altitude
consistency with neighbours, and receiver footprints, combined into one trust score per aircraft.
On 7 hours of real traffic around Syracuse the jump check raises no false flags and catches
injected position faults of 1 km or more every time. The footprint check does not catch
realistic position errors in dense coverage (section 5); that gap is what multilateration closes. Three false-alarm sources were found in real
data and fixed; each is described below because it would affect any operational version.

## 2. Results

| Test (TP-001) | Result |
|---|---|
| 3.1 Unit tests | 41 pass |
| 3.2 Jump check, 7 hours | 298 aircraft-hours in 6 baseline hours + 37 in 2026-11-14 15Z, 0 flags |
| 3.3 Planted jumps, 35 real tracks | 1-5 km: 35/35 found, 0 extra; 500 m: 6/35 found, 21 extra (below floor) |
| 3.4 Altitude check, 7 hours | 0 flags |
| 3.5 Footprint check, 3 rotations | 0 / 7,324, 0 / 7,991, 1 / 12,207 judged reports flagged; the 1 explained (box edge) |
| 3.6 Trust score, 2026-11-19 20Z | 62/62 real aircraft score 100; planted copy (5 jumps of 5.5 km) scores 60 |

## 3. Findings from real data

| # | Finding | Cause | Fix |
|---|---|---|---|
| F1 | 4 false jump flags in one hour. | Reports 0.16-0.69 s apart turn normal position error into "speed". | Allow 2 x 92.6 m position error (14 CFR 91.227, NACp 8). |
| F2 | One bad report caused two flags, and a missed small error shifted blame to the next good report. | Each report was compared with the previous one, even if that one was bad. | Compare with the last trusted report; when a report fails against it but passes against the one before, the next report decides which is bad. 500 m planted errors: found 6 -> 19 of 35, wrong flags 21 -> 6; 1-5 km unchanged (35/35, 0 wrong). |
| F3 | False altitude flag (RPA5775, 297 m). | State vectors repeat last values after coverage loss; barometric and GPS altitude froze at different moments. | Use only rows heard within 10 s (message age; 14 CFR 91.227 requires at least one report per second). Keeps 331 aircraft over 7 hours vs 151 with an earlier "values changed" rule; 0 flags. |
| F4 | 14% false footprint flags. | Cells with no training traffic at all treated as evidence. | No verdict without coverage evidence. |
| F5 | Trust score hid 5 large jumps in a long track (99.8). | Penalty as a share of reports. | Count jump events. |

### Candidate real anomaly (not proven)

a3e587, 2026-11-19 20Z: the first two reports place the aircraft at 44.56 N 75.50 W (6,096 m,
heard by 35-36 receivers). The next report is 2,419 s later at 41.10 N 76.43 W, the south edge of
the 4 x 4 degree box, moving north at about 116 m/s. Covering 392 km in that time needs 162 m/s
average and no report in between, inside a box with about 200 receivers. The receivers that heard
the first two reports had learned cells 18-34 cells away at that altitude, not near 44.56 N. The
footprint check flags both reports; the jump check does not, because the long gap makes the move
physically possible. Likely a wrong reported position or a second aircraft using the same address;
this data cannot tell which.

### Track continuity check

`integrity/continuity.py` marks a track that appears or vanishes (silence over 60 s splits a
track) above 3,000 m, more than 0.3 degrees inside the box, more than 60 s from the hour boundary,
and while heard by 4+ receivers. All limits are project choices. On 7 wide-box hours
(1,773 aircraft-hours, `scripts/run_continuity.py`) a first version without the receiver rule
marked 50 track ends: 35 were coverage gaps at 3-4.5 km heard by 0-1 receivers, 6 were single
reports at the Rochester airport position (43.12 N 77.66 W) with altitudes up to 36,027 m, 9 were
short tracks heard by 15-36 receivers. With the receiver rule 8 ends in 4 aircraft remain: a3e587
(above) and three tracks of 1-2 reports heard by 15-27 receivers, two of them on different days
near 44.17 N 76.0 W. Across the 7 hours there are 15 tracks of 1-3 reports; most sit at the box
edge, and no others are near 44.17 N 76.0 W, so the area is not a hotspot. All 15 receivers of
ad2c19 also heard abef2f. Cause not known; such well-heard single-report tracks inside the box
are rare (3 in 1,773 aircraft-hours).

The Rochester reports lie within about 1 km of the KROC reference point (43.119 N 77.672 W),
marked airborne and heard by 0-1 receivers. A ceiling check (`above_ceiling`, 60,000 ft; highest
certified business-jet ceiling is 51,000 ft) finds 1 of 1,388,546 airborne reports in 7 hours:
the 36,027 m one. The other two (6,988 m and 9,449 m) are below any ceiling. A rule for "high
at an airport" does not work: in the same 7 hours 14 normal overflights (13-28 receivers, long
tracks) passed within 2 km of KROC above 3,000 m. What sets the three apart is the receiver: two
were heard only by receiver 1408232655, which hears 86% of all reports in the box and is the
only receiver for 2,439 reports within 2 km of KROC (nearly all 0-1 receiver reports there), so it
is most likely at or near the airport. The raw messages (`position_data4`, 2026-11-17 11Z) settle
two of them: a78891 sent 482 and a8bf73 657 position messages that hour, all surface positions
(DF 17 type codes 7-8, altitude 0) at the same KROC spot, and no airborne position at all. The
aircraft were parked. The "airborne at 36,027 m / 9,449 m" exists only in the state vectors: an
artefact of how the state vectors were built, not a broadcast fault. A check on state vectors
alone would blame the aircraft; the raw message type shows the truth. Over all 7 hours
(`scripts/run_surface_check.py`, raw message counts per aircraft counted on the server) 1-3
aircraft per hour sent only surface positions, and only these two had airborne state vectors
(2 reports in 1,773 aircraft-hours): the artefact is rare. a9fc34 is a different case: it also
sent airborne positions (574-report track), so its one KROC report is not explained by this.
That report is the first of its track: a 28 s old position at KROC with 6,988 m and no receiver,
then 969 s of silence, then the track resumes 2.7 km away at 69 m (taking off) and climbs away.
The aircraft was on the ground; the first state vector paired a stale ground position with an
altitude no position message supports. The freshness rule (position at most 10 s old) already
removes it; the wide-box scripts did not apply that rule yet. Reports heard by
one receiver are not corroborated and the checks above already require 2-4 receivers.

### Wide box: freshness and the jump check

Applying the freshness rule to the wide-box scripts removes only 3 rows in 7 hours (keeping one
row per position update already leaves almost only fresh rows); footprint, continuity and ceiling
results are unchanged. The jump check, run on the wide box for the first time (1,772 aircraft-hours),
flags 18 aircraft. 9 of them flag within the same second on 2026-11-19 20Z: the data has no row
for any aircraft for about 2.5 s, and the first row after the gap carries a position from before
the gap under a new time, so the next row looks like a 780 m/s jump. Many aircraft failing at
the same moment points at the data path, not the aircraft (a common-mode event).
`integrity/common_mode.py` blames a flag on the data path when 5+ aircraft are flagged within
1 s of it: 9 flags go to the data path, 9 stay against aircraft. Of those 9, two sit at the
start of an hour (another data boundary). The other seven share one pattern: a 1.9-5.6 s step
that covers too little ground (45-180 m/s), then one catch-up step at 618-842 m/s, then normal
flight. The flagged row repeats an old position under a new time: the same stale-position
artefact as the gap event, for one aircraft. All 18 wide-box jump flags are data artefacts, none
an aircraft fault. `kinematics.stale_position` labels a flag as an old position under a new time
when the track that skips it is plausible, the step out of it is not, and the flagged point lies
on the track between its neighbours but was reached too slowly. With the common-mode split, all
18 flags get a label (9 common-mode, 9 stale, 0 unexplained). On 277 real reports moved 1 km and
5 km in a random direction, the stale label was given 0 times for each: it does not excuse a
wrong position.

### Planted altitude spikes

`scripts/planted_climb.py`: 200 real tracks (2026-11-19 20Z, wide box), one report per track
raised by a fixed amount. Clean tracks: 0 climb flags.

| Spike | Found | Extra flags |
|---|---|---|
| 1,000 m | 200 / 200 | 0 |
| 300 m | 197 / 200 | 1 |
| 100 m | 170 / 200 | 21 |
| 50 m | 14 / 200 | 16 |

The floor is 61 m/s times the gap plus two 25 ft steps, so 50 m is mostly below it and a 300 m
spike after a 5.7 or 16.4 s gap is physically possible (the 300 m misses). The extra flags were
the same blame shift the jump check had before its look-back fix: a missed spike became the
trusted reference and the next, correct report was flagged. A plain look-back was not enough:
near the floor the report after the spike fits both neighbours, and the good report before the
spike was blamed. The check now blames whichever of the two sits further from the straight line
between the reports on either side. Same tracks after the change: 1,000 m 200 / 200, 300 m
198 / 200, 100 m 190 / 200, 50 m 30 / 200 found, and 0 extra flags at every size.

On all 7 wide-box hours (1,772 aircraft-hours) it flags one report: a3a578, 2026-11-15 18Z, in a
steady climb of about 20 m/s, one report 62 m below the line between its neighbours, heard by
33 receivers. A single bad altitude in the data, correctly isolated.

## 4. Coverage finding (input to the MLAT part)

Share of reports heard by 4+ receivers (needed for a multilateration fix), 3 hours:
below 2 km 0-6%, 2-4 km 16-46%, above 7 km 94-100%. Below 1 km only 66-84% are heard by 2+
receivers. The community network is weakest exactly in the approach and surface zone.

## 5. Limitations

- No confirmed real fault was observed; detection is shown with injected faults. One candidate
  (a3e587, section 3) cannot be confirmed from this data.
- Footprints are trained on 2 hours inside a 1-degree box; edge cells are thin. A planted test
  shows the footprint check has little power at this scale: for 298 of 300 sampled reports the
  receivers that heard them already cover every covered cell at their altitude. On a 4 x 4 degree
  box (185-229 receivers per hour), with 2+ experienced receivers required and a 0.3 degree edge
  band excluded, planted faults are found 123 of 123; real flags 34 / 135,446, 0 / 90,388,
  0 / 80,394 judged reports in three rotations. The 34 sit in 4 aircraft (1-2% of their reports).
  Training on 6 hours instead of 2 does not remove them: 53 / 161,359 flagged, planted 121 / 121
  found. 50 of the 53 are smooth tracks (no jump flags) whose receivers know cells 1-3 cells away
  at the same altitude: the receivers' range edge, not faults. A tolerance of N cells
  (`margin_cells`) trades false flags for detection (same hours, 300 sampled reports):

  | Margin | Real flags | Planted, random far cell | Planted, 2-10 cells away |
  |---|---|---|---|
  | 0 | 53 | 121 / 121 | 19 / 19 |
  | 1 | 24 | 62 / 122 | 9 / 19 |
  | 2 | 12 | 56 / 123 | 5 / 22 |
  | 3 | 3 | 52 / 124 | 2 / 22 |

  Half of the planted cells sit next to a cell the receivers know, so footprints are patchy and
  the margin-0 result is optimistic. Within 10 cells, 281 of 300 reports could not be planted at
  all (their receivers know every covered cell nearby).
- Those planted tests chose target cells the receivers had never heard, so they overstate
  detection. Moving 300 real reports a fixed distance in a random direction, keeping their
  receivers (`scripts/footprint_detection.py`), margin 0 finds 0 / 223 at 25 km, 1 / 192 at 50 km,
  0 / 143 at 100 km and 3 / 69 at 200 km (judged moves only); larger margins find fewer. With about
  200 receivers in the box, each one has heard most of it, so who heard a report says almost
  nothing about where the aircraft is. In dense crowdsourced coverage the footprint check is not a
  position check; it only marks rare cases such as a3e587. Checking a position independently needs
  receive times: on LocaRDS, claims moved 25 km are flagged 99.8-100% of the time by a receive-time
  check (AR-002 section 3). Default margin stays 0.
- Weights in the trust score are design choices, not from a standard.
- OpenSky data quality depends on volunteer receivers; results describe this area and period.

## 6. References

See [docs/REFERENCES.md](../REFERENCES.md). Data: The OpenSky Network, https://opensky-network.org
(citation in [docs/OPENSKY-RULES.md](../OPENSKY-RULES.md)).
