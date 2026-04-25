from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from src.config.settings import COMPLETENESS_COLS, LOG_PREFIX
from src.core.monday.execute_monday_query import (
    _extract_column_maps,
    query_items_by_ids,
)
from src.core.utils import as_decimal


def _compute_completeness_score(cmap: Dict[str, Dict[str, Any]]) -> int:
    score = 0
    for col_id in COMPLETENESS_COLS:
        txt = (cmap.get(col_id, {}).get("text") or "").strip()
        if not txt:
            continue
        if col_id.startswith("numeric_"):
            num = as_decimal(txt)
            if num is not None and abs(num) > 0:
                score += 1
            continue
        score += 1
    return score


def build_df_duplicates(df_destino_atual: pd.DataFrame) -> pd.DataFrame:
    if df_destino_atual.empty:
        return pd.DataFrame()

    dup_base = df_destino_atual[df_destino_atual["id_origem_norm"].astype(str).str.strip() != ""].copy()
    dup_base = dup_base[dup_base.duplicated(subset=["dest_board_id", "id_origem_norm"], keep=False)]

    if dup_base.empty:
        print(f"{LOG_PREFIX} [INFO] Nenhum duplicado encontrado")
        return pd.DataFrame()

    item_ids = dup_base["dest_item_id"].astype(str).tolist()
    details = query_items_by_ids(
        item_ids=item_ids,
        column_ids=COMPLETENESS_COLS,
        operation_name="detect_duplicates",
    )
    score_by_item: Dict[str, int] = {}
    for item in details:
        iid = str(item.get("id", "")).strip()
        cmap = _extract_column_maps(item.get("column_values", []))
        score_by_item[iid] = _compute_completeness_score(cmap)

    work = dup_base.copy()
    work["completeness_score"] = work["dest_item_id"].map(lambda x: score_by_item.get(str(x), 0))
    work["dest_item_id_num"] = pd.to_numeric(work["dest_item_id"], errors="coerce")
    work = work.sort_values(
        by=["dest_board_id", "id_origem_norm", "completeness_score", "dest_item_id_num"],
        ascending=[True, True, False, True],
        kind="stable",
    )
    work["dup_rank"] = work.groupby(["dest_board_id", "id_origem_norm"]).cumcount() + 1
    work["action"] = np.where(work["dup_rank"] == 1, "keep", "delete")

    df_to_delete = work[work["action"] == "delete"].copy()
    print(f"{LOG_PREFIX} [INFO] Duplicados a deletar: {len(df_to_delete)}")
    return df_to_delete
