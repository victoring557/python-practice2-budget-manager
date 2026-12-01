import re

import pandas as pd

from budget_manager.models import CATEGORIES

NA = "N/A"


class FilterError(ValueError):
    pass


def percent_of(part, whole):
    # no division by zero: show N/A when there is nothing to divide by
    if whole == 0:
        return NA
    return round(part / whole * 100, 2)


def sum_by_kind(df, index):
    """Income and expense totals for each group in `index` (a list of column names)."""
    table = df.pivot_table(index=index, columns="kind", values="amount",
                           aggfunc="sum", fill_value=0.0)
    # a group may have only income or only expenses, so make sure both columns exist
    table = table.reindex(columns=["income", "expense"], fill_value=0.0)
    table = table.rename(columns={"expense": "expenses"})
    table.columns.name = None
    table["balance"] = table["income"] - table["expenses"]
    return table.round(2)


def overview(df):
    """One row per currency: how many transactions, income, expenses, balance."""
    columns = ["currency", "transactions", "income", "expenses", "balance"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    totals = sum_by_kind(df, ["currency"])
    totals["transactions"] = df.groupby("currency").size()
    return totals.reset_index()[columns]


def monthly_summary(df):
    """Income, expenses and balance for every currency and year-month."""
    columns = ["currency", "month", "income", "expenses", "balance"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    table = sum_by_kind(df, ["currency", "month"])
    return table.reset_index().sort_values(["currency", "month"])[columns].reset_index(drop=True)


def category_ranking(df):
    """Expenses per category, highest first, with the share of the currency's total expenses."""
    columns = ["currency", "rank", "category", "total_expenses",
               "currency_total_expenses", "share_of_expenses_pct"]
    if df.empty:
        return pd.DataFrame(columns=columns)

    expenses = df[df["kind"] == "expense"]
    per_category = expenses.groupby(["currency", "category"])["amount"].sum().reset_index()
    per_category = per_category.rename(columns={"amount": "total_expenses"})

    # a currency with no expenses still gets a line, so the N/A case is visible
    no_expenses = sorted(set(df["currency"]) - set(expenses["currency"]))
    empty_rows = pd.DataFrame({"currency": no_expenses,
                               "category": "(no expenses)",
                               "total_expenses": 0.0})
    if not empty_rows.empty:
        per_category = pd.concat([per_category, empty_rows], ignore_index=True)

    # denominator = all expenses in the same currency
    per_category["currency_total_expenses"] = (
        per_category.groupby("currency")["total_expenses"].transform("sum")
    )
    per_category["share_of_expenses_pct"] = [
        percent_of(part, whole)
        for part, whole in zip(per_category["total_expenses"],
                               per_category["currency_total_expenses"])
    ]

    per_category = per_category.sort_values(
        ["currency", "total_expenses", "category"], ascending=[True, False, True]
    )
    per_category["rank"] = per_category.groupby("currency").cumcount() + 1
    per_category["total_expenses"] = per_category["total_expenses"].round(2)
    per_category["currency_total_expenses"] = per_category["currency_total_expenses"].round(2)
    return per_category[columns].reset_index(drop=True)


def filter_transactions(df, month=None, category=None):
    """Keep rows of one year-month (YYYY-MM) and/or one category."""
    if month is not None:
        month_ok = re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month)
        if not month_ok:
            raise FilterError(f"Month must look like 2026-10 (YYYY-MM), got '{month}'.")
        df = df[df["month"] == month]
    if category is not None:
        if category not in CATEGORIES:
            raise FilterError(
                f"Unknown category '{category}'. Allowed: {', '.join(CATEGORIES)}."
            )
        df = df[df["category"] == category]
    return df.sort_values(["date", "id"]).reset_index(drop=True)
