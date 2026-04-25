from __future__ import annotations

import time
from typing import Any, Dict, List

import pandas as pd
from tqdm.auto import tqdm

from src.config.settings import ACTION_SLEEP_SECONDS, LOG_PREFIX
from src.core.monday.execute_monday_query import execute_monday_query

_MUTATION = """
mutation ($item_id: ID!) {
  delete_item(item_id: $item_id) { id }
}
"""


def run_delete_wrong_board_items(df_input: pd.DataFrame, dry_run: bool = False) -> pd.DataFrame:
    if df_input.empty:
        print(f"{LOG_PREFIX} [INFO] Nenhum item em board errado para deletar")
        return pd.DataFrame()

    rows: List[Dict[str, Any]] = []
    for _, row in tqdm(df_input.iterrows(), total=len(df_input), desc="Delete wrong boards"):
        item_id = str(row.get("dest_item_id", "")).strip()
        rec: Dict[str, Any] = {
            "reason": "wrong_boards",
            "dest_item_id": item_id,
            "dest_board_id": row.get("dest_board_id"),
            "status": "",
            "error": None,
        }

        if dry_run:
            rec["status"] = "dry_run"
            rows.append(rec)
            continue

        try:
            execute_monday_query(
                query=_MUTATION,
                variables={"item_id": item_id},
                operation_name="delete_wrong_boards",
            )
            rec["status"] = "deleted"
        except Exception as exc:
            rec["status"] = "error"
            rec["error"] = str(exc)[:1500]

        rows.append(rec)
        time.sleep(ACTION_SLEEP_SECONDS)

    return pd.DataFrame(rows)
