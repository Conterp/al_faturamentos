from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import pandas as pd
from tqdm.auto import tqdm

from src.config.settings import ACTION_SLEEP_SECONDS, COL_OUTRAS_DED, LOG_PREFIX
from src.core.monday.execute_monday_query import execute_monday_query
from src.core.utils import as_decimal

_MUTATION = """
mutation ($board_id: ID!, $item_id: ID!, $column_id: String!, $value: String!) {
  change_simple_column_value(board_id: $board_id, item_id: $item_id, column_id: $column_id, value: $value) { id }
}
"""


def build_df_update_results(
    df_existentes: pd.DataFrame,
    dry_run: bool = False,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    if df_existentes.empty:
        return pd.DataFrame(), pd.DataFrame()

    work = df_existentes.copy()
    work["outras_ded_origem_num"] = work["outras_ded_origem"].apply(as_decimal)
    work["outras_ded_dest_num"] = work["outras_ded_dest"].apply(as_decimal)
    work["needs_update"] = (
        work["outras_ded_origem_num"].fillna(0.0).round(2)
        != work["outras_ded_dest_num"].fillna(0.0).round(2)
    )
    df_to_update = work[work["needs_update"]].copy()

    if df_to_update.empty:
        print(f"{LOG_PREFIX} [INFO] Nenhum item requer atualizacao de outras_ded")
        return df_to_update, pd.DataFrame()

    rows: List[Dict[str, Any]] = []
    for _, row in tqdm(df_to_update.iterrows(), total=len(df_to_update), desc="Atualizando Outras Deducoes"):
        rec: Dict[str, Any] = {
            "dest_item_id": row["dest_item_id"],
            "dest_board_id": row["dest_board_id"],
            "id_origem_norm": row["id_origem_norm"],
            "from_value": row["outras_ded_dest_num"],
            "to_value": row["outras_ded_origem_num"],
            "status": "",
            "error": None,
        }

        if dry_run:
            rec["status"] = "dry_run"
            rows.append(rec)
            continue

        try:
            val = "" if row["outras_ded_origem_num"] is None else str(row["outras_ded_origem_num"])
            execute_monday_query(
                query=_MUTATION,
                variables={
                    "board_id": row["dest_board_id"],
                    "item_id": row["dest_item_id"],
                    "column_id": COL_OUTRAS_DED,
                    "value": val,
                },
                operation_name="update_outras_ded",
            )
            rec["status"] = "updated"
        except Exception as exc:
            rec["status"] = "error"
            rec["error"] = str(exc)[:1500]

        rows.append(rec)
        time.sleep(ACTION_SLEEP_SECONDS)

    return df_to_update, pd.DataFrame(rows)
