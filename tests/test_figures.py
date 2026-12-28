import pytest

from analysis import results
from analysis import tables
from analysis.figures import main
from analysis.plotting import axis_label
from analysis.uncertainty import Component, combine


def test_axis_label_follows_iso_80000():
    assert axis_label("speed", "m/s") == "speed / m/s"
    assert axis_label("run") == "run"


def test_results_round_trip_keeps_infinite_degrees_of_freedom(tmp_path):
    budget = combine([Component("tape", 0.1)])
    results.write("demo", {"budget": results.budget_dict(budget)}, tmp_path)
    saved = results.read("demo", tmp_path)
    assert saved["budget"]["dof_eff"] == "inf"
    assert saved["budget"]["U"] == pytest.approx(budget.U)


def encoder_results(tmp_path):
    runs = [{"log": f"log_000{i}.csv", "pulses": n, "moving_s": 30.0, "pauses_s": [16.4] if i == 3 else [],
             "metres_per_pulse": 10.1 / n} for i, n in enumerate([192, 195, 198, 195], start=1)]
    budget = combine([Component("count", 0.006, 3, "A")])
    results.write("encoder", {"distance_m": 10.1, "runs": runs, "metres_per_pulse": 0.0519, "U": 0.001,
                              "path_correction": 0.0019, "relative_budget": results.budget_dict(budget)}, tmp_path)


def gyro_results(tmp_path):
    budget = combine([Component("turns", 0.0012, 10, "A")])
    turns = [{"nominal_deg": n, "measured_deg": n * 1.001} for n in (-1080, 900, 180, -90, 90, -180)]
    results.write("gyro", {"turns": turns, "scale_error": -0.0001, "sigma_deg": 1.8,
                           "budget": results.budget_dict(budget), "datasheet_tolerance": 0.03}, tmp_path)


def test_figures_are_saved_as_pdf_and_png(tmp_path, capsys):
    gyro_results(tmp_path)
    assert main(["--results", str(tmp_path), "--out", str(tmp_path / "fig")]) == 0
    for suffix in (".pdf", ".png"):
        assert (tmp_path / "fig" / "gyro" / f"gyro_scale{suffix}").exists()


def test_topics_without_a_poster_version_are_not_drawn_for_the_poster(tmp_path, capsys):
    gyro_results(tmp_path)
    assert main(["--poster", "--results", str(tmp_path), "--out", str(tmp_path / "fig")]) == 1
    assert not (tmp_path / "fig" / "gyro").exists()


def test_tables_are_written_for_the_results_that_exist(tmp_path, capsys):
    encoder_results(tmp_path)
    assert tables.main(["--results", str(tmp_path), "--out", str(tmp_path / "tab")]) == 0
    runs = (tmp_path / "tab" / "encoder_runs.tex").read_text()
    assert "Do not edit by hand" in runs and r"3\textsuperscript{a} & 198" in runs
    budget = (tmp_path / "tab" / "encoder_budget.tex").read_text()
    assert "Count & A" in budget and r"k = " in budget
    assert not (tmp_path / "tab" / "gyro_budget.tex").exists()


def test_infinite_degrees_of_freedom_print_as_infinity():
    budget = results.budget_dict(combine([Component("tape", 0.001)]))
    assert r"$\infty$" in tables.budget_table(budget, "c", "l")


def test_no_results_is_an_error(tmp_path):
    assert main(["--results", str(tmp_path)]) == 1


def test_unknown_topic_is_rejected(tmp_path):
    with pytest.raises(SystemExit):
        main(["speed", "--results", str(tmp_path)])


def speed_results(tmp_path):
    runs = [{"pulse_us": p, "order": o, "speed_mps": 0.042 * (p - 1549), "accelerating": p == 1610,
             "trace_s": [0.0, 1.0, 2.0], "trace_mps": [0.0, 0.5, 0.042 * (p - 1549)]}
            for p in (1565, 1580, 1590, 1600, 1610) for o in (1, 2, 3)]
    pulses = [{"pulse_us": p, "zone": "linear" if 1580 <= p <= 1600 else "transition", "n": 3,
               "mean_mps": 0.042 * (p - 1549), "U_mps": 0.05, "k": 2.0, "lower_bound": p == 1610, "excluded": 0}
              for p in (1565, 1580, 1590, 1600, 1610)]
    results.write("speed_curve", {"zones_us": {"transition": [1565, 1575], "linear": [1580, 1600]},
                                  "runs": runs, "pulses": pulses,
                                  "fit": {"slope": 0.042, "slope_U": 0.003, "p0_us": 1549.0, "p0_U": 3.0,
                                          "dof": 7, "k": 2.4}}, tmp_path)


def test_speed_curve_is_drawn_for_the_thesis_and_the_poster(tmp_path, capsys):
    speed_results(tmp_path)
    for extra in ([], ["--poster"]):
        assert main(["speed_curve", "--results", str(tmp_path), "--out", str(tmp_path / "fig")] + extra) == 0
    assert (tmp_path / "fig" / "speed_curve" / "speed_curve.pdf").exists()
    assert (tmp_path / "fig" / "speed_curve" / "speed_traces.pdf").exists()
    assert (tmp_path / "fig" / "speed_curve" / "speed_traces_poster.pdf").exists()
    assert tables.main(["--results", str(tmp_path), "--out", str(tmp_path / "tab")]) == 0
    assert r"\geq" in (tmp_path / "tab" / "speed_curve.tex").read_text()


