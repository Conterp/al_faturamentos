from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd
from tqdm.auto import tqdm

from src.config.settings import (
    COL_ID_ORIGEM,
    COL_OUTRAS_DED,
    DESTINATIONS,
    LOG_PREFIX,
)
from src.core.monday.execute_monday_query import (
    _extract_column_maps,
    query_board_items_minimal,
)
from src.core.utils import as_decimal, normalize_id


def build_df_destino() -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []

    for dest_key, cfg in tqdm(DESTINATIONS.items(), desc="Lendo boards destino"):
        board_name = cfg.get("board_name", dest_key)
        board_id = cfg["board_id"]
        items = query_board_items_minimal(
            board_id=board_id,
            column_ids=[COL_ID_ORIGEM, COL_OUTRAS_DED],
            board_name=board_name,
        )

        for it in items:
            cmap = _extract_column_maps(it.get("column_values", []))
            id_origem = (cmap.get(COL_ID_ORIGEM, {}).get("text") or "").strip()
            outras_ded_raw = as_decimal(cmap.get(COL_OUTRAS_DED, {}).get("text"))
            rows.append({
                "dest_item_id": str(it.get("id", "")).strip(),
                "dest_board_id": board_id,
                "dest_key": dest_key,
                "dest_group_id": (it.get("group") or {}).get("id"),
                "dest_group_name": (it.get("group") or {}).get("title"),
                "documentos": (it.get("name") or "").strip(),
                "id_origem": id_origem,
                "id_origem_norm": normalize_id(id_origem),
                "outras_ded_dest": 0.0 if outras_ded_raw is None else outras_ded_raw,
            })

    df_destination = pd.DataFrame(rows)
    print(f"{LOG_PREFIX} [INFO] Fetch destinos concluido. linhas={len(df_destination)}")
    return df_destination
