# Architecture

How data moves through the lab, from public sources to verdicts, reports and outputs. Boxes name the
module or script that does the step.

```mermaid
flowchart LR
    subgraph Sources["Public data (never committed)"]
        OS["OpenSky Trino<br/>state vectors, hour-filtered"]
        LR["LocaRDS (Zenodo)<br/>receive times per sensor"]
        DEM["USGS 3DEP<br/>terrain tiles"]
    end

    subgraph Integrity["ADS-B integrity guard (integrity/)"]
        K["kinematics.py<br/>jumps, sustained jumps, stale positions"]
        A["altitude.py<br/>climbs, sustained climbs, ceiling, neighbours"]
        LB["look_back.py<br/>shared walk: trusted report, look-back, 10 s window"]
        LB --> K
        LB --> A
        CM["common_mode.py + health.py<br/>data-path events, feed health"]
        V["verdict.py<br/>Valid / Invalid / Unknown, track grade"]
        T["tickets.py<br/>technician tickets"]
    end

    subgraph MLAT["MLAT designer (mlat/)"]
        S["solver.py<br/>TDOA fix on WGS-84"]
        VC["verification.py + persistence.py<br/>claim vs receive times, track alarm"]
        BR["bad_receiver.py + clock_health.py<br/>leave-one-out, clock faults"]
        G["geometry.py + resilience.py + sync.py,<br/>../terrain.py (package root)<br/>siting, line of sight, sensor loss, reference transmitters"]
    end

    subgraph Outputs["Outputs"]
        AST["asterix/cat020.py, cat021.py<br/>EUROCONTROL binary reports"]
        RW["surface/runway.py<br/>runway occupancy (Austin 2023 replay)"]
        R["reports AR-001..003, TP-001<br/>reproduce.py, check_refs.py"]
        D["dashboard.py, dashboard_austin.py<br/>local HTML pages"]
    end

    OS --> Integrity
    OS --> RW
    LR --> MLAT
    DEM --> G
    K & A --> V --> T
    CM --> T
    S --> AST
    Integrity --> R
    MLAT --> R
    Integrity --> D
    RW --> D
```

The `surveillance-lab` command runs the scripts behind these steps (`hour`, `health`, `tickets`,
`reproduce`, `austin`, `dashboard`).

Rules that hold across the whole flow:

- Every OpenSky query filters on the `hour` partition; raw data stays in `data/` (gitignored).
- Every published number comes from a script in `scripts/` and is re-checked by `scripts/reproduce.py`.
- Tests use planted or synthetic data only, so CI needs no data and no credentials.
