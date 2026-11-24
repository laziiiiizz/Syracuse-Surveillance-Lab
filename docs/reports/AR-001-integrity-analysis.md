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
| F6 | Near the limit, the look-back from F2 still blamed the good report before a bad one (6 wrong flags at 500 m). | When the next report fit both candidates, the older trusted report lost by default. | Blame the report that sits further from the straight line between its neighbours (same rule as the climb check). 500 m planted errors: found 19 -> 25 of 35, wrong flags 6 -> 0; 1-5 km unchanged (35/35, 0 wrong); real hours unchanged (7 KSYR hours 0 flags, wide box 18 / 1,773). |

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
flags 18 aircraft. 9 of them flag within the same second on 2026-11-19 20Z: no aircraft is heard
for about 2.5 s (rows keep coming every second, but the last-contact time of 100 of 101 aircraft
stands still), and the first row after the gap carries a position from before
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

**Steady climbs.** The per-report allowance of two altitude codes (15.24 m) is generous when
reports are close together: 46.6% of consecutive position reports in the ten KSYR hours are under
1 s apart, and at two reports a second a steady 91 m/s climb never fails a single step. A second
check, `sustained_climbs`, compares each report with the last one at least 10 s earlier, where the
same allowance adds only 1.5 m/s, after leaving out reports the spike check already flagged. On
20 real tracks (2026-11-14 15Z) with a planted steady extra climb for 30 s, the spike check alone
caught 9 at 70 m/s and the sustained check 19, the two together all 20 (`scripts/planted_steady.py`;
from 80 m/s the spike check alone catches all 20). On the ten real hours (485 aircraft-hours) it flags
nothing, and every verdict file is byte-identical with and without it.

The position jump check has the same gap: two position errors (185 m) per report let 770 m/s
through at two reports a second, and a steady 600 m/s track reported every 0.5 s gets no jump flag
at all. `sustained_jumps` applies the same 10 s comparison (allowance 18.5 m/s). With extra speed
added along each of the same 20 tracks' direction of travel for 30 s, +300 m/s was caught 10/20 by
the jump check and 19/20 by the sustained check; at +200 m/s the slower aircraft stay under 400 m/s
and are rightly not flagged. On 2,258 real aircraft-hours (10 KSYR, 7 wide-box) it flags nothing.

### One verdict per report

`scripts/analyze_hour.py` runs the checks together and gives every position report one of the
three states the FAA ADS-B position check uses: Valid, Invalid, or Unknown when there is not enough
to judge (`integrity/verdict.py`). A stale row is Unknown, not Invalid, and so is a report heard by
only one receiver, since nothing independent backs it. Each track also gets a grade of 0-3
independent confirmations: heard by 2+ receivers, altitude agreeing with neighbouring traffic,
motion inside physical limits.

| Hour (KSYR box) | Reports | Valid | Invalid | Unknown (one receiver) | Grade 3 / 2 / 1 / 0 |
|---|---|---|---|---|---|
| 2026-11-08 13Z | 13,167 | 99.64% | 0 | 47 | 15 / 29 / 0 / 0 |
| 2026-11-10 22Z | 17,569 | 98.29% | 0 | 300 | 23 / 34 / 0 / 0 |
| 2026-11-12 03Z | 8,502 | 98.01% | 0 | 169 | 7 / 25 / 0 / 0 |
| 2026-11-14 15Z | 11,398 | 98.20% | 0 | 205 | 12 / 25 / 0 / 0 |
| 2026-11-15 18Z | 16,202 | 98.91% | 0 | 176 | 15 / 42 / 0 / 0 |
| 2026-11-17 11Z | 13,227 | 99.50% | 0 | 66 | 20 / 26 / 0 / 0 |
| 2026-11-19 20Z | 16,946 | 96.18% | 0 | 647 | 17 / 43 / 2 / 0 |

To show the pipeline can say anything but Valid, three faults were planted in 2026-11-14 15Z
(a 5 km position jump, a 600 m altitude spike, a 20 km altitude): exactly those three reports came
out Invalid (jump; climb; climb + ceiling), no other report changed, and the three tracks dropped
to grade 1. Two limits: most tracks stop at grade 2 because the altitude cross-check needs 5
neighbours within 1,500 m and 20 fresh readings, which most aircraft in a small box do not have;
and no row came out stale, because only the first row of each position is kept.

**A fresh hour.** The limits above were set on the seven hours in the table. 2026-11-22 16Z was
downloaded afterwards and run once with nothing changed: 17,406 reports from 50 aircraft, 96.02%
Valid, 689 Unknown (one receiver), feed health OK with 0 outage seconds, and 4 Invalid, all from
the climb check:

| Time (UTC) | Aircraft | What the raw rows show | Receivers |
|---|---|---|---|
| 16:49:55 | adbf26 (EJA985) | At 12,192 m, one report 53 m lower, the next back at 12,192 m; geo altitude drops by the same 53 m in the same report | 15 |
| 16:27:38, 16:27:49, 16:30:45 | ace263 (N9293J) | Near 1,000 m, barometric altitude swings 1,036 / 975 / 1,250 / 1,310 / 1,036 m within 15 s and again 853 / 1,158 / 853 m three minutes later; geo altitude jumps too, but not in step | 1-2 |

