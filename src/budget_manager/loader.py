from pathlib import Path

import pandas as pd

from budget_manager.models import CATEGORIES, FIELDS, KINDS


class DataError(Exception):
    """Problem with the file itself (missing, empty, wrong columns...)."""


def read_transactions(path):
    """Read the CSV as plain text. Nothing is converted or fixed here."""
    path = Path(path)
    if not path.exists():
        raise DataError(f"File not found: {path}. Check the path and try again.")
    if not path.is_file():
        raise DataError(f"{path} is not a file.")

    try:
        # everything is read as text so '007' or '1e3' are not changed by pandas
        df = pd.read_csv(path, dtype=str, keep_default_na=False,
                         skip_blank_lines=False, encoding="utf-8")
    except pd.errors.EmptyDataError:
        raise DataError(f"{path} is empty (it has no header row).") from None
    except UnicodeDecodeError:
        raise DataError(f"{path} is not UTF-8 text.") from None
    except pd.errors.ParserError as err:
        raise DataError(f"{path} could not be parsed as CSV: {str(err).strip()}") from None

    missing = [name for name in FIELDS if name not in df.columns]
    if missing:
        raise DataError(
            f"{path} is missing column(s): {', '.join(missing)}. "
            f"Expected columns: {', '.join(FIELDS)}."
        )
    if df.empty:
        raise DataError(f"{path} has a header but no transactions.")

    df = df[list(FIELDS)].fillna("")
    # row number as in a spreadsheet: row 1 is the header
    df.insert(0, "row", range(2, len(df) + 2))
    return df


def first_problem(bad_checks, index):
    """For each row keep the text of the first check that failed ('' if none)."""
    result = pd.Series("", index=index)
    for bad, text in bad_checks:
        result = result.mask((result == "") & bad, text)
    return result


def check_id(col):
    return first_problem([
        (col == "", "is empty"),
        (~col.str.fullmatch(r"T\d{3,}"), "must look like T001"),
    ], col.index)


def check_date(col):
    real_dates = pd.to_datetime(col, format="%Y-%m-%d", errors="coerce")
    return first_problem([
        (col == "", "is empty"),
        (~col.str.fullmatch(r"\d{4}-\d{2}-\d{2}"), "must be written YYYY-MM-DD"),
        (real_dates.isna(), "is not a real calendar date"),
    ], col.index)


def check_kind(col):
    return first_problem([
        (col == "", "is empty"),
        (~col.isin(KINDS), "must be 'expense' or 'income' (lowercase)"),
    ], col.index)


def check_category(col):
    return first_problem([
        (col == "", "is empty"),
        (~col.isin(CATEGORIES), "is not an allowed category"),
    ], col.index)


def check_amount(col):
    # only plain numbers like 12 or 12.50 are accepted, so 'nan', 'inf'
    # and '1e3' are rejected by the first pattern check
    number = pd.to_numeric(col.where(col.str.fullmatch(r"-?\d+(\.\d+)?")), errors="coerce")
    return first_problem([
        (col == "", "is empty"),
        (number.isna(), "is not a plain finite number"),
        (number <= 0, "must be greater than 0"),
        (col.str.fullmatch(r"\d+\.\d{3,}"), "has more than 2 decimals"),
    ], col.index)


def check_currency(col):
    return first_problem([
        (col == "", "is empty"),
        (~col.str.fullmatch(r"[A-Z]{3}"), "must be 3 capital letters like EUR"),
    ], col.index)


CHECKS = {
    "id": check_id,
    "date": check_date,
    "kind": check_kind,
    "category": check_category,
    "amount": check_amount,
    "currency": check_currency,
}


def validate_transactions(df):
    """Split the raw table into valid rows (typed) and invalid rows (with reasons)."""
    problems = pd.DataFrame(index=df.index)
    for name, check in CHECKS.items():
        text = check(df[name])
        problems[name] = (name + " '" + df[name] + "' " + text).where(text != "", "")

    # duplicate ids: every row that shares an id is rejected, because we can't
    # tell which one is the right one
    has_id = df["id"] != ""
    is_dup = df["id"].duplicated(keep=False) & has_id
    rows_per_id = df[is_dup].groupby("id")["row"].apply(lambda r: ", ".join(map(str, r)))
    rows_text = df["id"].map(lambda one_id: rows_per_id.get(one_id, ""))
    dup_text = "duplicate id " + df["id"] + " (rows " + rows_text + ")"
    problems["duplicate"] = dup_text.where(is_dup, "")

    # join the messages of each row into one string
    reasons = problems.apply(lambda row: "; ".join(m for m in row if m), axis=1)
    bad_rows = reasons != ""

    invalid = df[bad_rows].copy()
    invalid["problems"] = reasons[bad_rows]

    valid = df[~bad_rows].copy()
    valid["date"] = pd.to_datetime(valid["date"], format="%Y-%m-%d")
    valid["amount"] = valid["amount"].astype(float)
    valid["month"] = valid["date"].dt.strftime("%Y-%m")
    valid = valid.reset_index(drop=True)
    return valid, invalid


def load_file(path):
    """Read + validate. Returns (valid, invalid, total_rows). The file is never written."""
    raw = read_transactions(path)
    valid, invalid = validate_transactions(raw)
    return valid, invalid, len(raw)
