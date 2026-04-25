from __future__ import annotations

import json
from typing import Any, List

import pandas as pd
from tqdm.auto import tqdm

from src.config.settings import (
    COL_ID_ORIGEM,
    CREATE_COLUMN_IDS,
    DESTINATIONS,
    SOURCE_TO_DEST_COLUMN_ID_MAP,
)
from src.core.utils import as_decimal


def _is_effectively_empty(value: Any) -> bool:
    if value is None:
        return True
    if value == "":
        return True
    if isinstance(value, dict) and "ids" in value:
        return len(value.get("ids", [])) == 0
    return False


def _format_number_for_api(value: Any) -> str:
    num = as_decimal(value)
    if num is None:
        return "0"
    formatted = f"{num:.10f}".rstrip("0").rstrip(".")
    return formatted if "." in f"{num:.10f}" else str(num)


def build_df_payload(df_raw: pd.DataFrame) -> pd.DataFrame:
    if df_raw.empty:
        return pd.DataFrame()

    rows: List[Any] = []

    for _, row in tqdm(df_raw.iterrows(), total=len(df_raw), desc="Montando payload"):
        dest_key = row["dest_key"]
        cfg = DESTINATIONS[dest_key]

        rec = {
            "origem_item_id": row["origem_item_id"],
            "documentos": row["name"],
            "dest_key": dest_key,
            "dest_board_id": cfg["board_id"],
            "dest_group_id": cfg["group_id"],
            "payload_json": None,
            "payload_status": "",
            "payload_error": None,
        }

        try:
            payload = {}
            for source_col_id in CREATE_COLUMN_IDS:
                if source_col_id == "name":
                    continue
                if source_col_id not in row.index:
                    continue
                value = row[source_col_id]
                if _is_effectively_empty(value):
                    continue
                dest_col_id = SOURCE_TO_DEST_COLUMN_ID_MAP.get(source_col_id, source_col_id)
                if dest_col_id.startswith("numeric_"):
                    payload[dest_col_id] = _format_number_for_api(value)
                else:
                    payload[dest_col_id] = value

            payload[COL_ID_ORIGEM] = str(row["origem_item_id"])
            rec["payload_json"] = json.dumps(payload, ensure_ascii=False)
            rec["payload_status"] = "ok"
        except Exception as exc:
            rec["payload_status"] = "erro"
            rec["payload_error"] = str(exc)[:1500]

        rows.append(rec)

    return pd.DataFrame(rows)
