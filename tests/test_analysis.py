import pytest

from budget_manager import analysis


def test_overview(small_valid):
    result = analysis.overview(small_valid).set_index("currency")
    # EUR: income 1000, expenses 200.50 + 99.50 + 300 = 600, balance 400
    assert result.loc["EUR", "transactions"] == 4
    assert result.loc["EUR", "income"] == 1000.00
    assert result.loc["EUR", "expenses"] == 600.00
    assert result.loc["EUR", "balance"] == 400.00
    # USD must stay separate
    assert result.loc["USD", "transactions"] == 1
    assert result.loc["USD", "income"] == 0.00
    assert result.loc["USD", "expenses"] == 10.00
    assert result.loc["USD", "balance"] == -10.00


def test_monthly_summary(sample_valid):
    overview = analysis.overview(sample_valid).set_index("currency")
    assert list(overview.index) == ["EUR", "GBP", "USD"]
    assert overview.loc["EUR", "income"] == 5850.00
    assert overview.loc["EUR", "expenses"] == 2936.30
    assert overview.loc["EUR", "balance"] == 2913.70

    result = analysis.monthly_summary(sample_valid)
    eur = result[result["currency"] == "EUR"].set_index("month")
    assert list(eur.index) == ["2026-09", "2026-10", "2026-11"]
    assert eur["income"].tolist() == [2150.00, 1850.00, 1850.00]
    assert eur["expenses"].tolist() == [959.60, 1029.25, 947.45]
    assert eur["balance"].tolist() == [1190.40, 820.75, 902.55]


def test_month_boundary(small_valid):
    # 30 Sept and 1 Oct should land in different months
    result = analysis.monthly_summary(small_valid)
    eur = result[result["currency"] == "EUR"].set_index("month")
    assert list(eur.index) == ["2026-09", "2026-10"]
    assert eur.loc["2026-09", "income"] == 1000.00
    assert eur.loc["2026-09", "expenses"] == 200.50
    assert eur.loc["2026-09", "balance"] == 799.50
    assert eur.loc["2026-10", "income"] == 0.00
    assert eur.loc["2026-10", "expenses"] == 399.50
    assert eur.loc["2026-10", "balance"] == -399.50


def test_category_ranking(sample_valid):
    result = analysis.category_ranking(sample_valid)
    eur = result[result["currency"] == "EUR"]
    assert eur["category"].tolist() == [
        "rent", "food", "transport", "utilities", "education", "entertainment", "health"]
    assert eur["total_expenses"].tolist() == [2250.00, 181.00, 163.80, 135.00, 120.00, 51.50, 35.00]
    # denominator is total EUR expenses, 2936.30
    assert (eur["currency_total_expenses"] == 2936.30).all()
    assert eur["share_of_expenses_pct"].tolist() == [76.63, 6.16, 5.58, 4.60, 4.09, 1.75, 1.19]
    usd = result[result["currency"] == "USD"]
    assert usd["share_of_expenses_pct"].tolist() == [100.0]
    # GBP only has income, so the share is N/A
    gbp = result[result["currency"] == "GBP"]
    assert len(gbp) == 1
    assert gbp.iloc[0]["total_expenses"] == 0.0
    assert gbp.iloc[0]["share_of_expenses_pct"] == "N/A"


def test_filter(sample_valid):
    result = analysis.filter_transactions(sample_valid, month="2026-10", category="food")
    assert result["id"].tolist() == ["T012", "T015"]
    assert result["amount"].tolist() == [42.15, 12.00]
    assert result["currency"].tolist() == ["EUR", "USD"]


def test_bad_filter(sample_valid):
    with pytest.raises(analysis.FilterError, match="YYYY-MM"):
        analysis.filter_transactions(sample_valid, month="2026-13")
    with pytest.raises(analysis.FilterError, match="Unknown category 'groceries'"):
        analysis.filter_transactions(sample_valid, category="groceries")
