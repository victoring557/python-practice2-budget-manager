# Budget Manager with pandas (Practice 2)

This extends my Practice 1 Budget Manager. It reads a transactions CSV with pandas, checks the data, then prints and exports some summaries.

Practice 1 stored everything in JSON (`data/transactions.json`), so I added a `from-json` command that turns that file into a CSV. The columns are the same: `id, date, kind, category, amount, currency`. The sample data in this repo is made up.

## Setup

Python 3.9 or newer. From this folder:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export PYTHONPATH=src            # Windows PowerShell: $env:PYTHONPATH = "src"
```

## Commands

Analyse a file:

```bash
python -m budget_manager analyse data/sample_valid.csv
```

Filter by month and/or category (you need at least one of them):

```bash
python -m budget_manager filter data/sample_valid.csv --month 2026-10 --category food
python -m budget_manager filter data/sample_valid.csv --month 2026-11
python -m budget_manager filter data/sample_valid.csv --category salary
```

Export the monthly summary and the category ranking (default folder is `reports`):

```bash
python -m budget_manager export data/sample_valid.csv --out-dir example_reports
```

Only check the file and list invalid rows (exit code 1 if there are any):

```bash
python -m budget_manager check data/sample_invalid.csv
```

Convert a Practice 1 JSON file to CSV. It won't overwrite a file that already exists:

```bash
python -m budget_manager from-json data/practice1_transactions.json converted.csv
```

Exit codes: 0 is ok, 1 is a data or file problem, 2 is a bad command line.

## Validation rules

These are the same rules as Practice 1. Nothing is auto-corrected, so something like `Food` or `eur` is just invalid.

- `id`: `T` plus at least 3 digits, e.g. `T001`. Has to be unique in the file.
- `date`: `YYYY-MM-DD` and a real calendar date (`2026-02-30` is invalid).
- `kind`: `expense` or `income`.
- `category`: food, transport, rent, utilities, health, entertainment, education, salary, freelance, other.
- `amount`: a plain number greater than 0, at most 2 decimals. `nan`, `inf`, `1e3`, text and empty are invalid.
- `currency`: 3 capital letters, like `EUR`.

A few other things:

- Missing file, empty file, header only, or missing columns: one error message and exit code 1.
- Extra columns are ignored.
- Invalid rows are listed with the row number (row 1 is the header) and the reason. They are left out of the analysis. The input file is never written. `export` also refuses to overwrite the input file.
- Duplicate ids: I reject every row that shares the id, because I can't tell which one is right. See `DESIGN.md`.
- Currencies are never added together. Totals and percentages are always per currency.
- Category percentage is the category total divided by the total expenses of the same currency (or of the filtered rows, if you used a filter), times 100. That denominator is also in the export as `currency_total_expenses`. If it's 0 I show `N/A`. A currency with only income gets a `(no expenses)` line with `N/A`.

## Examples

`python -m budget_manager analyse data/sample_valid.csv` (shortened):

```
File: data/sample_valid.csv
Rows read: 25, valid: 25, invalid: 0

Overview (one line per currency, currencies are never added together)
currency  transactions  income expenses balance
     EUR            22 5850.00  2936.30 2913.70
     GBP             1  150.00     0.00  150.00
     USD             2  200.00    12.00  188.00

Monthly summary
currency   month  income expenses balance
     EUR 2026-09 2150.00   959.60 1190.40
     EUR 2026-10 1850.00  1029.25  820.75
     EUR 2026-11 1850.00   947.45  902.55
     GBP 2026-11  150.00     0.00  150.00
     USD 2026-10  200.00    12.00  188.00

Expenses by category (share = category total / total expenses of the same currency)
currency  rank      category total_expenses currency_total_expenses share_of_expenses_pct
     EUR     1          rent        2250.00                 2936.30                 76.63
     EUR     2          food         181.00                 2936.30                  6.16
     ...
     GBP     1 (no expenses)           0.00                    0.00                   N/A
     USD     1          food          12.00                   12.00                100.00
```

`python -m budget_manager filter data/sample_valid.csv --month 2026-10 --category food`:

```
Filter: month 2026-10, category food
2 transaction(s):
  id       date    kind category amount currency
T012 2026-10-03 expense     food  42.15      EUR
T015 2026-10-14 expense     food  12.00      USD
```

(then the same three tables, but only for those two rows)

`python -m budget_manager analyse data/sample_invalid.csv` lists the invalid rows and analyses the 3 valid ones:

```
Rows read: 18, valid: 3, invalid: 15
  row 4: duplicate id T003 (rows 4, 5)
  row 5: duplicate id T003 (rows 4, 5)
  row 6: date '2026-02-30' is not a real calendar date
  row 7: date '04/10/2026' must be written YYYY-MM-DD
  row 8: amount '-5.00' must be greater than 0
  row 11: amount '7.555' has more than 2 decimals
  ...
```

The export writes two files into `example_reports/` (they're in the repo):

- `monthly_summary.csv` — columns `currency, month, income, expenses, balance`
- `category_ranking.csv` — columns `currency, rank, category, total_expenses, currency_total_expenses, share_of_expenses_pct`

If you read `category_ranking.csv` back with pandas, use `keep_default_na=False`, otherwise the text `N/A` is treated as a missing value.

## Sample data

- `data/sample_valid.csv`: 25 valid transactions, Sep–Nov 2026, income and expenses, a few categories, currencies EUR, USD and GBP (GBP only has income, to show the N/A case).
- `data/sample_invalid.csv`: 18 rows, 15 of them invalid (duplicate id, bad dates, bad amounts, wrong kind/category/currency/id).
- `data/practice1_transactions.json`: 4 transactions in the Practice 1 JSON format, for the converter.

## Tests

```bash
python -m pytest
```

36 tests, all passing on my machine. They cover a normal summary, filters, a few edge cases, invalid data, missing/empty files, and reading an exported report back from disk.

## Interpretation

1. Rent is most of the spending: 2,250.00 of the 2,936.30 EUR spent in total, which is 76.63%. Food is second with only 6.16%.
2. The EUR balance went down from 1,190.40 in September to 820.75 in October. Expenses went up from 959.60 to 1,029.25, and income fell from 2,150.00 to 1,850.00 because there was no freelance income in October.

Limitation of the data: it's only 25 invented transactions over three months, and USD and GBP have just 2 and 1 transactions. There are no exchange rates, so I can't give one overall balance, and the percentages for USD and GBP don't really say much.

## Known limitations

- Amounts are floats, rounded to 2 decimals. Fine for this, but integer cents would be more exact.
- The rules are strict. A file with `Food` or `eur` will have a lot of invalid rows instead of being cleaned.
- Months with no transactions don't show up in the monthly summary.
- `export` overwrites earlier reports in the same folder (it never touches the input file).
- Only CSV is analysed. A Practice 1 JSON file has to be converted first. The Practice 1 app itself isn't in this repo.

## Commit identifier

The version I want reviewed is commit **COMMIT_ID_PLACEHOLDER**. A commit can't contain its own hash, so the commit after this one only changes the id in this section. You can check with `git diff COMMIT_ID_PLACEHOLDER HEAD`.
