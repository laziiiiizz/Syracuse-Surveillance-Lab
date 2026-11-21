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
| Timing-based anomaly detection on OpenSky data found sensor and transponder faults. | [Baege et al., JOAS](https://journals.open.tudelft.nl/joas/article/download/7205/5910?inline=1) |
| Checked on this account 2026-11-21: `position_data4.sensors` = array(serial, mintime, maxtime); one hour over KSYR had 37 aircraft and 25+ receivers; no receiver-location table in `SHOW TABLES`. | `scripts/probe_schema.py`, `scripts/probe_coverage.py` |

## Physics limits

| Claim | Source |
|---|---|
| Fastest reported airliner ground speed about 825 mph (369 m/s), British Airways, Feb 2020, jet-stream tailwind. No official records exist for commercial ground speed. | [Flightradar24](https://www.flightradar24.com/blog/flight-tracking-news/special-event/british-airways-sets-new-transatlantic-speed-record/), [Popular Science](https://www.popsci.com/plane-air-ground-speed/) |
| ADS-B Out position accuracy must be better than 0.05 NM (92.6 m), 95% certainty (NACp 8), 14 CFR 91.227(c)(1)(i). A time-limited FAA exemption (No. 12555) existed from 2020; current status not verified. | [eCFR 91.227](https://www.ecfr.gov/current/title-14/chapter-I/subchapter-F/part-91/subpart-C/section-91.227), [FAA AC 20-165B context](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC%2020-165A.pdf) |
| An American Airlines flight at about 840 mph (376 m/s), Feb 2024. | Not verified (headline only): [Dallas News](https://dallasnews.com/business/airlines/2024/02/20/american-airlines-flight-reaches-840-mph-and-possible-world-record) |
