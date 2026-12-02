import pytest

from budget_manager.loader import DataError, load_file, read_transactions
from budget_manager.models import FIELDS

from conftest import DATA


def test_invalid_rows():
    valid, invalid, total = load_file(DATA / "sample_invalid.csv")
    assert total == 18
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


def test_amount_boundaries(write_csv):
    path = write_csv([
        "T001,2026-01-01,expense,food,0.01,EUR",
        "T002,2026-01-01,expense,food,0.00,EUR",
        "T003,2026-01-01,expense,food,1.005,EUR",
        "T004,2026-01-01,expense,food,1e3,EUR",
        "T005,2026-01-01,expense,food,12,EUR",
    ])
    valid, invalid, total = load_file(path)
    assert valid["id"].tolist() == ["T001", "T005"]
    assert invalid["id"].tolist() == ["T002", "T003", "T004"]


def test_file_not_changed(write_csv):
    path = write_csv([
        "T001,2026-01-01,expense,food,5.00,EUR",
        "T001,2026-01-02,expense,food,6.00,EUR",
    ])
    before = path.read_bytes()
    load_file(path)
    assert path.read_bytes() == before


def test_missing_file(tmp_path):
    with pytest.raises(DataError, match="File not found"):
        read_transactions(tmp_path / "nothing.csv")


def test_empty_file(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    with pytest.raises(DataError, match="is empty"):
        read_transactions(empty)

    header_only = tmp_path / "header.csv"
    header_only.write_text(",".join(FIELDS) + "\n")
    with pytest.raises(DataError, match="no transactions"):
        read_transactions(header_only)


def test_missing_columns(tmp_path):
    path = tmp_path / "cols.csv"
    path.write_text("id,date,kind,amount\nT001,2026-01-01,income,5\n")
    with pytest.raises(DataError, match="missing column.*: category, currency"):
        read_transactions(path)
