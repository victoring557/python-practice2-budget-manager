import json
from pathlib import Path

import pandas as pd

from budget_manager.loader import DataError
from budget_manager.models import FIELDS


def json_to_csv(json_path, csv_path):
    """Turn the Practice 1 data file (JSON list) into a CSV the new code can read."""
    json_path = Path(json_path)
    csv_path = Path(csv_path)
    if not json_path.exists():
        raise DataError(f"File not found: {json_path}.")
    if csv_path.exists():
        raise DataError(f"{csv_path} already exists, I will not overwrite it.")

    try:
        records = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise DataError(f"{json_path} is not valid JSON (line {err.lineno}): {err.msg}") from None
    if not isinstance(records, list):
        raise DataError(f"{json_path} should contain a JSON list of transactions.")
    if not records:
        raise DataError(f"{json_path} has no transactions to convert.")

    # missing keys become empty cells, the validation will report them later
    df = pd.DataFrame(records).reindex(columns=list(FIELDS))
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False, float_format="%.2f")
    return len(df)
