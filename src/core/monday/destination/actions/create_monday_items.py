from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import pandas as pd
from tqdm.auto import tqdm

from src.config.settings import (
    ACTION_SLEEP_SECONDS,
    DESTINATION_EXECUTION_ORDER,
    LOG_PREFIX,
)
from src.core.monday.execute_monday_query import execute_monday_query

_MUTATION = """
mutation ($board_id: ID!, $group_id: String!, $item_name: String!, $column_values: JSON!) {
  create_item(board_id: $board_id, group_id: $group_id, item_name: $item_name, column_values: $column_values) { id }
}
"""


def build_df_create_results(
    df_payload: pd.DataFrame,
    dry_run: bool = False,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    if df_payload.empty:
        return pd.DataFrame(), pd.DataFrame()

    payload_ok = df_payload[df_payload["payload_status"] == "ok"].copy()
    rows: List[Dict[str, Any]] = []

    for dest_key in DESTINATION_EXECUTION_ORDER:
        df_board = payload_ok[payload_ok["dest_key"] == dest_key].copy()
        if df_board.empty:
            continue

        print(f"{LOG_PREFIX} [INFO] Create board {dest_key}: inicio | planned={len(df_board)}")

        for _, row in tqdm(df_board.iterrows(), total=len(df_board), desc=f"Create {dest_key}"):
            rec: Dict[str, Any] = {
                "origem_item_id": row["origem_item_id"],
                "documentos": row["documentos"],
                "dest_key": row["dest_key"],
                "dest_board_id": row["dest_board_id"],
                "status": "",
                "dest_item_id_created": None,
                "error": None,
            }

            if dry_run:
                rec["status"] = "dry_run"
                rows.append(rec)
                continue

            try:
                data = execute_monday_query(
                    query=_MUTATION,
                    variables={
                        "board_id": row["dest_board_id"],
                        "group_id": row["dest_group_id"],
                        "item_name": row["documentos"],
                        "column_values": row["payload_json"],
                    },
                    operation_name=f"create_items_{dest_key}",
                )
                created = data.get("create_item") or {}
                rec["status"] = "created"
                rec["dest_item_id_created"] = str(created.get("id", ""))
            except Exception as exc:
                rec["status"] = "error"
                rec["error"] = str(exc)[:1500]

            rows.append(rec)
            time.sleep(ACTION_SLEEP_SECONDS)

        succ = sum(1 for r in rows if r.get("dest_key") == dest_key and r.get("status") in ("created", "dry_run"))
        err = sum(1 for r in rows if r.get("dest_key") == dest_key and r.get("status") == "error")
        print(f"{LOG_PREFIX} [INFO] Create board {dest_key}: fim | success={succ} | error={err}")

    df_result = pd.DataFrame(rows)
    if df_result.empty:
        return df_result, pd.DataFrame()

    df_by_board = (
        df_result.groupby(["dest_key", "status"], as_index=False)
        .size()
        .rename(columns={"size": "qtd"})
        .sort_values(["dest_key", "status"])
        .reset_index(drop=True)
    )
    return df_result, df_by_board
