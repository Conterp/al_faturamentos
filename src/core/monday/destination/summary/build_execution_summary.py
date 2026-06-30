from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import pandas as pd

from src.core.webhook.send_to_n8n import send_summary_to_n8n


def _count_status(df: pd.DataFrame, ok_statuses: List[str]) -> Tuple[int, int, int]:
    if df is None or df.empty:
        return 0, 0, 0
    planned = int(len(df))
    success = int(df["status"].isin(ok_statuses).sum()) if "status" in df.columns else 0
    error = int((df["status"] == "error").sum()) if "status" in df.columns else 0
    return planned, success, error


def _format_duration(elapsed_seconds: float) -> str:
    total_seconds = max(0, int(round(elapsed_seconds)))
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes}.{seconds:02d}"


def _df_to_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    if df is None or df.empty:
        return []

    df_safe = df.astype(object).where(pd.notnull(df), None)
    return df_safe.to_dict(orient="records")


def build_df_execution_summary(
    pipeline_start_ts: float,
    df_create_result: pd.DataFrame,
    df_update_result: pd.DataFrame,
    df_delete_duplicates_result: pd.DataFrame,
    df_delete_wrong_boards_result: pd.DataFrame,
    df_delete_no_origin_result: pd.DataFrame,
) -> pd.DataFrame:
    rows = []

    p, s, e = _count_status(df_create_result, ["created", "dry_run"])
    rows.append({"ACTION": "CREATE DESTINATION ITEMS", "PLANNED": p, "SUCCESS": s, "ERROR": e})

    p, s, e = _count_status(df_update_result, ["updated", "dry_run"])
    rows.append({"ACTION": "UPDATE OUTRAS DEDUCOES", "PLANNED": p, "SUCCESS": s, "ERROR": e})

    p, s, e = _count_status(df_delete_duplicates_result, ["deleted", "dry_run"])
    rows.append({"ACTION": "DELETE DUPLICATES", "PLANNED": p, "SUCCESS": s, "ERROR": e})

    p, s, e = _count_status(df_delete_wrong_boards_result, ["deleted", "dry_run"])
    rows.append({"ACTION": "DELETE WRONG BOARDS", "PLANNED": p, "SUCCESS": s, "ERROR": e})

    p, s, e = _count_status(df_delete_no_origin_result, ["deleted", "dry_run"])
    rows.append({"ACTION": "DELETE NO ORIGIN", "PLANNED": p, "SUCCESS": s, "ERROR": e})

    duration_fmt = _format_duration(time.time() - pipeline_start_ts)
    rows.append({"ACTION": "PIPELINE DURATION (MIN)", "PLANNED": duration_fmt, "SUCCESS": "", "ERROR": ""})

    return pd.DataFrame(rows)


def build_df_actual_by_dest(df_dest_audit: pd.DataFrame) -> pd.DataFrame:
    if df_dest_audit.empty:
        return pd.DataFrame(columns=["dest_key", "ACTUAL_ROWS"])
    return (
        df_dest_audit[df_dest_audit["id_origem_norm"].astype(str).str.strip() != ""]
        .groupby("dest_key", as_index=False)
        .size()
        .rename(columns={"size": "ACTUAL_ROWS"})
    )


def build_df_reconcile_by_dest(
    df_expected: pd.DataFrame,
    df_actual: pd.DataFrame,
) -> pd.DataFrame:
    df = df_expected.merge(df_actual, on="dest_key", how="outer").fillna(0)
    df["EXPECTED_ROWS"] = df["EXPECTED_ROWS"].astype(int)
    df["ACTUAL_ROWS"] = df["ACTUAL_ROWS"].astype(int)
    df["DELTA"] = df["ACTUAL_ROWS"] - df["EXPECTED_ROWS"]
    df = df.rename(columns={"dest_key": "DEST_KEY"})
    return df.sort_values("DEST_KEY").reset_index(drop=True)


def build_summary_payload(
    df_execution_summary: pd.DataFrame,
    df_reconciliation_summary: pd.DataFrame,
) -> Dict[str, Any]:
    return {
        "pipeline": "faturamento",
        "execution_summary": _df_to_records(df_execution_summary),
        "reconciliation_summary": _df_to_records(df_reconciliation_summary),
    }


if __name__ == "__main__":
    df_execution_summary_test = pd.DataFrame(
    [
        {
            "ACTION": "CREATE DESTINATION ITEMS",
            "PLANNED": 12,
            "SUCCESS": 10,
            "ERROR": 2,
        },
        {
            "ACTION": "UPDATE OUTRAS DEDUCOES",
            "PLANNED": 6,
            "SUCCESS": 5,
            "ERROR": 1,
        },
        {
            "ACTION": "DELETE DUPLICATES",
            "PLANNED": 4,
            "SUCCESS": 4,
            "ERROR": 0,
        },
        {
            "ACTION": "DELETE WRONG BOARDS",
            "PLANNED": 3,
            "SUCCESS": 2,
            "ERROR": 1,
        },
        {
            "ACTION": "DELETE NO ORIGIN",
            "PLANNED": 7,
            "SUCCESS": 6,
            "ERROR": 1,
        },
        {
            "ACTION": "PIPELINE DURATION (MIN)",
            "PLANNED": "1.45",
            "SUCCESS": "",
            "ERROR": "",
        },
    ]
    )

    df_reconciliation_summary_test = pd.DataFrame(
    [
        {
            "DEST_KEY": "ATP",
            "EXPECTED_ROWS": 172,
            "ACTUAL_ROWS": 170,
            "DELTA": -2,
        },
        {
            "DEST_KEY": "ENEVA",
            "EXPECTED_ROWS": 58,
            "ACTUAL_ROWS": 61,
            "DELTA": 3,
        },
        {
            "DEST_KEY": "FLUIDOS_MAR",
            "EXPECTED_ROWS": 44,
            "ACTUAL_ROWS": 44,
            "DELTA": 0,
        },
        {
            "DEST_KEY": "FS_BIO_CPT01",
            "EXPECTED_ROWS": 39,
            "ACTUAL_ROWS": 37,
            "DELTA": -2,
        },
        {
            "DEST_KEY": "SPTS",
            "EXPECTED_ROWS": 382,
            "ACTUAL_ROWS": 385,
            "DELTA": 3,
        },
    ]
    )

    payload = build_summary_payload(
        df_execution_summary=df_execution_summary_test,
        df_reconciliation_summary=df_reconciliation_summary_test,
    )

    print(json.dumps(payload, ensure_ascii=False, indent=2))

    send_summary_to_n8n(payload)