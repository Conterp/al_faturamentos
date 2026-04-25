from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd
from tqdm.auto import tqdm

from src.config.settings import (
    BOARD_ORIGEM_ID,
    COL_CONTRATO,
    COL_OUTRAS_DED,
    LOG_PREFIX,
    ORIGIN_GROUP_IDS_TO_IGNORE,
)
from src.core.monday.execute_monday_query import (
    _extract_column_maps,
    query_board_items_minimal,
)
from src.core.utils import as_decimal, normalize_text


def build_df_origem() -> pd.DataFrame:
    cols = [COL_CONTRATO, COL_OUTRAS_DED]
    items = query_board_items_minimal(
        board_id=BOARD_ORIGEM_ID,
        column_ids=cols,
        board_name="DDA_Ativo",
    )

    rows: List[Dict[str, Any]] = []
    ignored = 0

    for it in tqdm(items, desc="Processando origem"):
        group = it.get("group") or {}
        group_id = str(group.get("id") or "").strip()
        group_title = str(group.get("title") or "").strip()

        if group_id in ORIGIN_GROUP_IDS_TO_IGNORE:
            ignored += 1
            continue

        cmap = _extract_column_maps(it.get("column_values", []))
        contrato = (cmap.get(COL_CONTRATO, {}).get("text") or "").strip()
        outras_ded_raw = as_decimal(cmap.get(COL_OUTRAS_DED, {}).get("text"))
        outras_ded = 0.0 if outras_ded_raw is None else outras_ded_raw

        rows.append({
            "origem_item_id": str(it.get("id", "")).strip(),
            "name": (it.get("name") or "").strip(),
            "origem_group_id": group_id,
            "origem_group_title": group_title,
            "contrato": contrato,
            "contrato_norm": normalize_text(contrato),
            "outras_ded_origem": outras_ded,
        })

    df_origin = pd.DataFrame(rows)
    print(f"{LOG_PREFIX} [INFO] Fetch origem concluido. validos={len(df_origin)} | ignorados_por_grupo={ignored}")
    return df_origin
