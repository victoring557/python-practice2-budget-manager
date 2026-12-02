# Design notes

## Cleaning decision: duplicate IDs

If two or more rows share the same id, I reject all of them and list them as invalid. I do not keep the first one. Nothing in the file tells me which row is the correct one (the two T003 rows in `data/sample_invalid.csv` have different dates and amounts), and keeping one by guessing could put a wrong number into the totals. In Practice 1 the CSV import kept the first row and skipped the rest. I changed that on purpose, because the brief says ambiguous values must not be silently fixed. The same idea is behind the other rules: a value like `Food` or `eur` is reported as invalid and not changed, and the original file is never written to.

## Architecture: loading, analysis and CLI are separate

- `loader.py` reads the CSV (as text) and validates it. It does not calculate anything.
- `analysis.py` only works on a DataFrame of valid rows and returns DataFrames. It does not read files or print.
- `cli.py` parses the arguments, calls the other two and prints or exports the result.

I validate once, right after loading, so the analysis functions can trust their input and stay short. It also made the tests easy: I can test the analysis on a small DataFrame without touching the command line, and test the CLI separately for exports and error messages.
