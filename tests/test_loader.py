import pytest

from budget_manager.loader import DataError, load_file, read_transactions
from budget_manager.models import FIELDS

from conftest import DATA


def test_sample_valid_file_meets_the_brief():
    valid, invalid, total = load_file(DATA / "sample_valid.csv")
    assert total == 25
    assert len(valid) == 25 and invalid.empty
    assert valid["month"].nunique() >= 2
    assert set(valid["kind"]) == {"income", "expense"}
    assert valid["category"].nunique() > 1


def test_invalid_sample_rows_and_reasons():
    valid, invalid, total = load_file(DATA / "sample_invalid.csv")
    assert total == 18
    # rows 2, 3 and 19 are fine; the two T003 rows are rejected as duplicates
    assert valid["id"].tolist() == ["T001", "T002", "T017"]
    reasons = dict(zip(invalid["row"], invalid["problems"]))
    assert len(reasons) == 15
    assert "duplicate id T003 (rows 4, 5)" in reasons[4]
    assert "duplicate id T003 (rows 4, 5)" in reasons[5]
    assert "not a real calendar date" in reasons[6]     # 2026-02-30
    assert "YYYY-MM-DD" in reasons[7]                   # 04/10/2026
    assert "greater than 0" in reasons[8]               # -5.00
    assert "greater than 0" in reasons[9]               # 0
    assert "plain finite number" in reasons[10]         # abc
    assert "more than 2 decimals" in reasons[11]        # 7.555
    assert "plain finite number" in reasons[12]         # inf
    assert "plain finite number" in reasons[13]         # nan
    assert "is empty" in reasons[14]
    assert "kind 'refund'" in reasons[15]
    assert "category 'groceries'" in reasons[16]
    assert "currency 'EURO'" in reasons[17]
    assert "id 'X16'" in reasons[18]


def test_row_with_two_problems_lists_both(write_csv):
    path = write_csv(["T001,2026-13-01,expense,food,-3,EUR"])
    valid, invalid, total = load_file(path)
    assert valid.empty
    assert invalid.iloc[0]["problems"] == (
        "date '2026-13-01' is not a real calendar date; amount '-3' must be greater than 0")


def test_amount_boundaries(write_csv):
    path = write_csv([
        "T001,2026-01-01,expense,food,0.01,EUR",     # smallest allowed
        "T002,2026-01-01,expense,food,0.00,EUR",     # zero is not allowed
        "T003,2026-01-01,expense,food,1.005,EUR",    # 3 decimals
        "T004,2026-01-01,expense,food,1e3,EUR",      # scientific notation
        "T005,2026-01-01,expense,food,12,EUR",       # no decimals is fine
    ])
    valid, invalid, total = load_file(path)
    assert valid["id"].tolist() == ["T001", "T005"]
    assert invalid["id"].tolist() == ["T002", "T003", "T004"]


def test_leap_day_is_accepted_but_not_in_other_years(write_csv):
    path = write_csv([
        "T001,2028-02-29,expense,food,5.00,EUR",
        "T002,2026-02-29,expense,food,5.00,EUR",
    ])
    valid, invalid, total = load_file(path)
    assert valid["id"].tolist() == ["T001"]
    assert invalid["id"].tolist() == ["T002"]


def test_original_file_is_not_changed(write_csv):
    path = write_csv(["T001,2026-01-01,expense,food,5.00,EUR", "T001,2026-01-02,expense,food,6.00,EUR"])
    before = path.read_bytes()
    load_file(path)
    assert path.read_bytes() == before


def test_missing_file_message(tmp_path):
    with pytest.raises(DataError, match="File not found"):
        read_transactions(tmp_path / "nothing.csv")


def test_empty_file_message(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("")
    with pytest.raises(DataError, match="is empty"):
        read_transactions(path)


def test_header_only_file_message(tmp_path):
    path = tmp_path / "header.csv"
    path.write_text(",".join(FIELDS) + "\n")
    with pytest.raises(DataError, match="no transactions"):
        read_transactions(path)


def test_missing_columns_are_named(tmp_path):
    path = tmp_path / "cols.csv"
    path.write_text("id,date,kind,amount\nT001,2026-01-01,income,5\n")
    with pytest.raises(DataError, match="missing column.*: category, currency"):
        read_transactions(path)