Neither is a false alarm in the sense of a good report flagged: no aircraft can drop 53 m and
climb back within two seconds. EJA985 was heard by 15 receivers, so the bad value is what the
aircraft sent, one report in an otherwise steady track. For N9293J the cause is not proven: a
faulty altitude source and poor reception (one or two receivers) both fit, and this data cannot
tell them apart.

Two more unseen hours, run the same way, gave no Invalid report: 2026-11-21 02Z (night, 11,041
reports from 39 aircraft, 95.86% Valid) and 2026-11-20 13Z (17,369 reports from 61 aircraft,
98.84% Valid), feed health OK in both. Across the ten KSYR hours the Valid share stays within
95.9-99.6%, and every report the checks call Invalid has a physical reason in the raw rows.

### Live-style replay

`scripts/stream_hour.py` replays a cached hour report by report: each report gets the verdict it
would get on arrival, from the last 60 s of its own aircraft only, and again after each of the next
three reports. Over three hours (45,750 reports: 2026-11-14 15Z, 2026-11-19 20Z, 2026-11-22 16Z)
all but 4 verdicts equal the batch verdict on arrival. The 4 are all ace263 (N9293J) in 16Z, the
erratic altitude track above: two of its Invalid reports are called Valid on arrival and Invalid
two reports later, once the look-back has seen what followed, and two reports are called Invalid
on arrival and cleared one report later, so a live display would have shown two brief false
flags. EJA985's single bad altitude is Invalid on arrival. The work per report is a median 0.43-0.44 ms
and at most 8.1 ms on a laptop in Python; network and decoding delays are not part of this.

Against the ICAO A-SMGCS Manual (Doc 9830, 4.2.5: "The latency and validation of surveillance
position data for aircraft and vehicles should not exceed 1 second"), the processing time is far
inside the budget, but validation is not always: the 4 look-back verdicts settle one or two reports
(about 1-3 s) after arrival, and the sustained climb and jump checks need 10 s of reports by design.
The guard gives its final answer within the second for 99.98% of reports; for ambiguous or slowly
growing faults it needs longer, and a live system would have to show those reports as unconfirmed.

A simple display rule handles the transient flags. Showing Invalid whenever it is the current verdict
puts 2 false Invalid marks on the screen in 16Z (both ace263, cleared one report later) besides the 4
real ones. Showing Invalid only after it has held for two evaluations in a row (on arrival and after
the next report) shows 0 false and all 4 real Invalid reports, at the cost of one more report, about
a second, before any Invalid appears (`scripts/stream_hour.py`, `CONFIRM_AFTER`).

### Feed health against the 99.9% budget

The FAA requires at least 99.9% availability for each surveillance sensor, about 86 s of outage a
day, 3.6 s an hour. `integrity/health.py` counts a second as outage when at least half of 5+
tracked aircraft have not been heard for over 2 s, or when rows stop altogether after a second
with traffic; the hour is OK within budget, OFFLINE above half the hour, DEGRADED between.
`scripts/feed_health.py` over all 14 cached hours (7 KSYR box, 7 wide box, up to 397 aircraft):

| Hours | Outage seconds | State |
|---|---|---|
| 13 of 14 | 0 | OK |
| 2026-11-19 20Z (KSYR and wide box) | 1 (20:29:11 UTC) | OK |

The one event is the common-mode gap above, found here a second, independent way. The raw rows
show its real length: the median time since last contact rises 0.48, 1.48, 2.48 s and then resets,
so reception stopped for about 2.5 s, of which the 2 s rule counts the last second. Even at 2.5 s
the hour stays inside 3.6 s. A first version missed one case: a second with no rows at all
produced no outage; a test now covers it. Limits: OpenSky is the data path here, not a sensor, so
this measures the feed we receive; one hour is too short to judge a daily budget.

### From findings to tickets

Controllers log a dropped false target or a degraded system on FAA Form 7230-4 and hand
unexplained alerts to Technical Operations (JO 7210.3, JO 7110.665). `integrity/tickets.py` turns
each finding into that kind of record: category, severity, evidence and next action. Categories, in
order: data path (outage, common-mode event, old position under a new time), nuisance (first or
last 10 s of an hour), real event (3+ unexplained flags on one aircraft), false target (one bad
report). A data-path explanation wins, because many aircraft failing together is not an aircraft
fault. `scripts/make_tickets.py` on the 7 wide-box hours writes `data/tickets_wide.csv`:

| Category | Tickets | What they are |
|---|---|---|
| Data path | 19 | the 18 jump flags above (9 in the 20:29:11 common-mode event, 9 old positions; speed in 21-180 m/s, out 618-1,273 m/s) and the 20:29:11 outage |
| False target | 1 | a3a578, 2026-11-15 18:37:12, one altitude report off its climb (92 m/s vertical) |
| Real event | 0 | |
| Nuisance | 0 | the two flags at the start of an hour already carry the old-position label |

No real event in real data, so the path was tested by planting: copies of two real tracks under
new addresses, one with a single report moved 5 km (one false-target ticket, medium) and one with
three (three real-event tickets, high). Limits: the categories and severities are project choices,
and "real event" means worth a person's look, not a proven aircraft fault.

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
