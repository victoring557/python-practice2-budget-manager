from pathlib import Path

import pytest

from budget_manager.loader import load_file

DATA = Path(__file__).resolve().parents[1] / "data"
HEADER = "id,date,kind,category,amount,currency\n"


@pytest.fixture
def write_csv(tmp_path):
    """Write rows (a list of text lines) to a temporary CSV and return its path."""
    def _write(lines, name="transactions.csv"):
        path = tmp_path / name
        path.write_text(HEADER + "\n".join(lines) + "\n", encoding="utf-8")
        return path
    return _write


@pytest.fixture
def small_valid(write_csv):
    """A tiny file where I can add everything up by hand."""
    path = write_csv([
        "T001,2026-09-30,income,salary,1000.00,EUR",
        "T002,2026-09-30,expense,food,200.50,EUR",
        "T003,2026-10-01,expense,food,99.50,EUR",
        "T004,2026-10-01,expense,rent,300.00,EUR",
        "T005,2026-10-02,expense,food,10.00,USD",
    ])
    valid, invalid, total = load_file(path)
    return valid


@pytest.fixture
def sample_valid():
    valid, invalid, total = load_file(DATA / "sample_valid.csv")
    return valid
