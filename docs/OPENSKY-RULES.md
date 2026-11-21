# OpenSky data rules for this project

| Rule | How this project follows it | Source |
|---|---|---|
| Every query on a partitioned table filters on the `hour` column; large jobs are split into small chunks. Repeated violations lead to account suspension. | `surveillance_lab.opensky.build_query` refuses a query without an hour range, and a range longer than `MAX_HOURS`. | [OpenSky Trino guide](https://openskynetwork.github.io/opensky-api/trino.html) |
| `flights_data4` is partitioned by `day`, the other tables by `hour`. | Only hour-partitioned tables are allowed by `build_query`. | [OpenSky Trino guide](https://openskynetwork.github.io/opensky-api/trino.html) |
| Access is for non-profit research and education; for-profit use needs written permission. | Portfolio and research use only. Data is not shared with any company. | [License copy](https://zenodo.org/records/6325961/files/LICENSE.txt?download=1) |
| Publications cite the OpenSky Network. | Every report has the citation below. | [OpenSky API docs](https://openskynetwork.github.io/opensky-api) |
| Redistribution of raw data: not confirmed either way. | Raw data never leaves this machine: `data/` and data file types are in `.gitignore`. Only code, figures and summary numbers are published. | Official terms not read yet: https://opensky-network.org/about/terms-of-use |
| Continued Trino access requires feeding data to OpenSky. | Open item: set up a receiver later. | Access-grant email, 2026-11 |

Units in the database: distances and altitudes in metres, times in Unix seconds ([OpenSky Trino guide](https://openskynetwork.github.io/opensky-api/trino.html)).

## Citation

Matthias Schäfer, Martin Strohmeier, Vincent Lenders, Ivan Martinovic and Matthias Wilhelm.
"Bringing Up OpenSky: A Large-scale ADS-B Sensor Network for Research".
In Proceedings of the 13th IEEE/ACM International Symposium on Information Processing in Sensor
Networks (IPSN), pages 83-94, April 2014. ([paper](https://www.cs.ox.ac.uk/files/7238/ipsn2014.pdf))
