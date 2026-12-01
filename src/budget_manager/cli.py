import argparse
import sys
from pathlib import Path

import pandas as pd

from budget_manager import adapter, analysis
from budget_manager.loader import DataError, load_file
from budget_manager.models import CATEGORIES

MONTHLY_FILE = "monthly_summary.csv"
RANKING_FILE = "category_ranking.csv"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="budget_manager",
        description="Analyse a transactions CSV file with pandas.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="only validate the file and list invalid rows")
    check.add_argument("csv_path")

    analyse = commands.add_parser("analyse", help="overview, monthly summary and category ranking")
    analyse.add_argument("csv_path")

    filt = commands.add_parser("filter", help="show transactions of a month and/or category")
    filt.add_argument("csv_path")
    filt.add_argument("--month", help="year-month, e.g. 2026-10")
    filt.add_argument("--category", help="one of: " + ", ".join(CATEGORIES))

    export = commands.add_parser("export", help="write the monthly summary and category ranking as CSV")
    export.add_argument("csv_path")
    export.add_argument("--out-dir", default="reports", help="folder for the reports (default: reports)")

    convert = commands.add_parser("from-json", help="convert the Practice 1 JSON file to CSV")
    convert.add_argument("json_path")
    convert.add_argument("csv_path", help="new CSV file (must not exist yet)")
    return parser


def two_decimals(df):
    """Copy of the table where every number has 2 decimals (N/A stays as text)."""
    text = df.copy()
    for col in text.columns:
        if text[col].dtype == object or pd.api.types.is_float_dtype(text[col]):
            text[col] = text[col].map(lambda x: f"{x:.2f}" if isinstance(x, float) else x)
    return text


def show_table(df):
    if df.empty:
        print("  (nothing to show)")
        return
    print(two_decimals(df).to_string(index=False))


def show_invalid(invalid, total):
    print(f"Invalid rows: {len(invalid)} of {total} (they are left out of the analysis)")
    for _, row in invalid.iterrows():
        print(f"  row {row['row']}: {row['problems']}")


def load_and_report(path):
    """Load the file and print a short data quality summary. Returns the valid rows."""
    valid, invalid, total = load_file(path)
    print(f"File: {path}")
    print(f"Rows read: {total}, valid: {len(valid)}, invalid: {len(invalid)}")
    if len(invalid) > 0:
        show_invalid(invalid, total)
    return valid, invalid, total


def run_check(args):
    valid, invalid, total = load_and_report(args.csv_path)
    if invalid.empty:
        print("All rows are valid.")
        return 0
    return 1


def print_reports(valid):
    print("\nOverview (one line per currency, currencies are never added together)")
    show_table(analysis.overview(valid))
    print("\nMonthly summary")
    show_table(analysis.monthly_summary(valid))
    print("\nExpenses by category (share = category total / total expenses of the same currency)")
    show_table(analysis.category_ranking(valid))


def run_analyse(args):
    valid, invalid, total = load_and_report(args.csv_path)
    if valid.empty:
        print("\nNo valid transactions, so there is nothing to analyse.")
        return 1
    print_reports(valid)
    return 0


def run_filter(args):
    if args.month is None and args.category is None:
        print("error: give --month and/or --category", file=sys.stderr)
        return 2
    valid, invalid, total = load_and_report(args.csv_path)
    chosen = analysis.filter_transactions(valid, args.month, args.category)
    label = ", ".join(x for x in (
        f"month {args.month}" if args.month else "",
        f"category {args.category}" if args.category else "") if x)
    print(f"\nFilter: {label}")
    if chosen.empty:
        print("No transactions match this filter.")
        return 0
    print(f"{len(chosen)} transaction(s):")
    show_table(chosen[["id", "date", "kind", "category", "amount", "currency"]]
               .assign(date=chosen["date"].dt.strftime("%Y-%m-%d")))
    print_reports(chosen)
    return 0


def run_export(args):
    input_path = Path(args.csv_path).resolve()
    out_dir = Path(args.out_dir)
    targets = [out_dir / MONTHLY_FILE, out_dir / RANKING_FILE]
    # never write over the transaction file
    if any(t.resolve() == input_path for t in targets):
        print("error: the report would overwrite the input file, choose another --out-dir",
              file=sys.stderr)
        return 1

    valid, invalid, total = load_and_report(args.csv_path)
    if valid.empty:
        print("No valid transactions, so no reports were written.")
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    two_decimals(analysis.monthly_summary(valid)).to_csv(targets[0], index=False)
    two_decimals(analysis.category_ranking(valid)).to_csv(targets[1], index=False)
    for t in targets:
        print(f"Wrote {t}")
    return 0


def run_from_json(args):
    count = adapter.json_to_csv(args.json_path, args.csv_path)
    print(f"Converted {count} transaction(s) from {args.json_path} to {args.csv_path}")
    print("Run 'check' on the new file to validate it.")
    return 0


COMMANDS = {
    "check": run_check,
    "analyse": run_analyse,
    "filter": run_filter,
    "export": run_export,
    "from-json": run_from_json,
}


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except (DataError, analysis.FilterError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