def test_vibration_figures_and_table(tmp_path, capsys):
    f = list(range(0, 51))
    stand = [{"pulse_us": p, "wheel_hz": 10.0, "shaft_hz": 30.0, "rest_dps": 0.04, "rest_U": 0.01, "on_dps": 0.5,
              "on_U": 0.03, "share_above_split_on": 0.8, "psd_rest": [f, [1e-4] * 51], "psd_on": [f, [1e-2] * 51]}
             for p in (1580, 1600)]
    room = [{"log": "x", "pulse_us": 1600, "dps": 3.0, "share_above_split": 0.1, "psd": [f, [1e-1] * 51]}]
    filters = [{"kind": k, "cutoff_hz": c, "delay_ms": 100 / c, "noise_dps": 0.1 + c / 50}
               for k in ("first order", "butterworth 2") for c in (5, 10, 20)]
    results.write("vibration", {"fs_hz": 100.0, "split_hz": 10.0, "delay_at_hz": 2.0, "stand": stand, "room": room,
                                "filters": filters}, tmp_path)
    assert main(["vibration", "--results", str(tmp_path), "--out", str(tmp_path / "fig")]) == 0
    assert (tmp_path / "fig" / "vibration" / "vibration_spectra.pdf").exists()
    assert (tmp_path / "fig" / "vibration" / "vibration_filter.pdf").exists()
    assert tables.main(["--results", str(tmp_path), "--out", str(tmp_path / "tab")]) == 0
    assert "1600 & 10.0" in (tmp_path / "tab" / "vibration.tex").read_text()


def test_steering_figures_and_tables(tmp_path, capsys):
    pulses = [999, 1100, 1509, 1800, 1950]
    wheel = {"pulses": pulses, "rising": [20, 17, 0, -15, -22], "falling": [18, 12, -8, -20, -22],
             "centre": [19, 14.5, -4, -17.5, -22], "hysteresis": [2, 5, 8, 5, 0], "gain_deg_per_us": -0.047,
             "zero_us": 1430.0, "centre_hysteresis_deg": 8.0, "max_hysteresis_deg": 8.0}
    results.write("steering", {"linear_us": [1100, 1800], "straight_ahead_us": 1436.0,
                               "driving_trim_us": {"median_us": 1441.0, "runs": 28},
                               "photo_repeatability_deg": 0.42, "photo_repeatability_dof": 8,
                               "wheels": {"right": wheel, "left": wheel}, "wheelbase_m": 0.3,
                               "locks": [{"side": "left", "pulse_us": 999, "delta_deg": 19.0, "radius_m": 0.87,
                                          "radius_U": 0.03, "k": 2.1}],
                               "history": [{"wheel": "right", "state": "new servo", "hysteresis_deg": 8.1,
                                            "photos": 4}]}, tmp_path)
    for extra in ([], ["--poster"]):
        assert main(["steering", "--results", str(tmp_path), "--out", str(tmp_path / "fig")] + extra) == 0
    for name in ("steering_map.pdf", "steering_hysteresis.pdf", "steering_map_poster.pdf"):
        assert (tmp_path / "fig" / "steering" / name).exists()
    assert tables.main(["--results", str(tmp_path), "--out", str(tmp_path / "tab")]) == 0
    assert "1441" in (tmp_path / "tab" / "steering_map.tex").read_text()


def test_turning_radius_figure_and_table(tmp_path, capsys):
    pred = {"delta_deg": 19.7, "rear_m": 0.838, "rear_U": 0.026, "front_m": 0.890, "front_U": 0.03}
    circles = [{"log": "a", "date": "2026-12-18", "side": "right", "pwm_bits": 14, "speed_mps": 0.58,
                "steady_s": 23.0, "radius_m": 0.861, "radius_U": 0.011, "weak": False, "prediction": pred,
                "l_ef_m": 0.308, "l_ef_U": 0.010, "path": {"x_m": [0.86, 0.0, -0.86, 0.0], "y_m": [0.0, 0.86, 0.0, -0.86]}},
               {"log": "b", "date": "2026-12-16", "side": "right", "pwm_bits": 10, "speed_mps": 0.52,
                "steady_s": 1.9, "radius_m": 0.909, "radius_U": None, "weak": True, "prediction": None,
                "l_ef_m": None, "l_ef_U": None}]
    results.write("turning_radius", {"wheelbase_m": 0.3, "min_steady_s": 3.0, "circles": circles}, tmp_path)
    for extra in ([], ["--poster"]):
        assert main(["turning_radius", "--results", str(tmp_path), "--out", str(tmp_path / "fig")] + extra) == 0
    assert (tmp_path / "fig" / "turning_radius" / "turning_radius.pdf").exists()
    assert (tmp_path / "fig" / "turning_radius" / "turning_radius_poster.pdf").exists()
    assert tables.main(["--results", str(tmp_path), "--out", str(tmp_path / "tab")]) == 0
    text = (tmp_path / "tab" / "turning_radius.tex").read_text()
    assert "0.838 to 0.890" in text and "textsuperscript{a}" in text
