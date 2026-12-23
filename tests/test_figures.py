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


def test_poster_figures_get_their_own_files(tmp_path, capsys):
    gyro_results(tmp_path)
    assert main(["--poster", "--results", str(tmp_path), "--out", str(tmp_path / "fig")]) == 0
    assert (tmp_path / "fig" / "gyro" / "gyro_scale_poster.pdf").exists()
    assert not (tmp_path / "fig" / "gyro" / "gyro_scale.pdf").exists()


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
