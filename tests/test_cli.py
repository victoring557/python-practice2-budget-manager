import pandas as pd

from budget_manager import cli

from conftest import DATA


def test_export_read_back(tmp_path):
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
    gbp = ranking[ranking["currency"] == "GBP"].iloc[0]
    assert gbp["share_of_expenses_pct"] == "N/A"


def test_export_leaves_input(tmp_path):
    source = tmp_path / "in.csv"
    source.write_bytes((DATA / "sample_valid.csv").read_bytes())
    before = source.read_bytes()
    cli.main(["export", str(source), "--out-dir", str(tmp_path / "reports")])
    assert source.read_bytes() == before


def test_export_no_overwrite(tmp_path, capsys):
    source = tmp_path / "monthly_summary.csv"
    source.write_bytes((DATA / "sample_valid.csv").read_bytes())
    before = source.read_bytes()
    code = cli.main(["export", str(source), "--out-dir", str(tmp_path)])
    assert code == 1
    assert "overwrite the input file" in capsys.readouterr().err
    assert source.read_bytes() == before


def test_from_json(tmp_path):
    target = tmp_path / "converted.csv"
    assert cli.main(["from-json", str(DATA / "practice1_transactions.json"), str(target)]) == 0
    converted = pd.read_csv(target, dtype=str)
    assert list(converted.columns) == ["id", "date", "kind", "category", "amount", "currency"]
    assert converted["amount"].tolist() == ["1850.00", "750.00", "18.50", "54.60"]
    assert cli.main(["check", str(target)]) == 0
    # don't overwrite a file that already exists
    assert cli.main(["from-json", str(DATA / "practice1_transactions.json"), str(target)]) == 1
