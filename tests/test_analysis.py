import pytest

from budget_manager import analysis


def test_overview_normal_summary(small_valid):
    result = analysis.overview(small_valid).set_index("currency")
    # EUR: income 1000, expenses 200.50 + 99.50 + 300 = 600, balance 400
    assert result.loc["EUR", "transactions"] == 4
    assert result.loc["EUR", "income"] == 1000.00
    assert result.loc["EUR", "expenses"] == 600.00
    assert result.loc["EUR", "balance"] == 400.00
    # USD has one expense of 10 and must not be mixed into EUR
    assert result.loc["USD", "transactions"] == 1
    assert result.loc["USD", "income"] == 0.00
    assert result.loc["USD", "expenses"] == 10.00
    assert result.loc["USD", "balance"] == -10.00


def test_sample_overview_keeps_currencies_apart(sample_valid):
    result = analysis.overview(sample_valid).set_index("currency")
    assert list(result.index) == ["EUR", "GBP", "USD"]
    assert result.loc["EUR", "income"] == 5850.00
    assert result.loc["EUR", "expenses"] == 2936.30
    assert result.loc["EUR", "balance"] == 2913.70
    assert result.loc["USD", "balance"] == 188.00
    assert result.loc["GBP", "expenses"] == 0.00


def test_month_boundary_goes_to_the_right_month(small_valid):
    # 30 Sept and 1 Oct are one day apart but must be in different months
    result = analysis.monthly_summary(small_valid)
    eur = result[result["currency"] == "EUR"].set_index("month")
    assert list(eur.index) == ["2026-09", "2026-10"]
    assert eur.loc["2026-09", "income"] == 1000.00
    assert eur.loc["2026-09", "expenses"] == 200.50
    assert eur.loc["2026-09", "balance"] == 799.50
    assert eur.loc["2026-10", "income"] == 0.00
    assert eur.loc["2026-10", "expenses"] == 399.50
    assert eur.loc["2026-10", "balance"] == -399.50


def test_sample_monthly_summary(sample_valid):
    result = analysis.monthly_summary(sample_valid)
    eur = result[result["currency"] == "EUR"].set_index("month")
    assert list(eur.index) == ["2026-09", "2026-10", "2026-11"]
    assert eur["income"].tolist() == [2150.00, 1850.00, 1850.00]
    assert eur["expenses"].tolist() == [959.60, 1029.25, 947.45]
    assert eur["balance"].tolist() == [1190.40, 820.75, 902.55]


def test_category_ranking_and_percentages(sample_valid):
    result = analysis.category_ranking(sample_valid)
    eur = result[result["currency"] == "EUR"]
    assert eur["category"].tolist() == [
        "rent", "food", "transport", "utilities", "education", "entertainment", "health"]
    assert eur["total_expenses"].tolist() == [2250.00, 181.00, 163.80, 135.00, 120.00, 51.50, 35.00]
    # denominator is the EUR total expenses, 2936.30
    assert (eur["currency_total_expenses"] == 2936.30).all()
    assert eur["share_of_expenses_pct"].tolist() == [76.63, 6.16, 5.58, 4.60, 4.09, 1.75, 1.19]
    # USD only has food, so it is 100% of the USD expenses
    usd = result[result["currency"] == "USD"]
    assert usd["share_of_expenses_pct"].tolist() == [100.0]


def test_zero_expenses_gives_na_not_error(sample_valid):
    # in the sample the GBP currency only has income
    result = analysis.category_ranking(sample_valid)
    gbp = result[result["currency"] == "GBP"]
    assert len(gbp) == 1
    assert gbp.iloc[0]["total_expenses"] == 0.0
    assert gbp.iloc[0]["share_of_expenses_pct"] == "N/A"


def test_percent_of_zero_denominator():
    assert analysis.percent_of(0, 0) == "N/A"
    assert analysis.percent_of(25, 200) == 12.5


def test_filter_month_and_category(sample_valid):
    result = analysis.filter_transactions(sample_valid, month="2026-10", category="food")
    assert result["id"].tolist() == ["T012", "T015"]
    assert result["amount"].tolist() == [42.15, 12.00]
    assert result["currency"].tolist() == ["EUR", "USD"]


def test_filter_only_month(sample_valid):
    result = analysis.filter_transactions(sample_valid, month="2026-11")
    assert result["id"].tolist() == ["T019", "T020", "T021", "T022", "T023", "T024", "T025"]


def test_filter_only_category(sample_valid):
    result = analysis.filter_transactions(sample_valid, category="salary")
    assert result["id"].tolist() == ["T001", "T010", "T019"]


def test_filter_without_matches_is_empty(sample_valid):
    assert analysis.filter_transactions(sample_valid, month="2027-01").empty


@pytest.mark.parametrize("month", ["2026-13", "2026-1", "10-2026", "october"])
def test_filter_rejects_bad_month(sample_valid, month):
    with pytest.raises(analysis.FilterError, match="YYYY-MM"):
        analysis.filter_transactions(sample_valid, month=month)


def test_filter_rejects_unknown_category(sample_valid):
    with pytest.raises(analysis.FilterError, match="Unknown category 'groceries'"):
        analysis.filter_transactions(sample_valid, category="groceries")
