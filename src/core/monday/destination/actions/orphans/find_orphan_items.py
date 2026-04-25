from __future__ import annotations

import pandas as pd

from src.config.settings import LOG_PREFIX


def build_df_wrong_boards(
    df_destino_atual: pd.DataFrame,
    df_origem_validos: pd.DataFrame,
) -> pd.DataFrame:
    if df_destino_atual.empty or df_origem_validos.empty:
        return pd.DataFrame()

    expected = (
        df_origem_validos[["id_origem_norm", "dest_key"]]
        .drop_duplicates()
        .rename(columns={"dest_key": "expected_dest_key"})
    )

    work = df_destino_atual.merge(expected, on="id_origem_norm", how="left")
    wrong = work[
        work["id_origem_norm"].astype(str).str.strip().ne("")
        & work["expected_dest_key"].notna()
        & work["dest_key"].ne(work["expected_dest_key"])
    ].copy()

    print(f"{LOG_PREFIX} [INFO] Itens em board errado: {len(wrong)}")
    return wrong


def build_df_no_origin(
    df_destino_atual: pd.DataFrame,
    df_origem_validos: pd.DataFrame,
) -> pd.DataFrame:
    if df_destino_atual.empty:
        return pd.DataFrame()

    origin_ids = (
        set(df_origem_validos["id_origem_norm"].astype(str).str.strip())
        if not df_origem_validos.empty
        else set()
    )

    id_norm = df_destino_atual["id_origem_norm"].astype(str).str.strip()
    no_origin = df_destino_atual[id_norm.eq("") | ~id_norm.isin(origin_ids)].copy()

    print(f"{LOG_PREFIX} [INFO] Itens sem origem: {len(no_origin)}")
    return no_origin
