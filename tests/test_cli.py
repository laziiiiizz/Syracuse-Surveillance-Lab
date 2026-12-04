import pytest

from surveillance_lab.cli import COMMANDS, main, run_script


def run(argv):
    calls = []
    code = main(argv, runner=lambda script, args: calls.append((script.name, args)) or 0)
    return code, calls


def test_hour_runs_the_verdict_script_for_each_hour_given():
    code, calls = run(["hour", "2026-11-14T15", "2026-11-22T16"])
    assert code == 0
    assert calls == [("analyze_hour.py", ["2026-11-14T15", "2026-11-22T16"])]


def test_each_command_points_at_a_script_that_exists():
    for name, (script, _) in COMMANDS.items():
        assert script.exists(), f"{name}: {script} is missing"


def test_commands_without_arguments_pass_none_on():
    for name in ("health", "tickets", "reproduce", "austin"):
        code, calls = run([name])
        assert code == 0
        assert calls[0][1] == []


def test_unknown_command_is_refused_with_a_usage_error():
    with pytest.raises(SystemExit) as stop:
        main(["fly"], runner=lambda script, args: 0)
    assert stop.value.code == 2


def test_hour_needs_at_least_one_hour():
    with pytest.raises(SystemExit) as stop:
        main(["hour"], runner=lambda script, args: 0)
    assert stop.value.code == 2


def test_script_failure_is_passed_back_as_the_exit_code():
    assert main(["health"], runner=lambda script, args: 3) == 3


def test_help_lists_every_command_with_its_text(capsys):
    with pytest.raises(SystemExit):
        main(["--help"], runner=lambda script, args: 0)
    shown = capsys.readouterr().out
    words = " ".join(shown.split())
    for name, (_, text) in COMMANDS.items():
        assert f"{name} {text}" in words
    assert "option_strings" not in shown


def test_script_sees_its_own_arguments_and_its_exit_code_comes_back(tmp_path):
    script = tmp_path / "echo_args.py"
    script.write_text("import sys\nprint(' '.join(sys.argv[1:]))\nsys.exit(int(sys.argv[1]))\n", encoding="utf-8")
    assert run_script(script, ["0", "a"]) == 0
    assert run_script(script, ["4", "b"]) == 4


def test_script_that_ends_normally_returns_zero_and_restores_argv(tmp_path):
    import sys

    script = tmp_path / "quiet.py"
    script.write_text("x = 1\n", encoding="utf-8")
    before = list(sys.argv)
    assert run_script(script, ["z"]) == 0
    assert sys.argv == before


def test_dashboard_takes_exactly_one_hour():
    code, calls = run(["dashboard", "2026-11-22T16"])
    assert code == 0
    assert calls == [("dashboard.py", ["2026-11-22T16"])]
    with pytest.raises(SystemExit):
        main(["dashboard", "2026-11-22T16", "2026-11-22T17"], runner=lambda script, args: 0)


def synthetic_hour(folder, hour="20990101T00"):
    """A planted hour: three aircraft heard by 3 receivers each second; c3 jumps 5 km at 30 s."""
    from surveillance_lab.integrity.kinematics import moved

    start = 4_070_908_800.0  # 2099-01-01 00:00 UTC
    coverage = ["time,icao24,lat,lon,baroaltitude,onground,lastcontact,lastposupdate,serials"]
    altitude = ["time,icao24,callsign,baroaltitude,geoaltitude,onground,lastcontact,lastposupdate"]
    for n, icao in enumerate(("c1", "c2", "c3")):
        for s in range(60):
            t = start + s
            lat, lon = moved(43.0 + 0.1 * n, -76.2, 200.0 * s, 90)
            if icao == "c3" and s == 30:
                lat, lon = moved(lat, lon, 5_000, 0)
            # The receiver list holds commas, so it is quoted, as pandas writes it in the real caches.
            coverage.append(f'{t:.0f},{icao},{lat},{lon},5000.0,False,{t},{t},"[1, 2, 3]"')
            altitude.append(f"{t:.0f},{icao},TEST{n} ,5000.0,5100.0,False,{t},{t}")
    (folder / f"coverage_ksyr_{hour}.csv").write_text("\n".join(coverage) + "\n", encoding="utf-8")
    (folder / f"altitude2_ksyr_{hour}.csv").write_text("\n".join(altitude) + "\n", encoding="utf-8")


def test_hour_runs_end_to_end_on_a_planted_hour(tmp_path, monkeypatch, capsys):
    synthetic_hour(tmp_path)
    monkeypatch.setenv("SURVEILLANCE_LAB_DATA", str(tmp_path))
    assert main(["hour", "2099-01-01T00"]) == 0
    shown = capsys.readouterr().out
    assert "180 position reports from 3 aircraft" in shown
    assert "Invalid: c3 at 4070908830.0 failed jump (3 receivers)" in shown
    assert (tmp_path / "verdicts_ksyr_20990101T00.csv").exists()


def test_script_that_calls_a_bare_exit_reports_success(tmp_path):
    # sys.exit() with no argument means success, as Python itself treats it; a message means failure.
    quiet = tmp_path / "quiet.py"
    quiet.write_text("import sys\nsys.exit()\n", encoding="utf-8")
    loud = tmp_path / "loud.py"
    loud.write_text("import sys\nsys.exit('no cached hour')\n", encoding="utf-8")
    assert run_script(quiet, []) == 0
    assert run_script(loud, []) == 1
