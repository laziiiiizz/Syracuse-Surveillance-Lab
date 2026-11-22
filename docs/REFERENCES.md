# References

Every number and claim in the code and reports points here. "Not verified" marks anything
still to be checked.

## Saab and FAA systems

| Claim | Source |
|---|---|
| Sensis (Syracuse) built ASDE-X for the FAA; ASDE-X combines surface radar, multilateration and ADS-B; deployed at 35 US airports. | [FAA ASDE-X](https://www.faa.gov/air_traffic/technology/asde-x), [FlightGlobal](https://flightglobal.com/asde-x-now-complete-at-35-us-airports/102378.article), [Aviation Week](https://aviationweek.com/saab-sensis-finishes-asde-x-rollout-under-faa-contract) |
| Saab acquired Sensis in 2011. | [AIN](https://backend.ainonline.com/aviation-news/air-transport/2011-07-11/saab-acquisition-sensis-will-broaden-swedish-companys-atm) |
| The FAA Surface Awareness Initiative (SAI) uses ADS-B data from aircraft and vehicles; targets that do not broadcast are not seen. 100 towers installed, about 220 airports planned. | [FAA newsroom](https://faa.gov/newsroom/trumps-transportation-secretary-sean-p-duffy-announces-milestone-air-traffic-control), [AviationPros](https://www.aviationpros.com/airport-business/news/55402486/faa-deploys-surface-safety-technology-at-100th-airport) |
| Saab Aerobahn runway and surface safety service is operational at Syracuse (KSYR) under SAI. | [Saab newsroom](https://www.saab.com/markets/united-states/us-newsroom/stories/2026/saab-technology-helps-enhance-safety-at-syracuses-airport) (vendor source) |
| uAvionix FlightLine is another SAI system. | [uAvionix](https://uavionix.com/flightline-for-airports) (vendor source) |
| Saab surface MLAT target accuracy 7.5 m or better (ED-117). | [Saab ICAO presentation 2015](https://www.icao.int/sites/default/files/sp-files/SAM/Documents/2015-SEMAUTOM/Ses3%20Pres03%20SAAB.pdf) (vendor source) |

## OpenSky data

| Claim | Source |
|---|---|
| Query rules, partitions, units. | [OpenSky Trino guide](https://openskynetwork.github.io/opensky-api/trino.html) |
| About 80% of OpenSky receivers are low-cost without GPS time sync. | [Localization competition paper](https://ar5iv.labs.arxiv.org/html/2209.13669) |
| Localization accuracy about 25 m with GPS-synced receivers, 78 m with mostly unsynced receivers. | [Localization competition paper](https://ar5iv.labs.arxiv.org/html/2209.13669) |
| LocaRDS: public reference data with receiver positions and timestamps. | [LocaRDS paper](https://arxiv.org/pdf/2012.00116) |
| Location-drift detection by cross-checking reports against each receiver's learned coverage. | [Darabseh et al., JOAS](https://journals.open.tudelft.nl/joas/article/download/7733/6061?inline=1) |
| Timing-based anomaly detection on OpenSky data found sensor and transponder faults. | [Baege et al., JOAS](https://journals.open.tudelft.nl/joas/article/download/7205/5910?inline=1) |
| Checked on this account 2026-11-21: `position_data4.sensors` = array(serial, mintime, maxtime); one hour over KSYR had 37 aircraft and 25+ receivers; no receiver-location table in `SHOW TABLES`. | `scripts/probe_schema.py`, `scripts/probe_coverage.py` |

## Multilateration

| Claim | Source |
|---|---|
| LocaRDS: 50.9 million aircraft positions, 323 sensors with positions, time of arrival and signal strength per reception; Central Europe; CC BY-SA 4.0; Zenodo record 4739276, 8 subsets of 426-460 MB. Sensor locations come from the OpenSky sensor list. | [LocaRDS paper (Sensors 2021, 21, 5516)](https://www.mdpi.com/1424-8220/21/16/5516/html), [arXiv 2012.00116](https://arxiv.org/pdf/2012.00116), [Zenodo](https://zenodo.org/record/4739276) |
| No public list of OpenSky receiver positions for the KSYR area was found (REST API docs searched); `GET /states/own` covers only the user's own receivers. | [OpenSky REST API](https://openskynetwork.github.io/opensky-api/rest.html) |
| Barometric altitude used as a known constraint in OpenSky localization work; accuracy 25 m (synced) to 78 m (mostly unsynced receivers). | [Localization competition paper](https://ar5iv.labs.arxiv.org/html/2209.13669) |
| Competition data mixed GPS-synchronized sensors with others suffering clock drift (45 initially synchronized, 200+ drifting). | [Localization competition paper](https://ar5iv.labs.arxiv.org/html/2209.13669) |
| Measured here, LocaRDS subset 5: sensors with `good=TRUE` (41 of 716) share a clock (median pairwise time-difference error vs ADS-B truth 123 m); all others are off by billions of metres. Six GRX1090/Radarcape sensors show a constant ~36,150 m (~120.6 us) offset. Excluding sensors with median error > 300 m (chosen on rows 1-100k) and solving rows 100k-200k: median error 288 m overall, 103 m with 5+ receivers (p90 458 m). | `scripts/inspect_locards.py`, `scripts/inspect_locards_sensors.py`, `scripts/run_locards_mlat.py` |
| Measured here, clock-offset calibration from aircraft of opportunity (calibration rows 1-100k, anchor sensor 143): five GRX1090 sensors offset -36,150 to -36,236 m (~120.6 us). Evaluation rows 100k-200k: without correction 29 usable sensors, 7,053 fixes, median 331 m; with correction 36 sensors, 10,187 fixes, median 98 m; 5+ receivers median 53 m, p90 301 m, 68.6% under 100 m. Cause of the GRX1090 offset not verified. | `src/surveillance_lab/mlat/calibration.py`, `scripts/run_locards_mlat.py` |
| Measured here, fix-quality gate (radio horizon for every receiver; residual RMS <= 300 m with 4+ receivers), evaluation rows 100k-200k after offset correction: 91.5% of 10,187 fixes accepted; accepted median 82 m (4 rx p90 382 m, 5+ rx median 50 m, p90 243 m, 72% < 100 m); rejected median 4,399 km, 0.1% < 100 m. 3-receiver accepted p90 still 54 km. | `scripts/run_locards_mlat.py` |
| KSYR about 43.111 N, 76.106 W (43 06 40 N, 076 06 23 W), field elevation 421.1 ft; runway 10/28 9,013 ft, 15/33 7,499 ft; runway 10 end 43.1081949, -76.1261862; runway 15 end 43.1212274, -76.1128335. Official ARP not confirmed. | [Wikipedia](https://wikipedia.com/wiki/Syracuse_Airport), [AirportGuide](https://airportguide.com/airport/info/SYR), [FlightAware 10/28](https://flightaware.com/resources/airport/SYR/runway/10/28), [FlightAware 15/33](https://flightaware.com/resources/airport/SYR/runway/15/33) |
| Measured here, placement model (HDOP, independent range-difference noise, no terrain): 25 surface + 8 approach targets, 24 candidate sites 2-6 km out. Worst HDOP 4.17 (4 sensors), 3.35 (6), 3.15 (8). With 50 m range noise (LocaRDS best sensors 33-60 m): worst 158-209 m. Meeting 7.5 m (ED-117) at the worst target needs ~6-8 ns timing. | `src/surveillance_lab/mlat/geometry.py`, `scripts/run_placement.py` |
| Measured here, HDOP model check on LocaRDS (accepted fixes, 4+ receivers, offset-corrected, n 4,722): measured median error rises with HDOP (43 m at HDOP <= 1 to 314 m at > 8); prediction HDOP x 50 m matches at HDOP <= 1 and is 2-3x conservative at high HDOP; rank correlation 0.29 (0.62 without correction). | `scripts/run_locards_mlat.py` |
| WGS84 ellipsoid: a = 6,378,137 m, e^2 = 6.69437999014e-3. | NIMA TR8350.2 (standard constants; not re-checked online) |
| LocaRDS groups receptions of one transmission by timestamp and payload; "a small number of falsely grouped measurements remains as noise in the data". Timestamps are nanoseconds since the start of the recording and "might be subject to drift of varying degree or even broken". Position reports are broadcast twice per second. | [LocaRDS paper (arXiv 2012.00116)](https://ar5iv.labs.arxiv.org/html/2012.00116) |
| ASTERIX CAT021 Ed. 2.6 (EUROCONTROL-SPEC-0149-12, 21 Dec 2021): data block = CAT (1 octet, 021) + LEN (2 octets, whole block) + records; record = FSPEC + items in UAP FRN order. UAP: FRN 1 I021/010 (2 octets), FRN 6 I021/130 (6), FRN 11 I021/080 (3), FRN 21 I021/145 (2). I021/010 = SAC, SIC. I021/080 = 24-bit address. I021/130 = latitude, longitude, 3 octets each, two's complement, LSB 180/2^23 deg. I021/145 = flight level, two's complement, LSB 1/4 FL. | [EUROCONTROL CAT021 Ed. 2.6](https://www.eurocontrol.int/sites/default/files/2021-12/asterix-adsbtr-cat021-part12-v2-6.pdf) |
| FSPEC: one bit per FRN, 7 per octet from bit 8 down, bit 1 (FX) set when another FSPEC octet follows. | Same document (FSPEC / FX definitions) and the general ASTERIX record structure; ASTERIX Part 1 itself not read |
| USGS 3DEP elevation products are public domain; 1 arc-second DEM tile n44w077 (covers 43-44 N, 77-76 W), GeoTIFF, edition 2026-03-16, found through the TNM Access API. Bare earth: no buildings or trees. | [data.gov 3DEP 1 arc-second](https://catalog.data.gov/dataset/1-arc-second-digital-elevation-models-dems-usgs-national-map-3dep-downloadable-data-collec), [tile](https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/historical/n44w077/USGS_1_n44w077_20260316.tif) |
| KSYR surveyed field elevation 421 ft (128.3 m) MSL; reference point about 43.1112 N, 76.1063 W. The DEM gives 125.8 m there. | [airport-data.com](https://airport-data.com/airport/SYR/), [SkyVector](https://skyvector.com/airport/SYR/Syracuse-Hancock-International-Airport) |

## Live feed

| Claim | Source |
|---|---|
| `/states/all` uses API credits; smaller bounding boxes cost fewer; HTTP 429 with `X-Rate-Limit-Retry-After-Seconds` when rate-limited; OAuth2 client credentials required for accounts created since mid-March 2025. Registered users 4,000 credits/day. | [OpenSky REST API](https://openskynetwork.github.io/opensky-api/rest.html) |
| Anonymous limit 400 credits/day. | Not verified (third-party README: [opensky-client](https://awesome.ecosyste.ms/projects/github.com%2Flunyaadev%2Fopensky-client)) |
| State vector field order (0 icao24, 1 callsign, 3 time_position, 5 longitude, 6 latitude, 7 baro_altitude, 8 on_ground). | [OpenSky REST API](https://openskynetwork.github.io/opensky-api/rest.html) (field table not re-read in this session; parser checked against live responses: positions inside the KSYR box) |
| Measured here, 5-minute anonymous watch over KSYR (2026-11-21 19:06-19:11 UTC): 20 polls, request time 336-3,305 ms, 9 aircraft, 0 flags; oldest position age per response median 327 s, max 464 s. | `scripts/live_watch.py` |
| Measured here, with the 10 s freshness filter (2026-11-21 19:25-19:28 UTC): 12 polls, 1-2 stale aircraft dropped per poll, oldest position used median 3 s, max 10 s; 0 flags. | `scripts/live_watch.py` |

## Coverage

| Claim | Source |
|---|---|
| Radio horizon between two antennas: d = 4.12 (sqrt h1 + sqrt h2) km, h in metres, 4/3 effective Earth radius; weather can shorten it. | [Wolfram formula repository](https://resources.wolframcloud.com/FormulaRepository/resources/Radio-Horizon-Distance), [ATIS glossary](https://glossary.atis.org/glossary/radio-horizon-range-rhr/) |
| ADS-B reception needs line of sight; power, antenna gains, distance, Earth curvature and obstacles also limit it. Sensor placement for ADS-B security. | [Towards Security-Optimized Placement of ADS-B Sensors](https://arxiv.org/pdf/2204.01994) |
| Measured here, KSYR box, 3 hours (11-14 15Z, 11-19 20Z, 11-12 03Z): reports heard by 4+ receivers below 2 km altitude 0-6%; 2-4 km 16-46%; above 7 km 94-100%. 49-78 receivers per hour. | `scripts/run_coverage.py` |

## Altitude cross-check

| Claim | Source |
|---|---|
| Scoring a track by whether its geometric-minus-barometric altitude fits the spread of nearby targets is an established approach. | [USPTO 11867796](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11867796) |
| Nearby aircraft's ADS-B altitudes can confirm or flag an aircraft's barometric altitude. | [USPTO 11733037](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11733037) |
| Geometric/barometric offsets grow with altitude; much of the distribution is 300-500 m. | [MDPI Engineering Proceedings 28(1) 8](https://mdpi.com/2673-4591/28/1/8) |
| Study of geometric and barometric altitude in ADS-B messages. | [Journal of Navigation](https://cambridge.org/core/journals/journal-of-navigation/article/study-on-geometric-and-barometric-altitude-data-in-automatic-dependent-surveillance-broadcast-adsb-messages/F44587C944F9C41E7B88A96419EBFAF7) (not read in full) |
| Measured here, KSYR box: hourly median geo - baro ranged from -234 m (2026-11-14 15Z) to +130 m (2026-11-19 20Z) across 7 hours. | `scripts/run_altitude.py` |

## Freshness

| Claim | Source |
|---|---|
| ADS-B Out must transmit position and velocity at least once per second while airborne or moving on the surface; geometric position latency at most 2.0 s (14 CFR 91.227). | [eCFR 91.227](https://www.ecfr.gov/current/title-14/chapter-I/subchapter-F/part-91/subpart-C/section-91.227) |
| DO-260B nominal airborne position and velocity rate: 2 per second (0.4-0.6 s). | [ICAO ADS-B Out overview](https://www2023.icao.int/NACC/Documents/Meetings/2021/ADSB/P01-OverviewADSBOut-ENG.pdf) |
| Measured here, 7 KSYR hours: freshness by message age (lastcontact and lastposupdate within 10 s) keeps 331 aircraft vs 151 with "both altitudes changed"; 0 altitude flags in both. | `scripts/run_altitude.py <hour> age|changed` |

## Physics limits

| Claim | Source |
|---|---|
| Fastest reported airliner ground speed about 825 mph (369 m/s), British Airways, Feb 2020, jet-stream tailwind. No official records exist for commercial ground speed. | [Flightradar24](https://www.flightradar24.com/blog/flight-tracking-news/special-event/british-airways-sets-new-transatlantic-speed-record/), [Popular Science](https://www.popsci.com/plane-air-ground-speed/) |
| ADS-B Out position accuracy must be better than 0.05 NM (92.6 m), 95% certainty (NACp 8), 14 CFR 91.227(c)(1)(i). A time-limited FAA exemption (No. 12555) existed from 2020; current status not verified. | [eCFR 91.227](https://www.ecfr.gov/current/title-14/chapter-I/subchapter-F/part-91/subpart-C/section-91.227), [FAA AC 20-165B context](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC%2020-165A.pdf) |
| Typical airliner climb 1,500-3,000 ft/min, descent 1,500-2,500 ft/min; emergency descents reported above 8,000 ft/min; UK guidance for normal operations: not above 8,000 ft/min. Weak sources (articles, forum, guidance summary); no manufacturer figure found. Limit used: 12,000 ft/min (61 m/s). | [FlyAway Simulation](https://flyawaysimulation.com/ask/answers/airliner-climb-descent-vertical-speed/), [SKYbrary vertical speed](https://www.skybrary.aero/index.php/Basic_Controller_Techniques:_Vertical_Speed), [Wikipedia rate of climb](https://en.wikipedia.org/wiki/Rate_of_climb) |
| Great-circle distance (haversine) and destination point from start, bearing and distance on a spherical Earth (R = 6,371 km); used for planted offsets. | [Movable Type: lat/long formulae](https://www.movable-type.co.uk/scripts/latlong.html) |
| Barometric altitude coded in 25 ft (7.62 m) steps (Q-bit set, range -1,000 to 50,175 ft); 100 ft Gillham steps otherwise. | Secondary: [rs1090 decoder source](https://docs.rs/crate/rs1090/0.5.2/source/src/decode/bds/bds05.rs), which cites ICAO Annex 10 Vol IV and RTCA DO-260B; the standards themselves not read |
| Highest certified ceiling of production business jets: 51,000 ft (e.g. Gulfstream G650, Bombardier Global 7500). Limit used: 60,000 ft (18,288 m), a project margin. | [Aviation Week](https://aviationweek.com/business-aviation/are-0935-mmo-51000-ft-hard-limits), [Leeham News](https://leehamnews.com/2017/10/09/pontifications-view-51000-feet/); type certificate data sheets not read |
| ADS-B extended squitter (DF 17) type codes 5-8 are surface position messages, 9-18 airborne position with barometric altitude. | [Sun, The 1090 Megahertz Riddle (mode-s.org)](https://mode-s.org/decode/content/ads-b/1-basics.html) |
| Frederick Douglass Greater Rochester International (KROC) reference point about 43.1189 N, 77.6724 W, elevation about 559 ft. | [SkyVector](https://skyvector.com/airport/KROC), [AirNav](https://www.airnav.com/airport/KROC) |
| An American Airlines flight at about 840 mph (376 m/s), Feb 2024. | Not verified (headline only): [Dallas News](https://dallasnews.com/business/airlines/2024/02/20/american-airlines-flight-reaches-840-mph-and-possible-world-record) |
