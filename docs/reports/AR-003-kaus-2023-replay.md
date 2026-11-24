# AR-003: Austin 2023-02-04, what crowd-sourced ADS-B saw of the runway 18L near-collision

| | |
|---|---|
| Event | FedEx 1432 (B767, landing) and Southwest 708 (B737, departing), runway 18L, KAUS, 2023-02-04 about 06:40 CST, dense fog |
| Data | OpenSky `state_vectors_data4`, 12-13Z, box 30.10-30.30 N, 97.80-97.55 W (one hour, `build_query`) |
| Run | `uv run python scripts/case_kaus_2023.py` |
| Code | `surface/runway.py` (runway position, occupancy, short final, conflict), `tests/test_runway.py` |

## 1. Summary

1. The NTSB found the two airplanes came within 150-170 ft on runway 18L; the tower had no surface
   detection equipment, and the controller could not see Southwest in the fog.
2. Crowd-sourced ADS-B shows FedEx on final and crossing the 18L threshold at 12:40:28, but has an
   8 s gap exactly over the closest approach, and no Southwest report at all until it was 2,024 m
   down the runway and lifting off.
3. Replayed through runway-occupancy logic, this data gives 0 alerts. The logic is not the problem;
   the receivers never saw Southwest on the ground. Every ground report in the hour comes from one
   patch about 2 km west of runway 18L.
4. Lesson for KSYR: surface safety logic is only as good as the surface coverage feeding it. It
   needs receivers on the airfield (the ASDE-X / ASSC / SAI approach), not distant hobby receivers;
   AR-002 sizes that network.

## 2. What the NTSB established

| Fact | Source |
|---|---|
| Southwest cleared for takeoff on runway 18L; FedEx told to continue its approach to the same runway | NTSB DCA23FA149 |
| FedEx cleared to land just after 06:34 CST (12:34Z), about six minutes from the airport; Southwest ready to depart about four minutes later | NTSB press release 2024-06-06 |
| FedEx began the go-around having "just crossed the runway 18L threshold", Southwest 1,020 ft down the runway | NTSB DCA23FA149 |
| Closest point 150-170 ft, less than the 180 ft length of the B767 | NTSB DCA23FA149, press release |
| Controller unable to see Southwest because of dense fog; the tower "did not have surface detection equipment" | NTSB DCA23FA149, press release |
| Recommendation A-24-10: surface detection equipment that tracks arriving and departing aircraft at airports without it | NTSB DCA23FA149 |

Clock times for the takeoff clearance and the closest point are not on the NTSB pages read; they are
not assumed here.

## 3. What the data shows

Runway 18L from FAA data (AirNav): 18L end 30.203830 N 97.657891 W, 36R end 30.179091 N 97.657243 W,
9,000 x 150 ft, 18L end elevation 491.6 ft. Height above the runway uses GNSS altitude, which comes
in 25 ft (7.6 m) steps, so heights near the ground are coarse.

| Time (UTC) | FDX1432 (a30ffd) | SWA708 (aa9b42) |
|---|---|---|
| 12:37:51 | first report in the box | |
| 12:39:37 | on 2 NM final to 18L (from 2.9 km out, within 6 m of the centreline) | no report |
| 12:40:28 | first report past the threshold: 10 m along, about 3 m above the runway | no report |
| 12:40:28-12:40:36 | **no report for 8 s** | no report |
| 12:40:36 | 589 m along, climbing 9.8 m/s: the go-around | no report |
| 12:40:56 | | first report: 2,024 m down 18L, about 3 m up, 79 m/s, heard by 2 receivers |
| 12:42:31 | | last report |

The FedEx threshold crossing at 12:40:28 matches the NTSB description of where the go-around began,
which places the closest approach in the 8 s with no FedEx data. Southwest's taxi, line-up and
takeoff roll are missing entirely: 95 position reports, none on the ground.

The hour has 982 rows marked on the ground, from 7 aircraft. All of them lie 755-1,120 m north of
the 18L threshold and 1,610-2,060 m west of the centreline, one patch near the terminal. No ground
report anywhere on runway 18L or the taxiways to it.

## 4. Runway-occupancy logic on this data

`surface/runway.py` turns a position into metres along and across the runway centreline. An
aircraft occupies the runway when it is on the pavement (plus 20 m) and within 30 m above it; it is
on short final when it is lined up within 200 m, up to 2 NM before the threshold and below 300 m.
An alert needs one aircraft occupying the runway and another on final. These boxes are project
choices, not the FAA's safety-logic parameters.

Replayed second by second over the hour (positions up to 5 s old): 3 Southwest reports fall inside
the runway box, all at 12:40:56 or later, when FedEx had already gone around. Runway alerts: 0.

## 5. What it would have taken

The NTSB timeline puts Southwest on or entering the runway around 12:38Z (ready about four minutes
after the 12:34Z landing clearance), while FedEx was between 2 NM final (12:39:37) and the threshold
(12:40:28). With Southwest visible on the runway, the same logic would have alerted as soon as
FedEx entered the final box, about 50 s before it reached the threshold; that estimate rests on the
NTSB's relative times, not on data. It needs what this network lacked: receivers placed to see the
runway surface. That is what the FAA's surface systems do with airfield sensors, and what AR-002
designs for KSYR (10-12 sensors with depth on every surface target).

## 6. Limitations

- One hour of OpenSky state vectors; 2023 has no receive-time table, so no MLAT or receive-time check.
- OpenSky shows only what its volunteer receivers heard; Southwest may have been transmitting on the
  ground. The data cannot tell whether it was silent or simply unheard.
- GNSS altitude steps of 25 ft; heights near the ground are approximate.
- The 50 s figure is an estimate from NTSB relative times.

## 7. References

See `docs/REFERENCES.md`: NTSB DCA23FA149 and the 2024-06-06 press release; AirNav KAUS runway data;
OpenSky Trino.
