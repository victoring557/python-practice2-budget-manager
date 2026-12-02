import pandas as pd
import pytest

from budget_manager import cli

from conftest import DATA


def test_export_and_read_back(tmp_path):
    out_dir = tmp_path / "reports"
    code = cli.main(["export", str(DATA / "sample_valid.csv"), "--out-dir", str(out_dir)])
    assert code == 0

    monthly = pd.read_csv(out_dir / "monthly_summary.csv")
    assert list(monthly.columns) == ["currency", "month", "income", "expenses", "balance"]
    assert len(monthly) == 5
    sept = monthly[(monthly["currency"] == "EUR") & (monthly["month"] == "2026-09")].iloc[0]
    assert sept["income"] == 2150.00
    assert sept["expenses"] == 959.60
    assert sept["balance"] == 1190.40

    # keep_default_na=False because pandas would read the text N/A as a missing value
    ranking = pd.read_csv(out_dir / "category_ranking.csv", keep_default_na=False)
    assert list(ranking.columns) == [
        "currency", "rank", "category", "total_expenses",
        "currency_total_expenses", "share_of_expenses_pct"]
    top = ranking.iloc[0]
    assert (top["currency"], top["category"], top["total_expenses"]) == ("EUR", "rent", 2250.00)
    assert float(top["share_of_expenses_pct"]) == 76.63
    # the GBP line has no expenses, so its share is the text N/A
    gbp = ranking[ranking["currency"] == "GBP"].iloc[0]
    assert gbp["share_of_expenses_pct"] == "N/A"


def test_export_does_not_change_input(tmp_path):
    source = tmp_path / "in.csv"
    source.write_bytes((DATA / "sample_valid.csv").read_bytes())
    before = source.read_bytes()
    cli.main(["export", str(source), "--out-dir", str(tmp_path / "reports")])
    assert source.read_bytes() == before


def test_export_refuses_to_overwrite_input(tmp_path, capsys):
    # the input file has the same name and folder as a report
    source = tmp_path / "monthly_summary.csv"
    source.write_bytes((DATA / "sample_valid.csv").read_bytes())
    before = source.read_bytes()
    code = cli.main(["export", str(source), "--out-dir", str(tmp_path)])
    assert code == 1
    assert "overwrite the input file" in capsys.readouterr().err
    assert source.read_bytes() == before


def test_analyse_invalid_file_reports_rows_and_still_runs(capsys):
    code = cli.main(["analyse", str(DATA / "sample_invalid.csv")])
    out = capsys.readouterr().out
    assert code == 0
    assert "Rows read: 18, valid: 3, invalid: 15" in out
    assert "row 4: duplicate id T003 (rows 4, 5)" in out
    assert "row 6: date '2026-02-30' is not a real calendar date" in out
    assert "row 11: amount '7.555' has more than 2 decimals" in out


def test_check_returns_1_when_rows_are_invalid(capsys):
    assert cli.main(["check", str(DATA / "sample_invalid.csv")]) == 1
    assert cli.main(["check", str(DATA / "sample_valid.csv")]) == 0


def test_missing_file_gives_clear_error(capsys):
    code = cli.main(["analyse", "does_not_exist.csv"])
    assert code == 1
    assert "File not found: does_not_exist.csv" in capsys.readouterr().err


def test_filter_command_output(capsys):
    code = cli.main(["filter", str(DATA / "sample_valid.csv"), "--month", "2026-10", "--category", "food"])
    out = capsys.readouterr().out
    assert code == 0
    assert "2 transaction(s):" in out
    assert "T012 2026-10-03" in out and "T015 2026-10-14" in out


def test_filter_needs_an_option(capsys):
    assert cli.main(["filter", str(DATA / "sample_valid.csv")]) == 2


def test_from_json_adapter_round_trip(tmp_path, capsys):
    target = tmp_path / "converted.csv"
    assert cli.main(["from-json", str(DATA / "practice1_transactions.json"), str(target)]) == 0
    converted = pd.read_csv(target, dtype=str)
    assert list(converted.columns) == ["id", "date", "kind", "category", "amount", "currency"]
    assert converted["amount"].tolist() == ["1850.00", "750.00", "18.50", "54.60"]
    # the converted file passes the validation
    assert cli.main(["check", str(target)]) == 0
    # a second run must not overwrite it
    assert cli.main(["from-json", str(DATA / "practice1_transactions.json"), str(target)]) == 1


def test_two_decimals_formatting(sample_valid, capsys):
    from budget_manager import analysis
    table = cli.two_decimals(analysis.category_ranking(sample_valid))
    assert table["share_of_expenses_pct"].tolist()[3] == "4.60"
    assert table["share_of_expenses_pct"].tolist()[7] == "N/A"
    assert table["share_of_expenses_pct"].tolist()[8] == "100.00"
