from __future__ import annotations

import time
from typing import List, Tuple

import pandas as pd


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
