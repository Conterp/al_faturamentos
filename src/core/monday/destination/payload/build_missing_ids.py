from __future__ import annotations

from typing import Tuple

import pandas as pd

from src.config.settings import DESTINATIONS
from src.core.utils import get_dest_key_by_contrato, normalize_id


def filter_ctt_valid(df_origem: pd.DataFrame) -> pd.DataFrame:
    df = df_origem.copy()
    df["dest_key"] = df["contrato"].apply(lambda c: get_dest_key_by_contrato(c, DESTINATIONS))
    df = df[df["dest_key"].notna()].copy()
    df["id_origem_norm"] = df["origem_item_id"].map(normalize_id)
    return df


def compare_origem_destino(
    df_origem_validos: pd.DataFrame,
    df_destino_atual: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    existing_ids = (
        set(df_destino_atual["id_origem_norm"].dropna().astype(str))
        if not df_destino_atual.empty
        else set()
    )
    df_new = df_origem_validos[~df_origem_validos["id_origem_norm"].isin(existing_ids)].copy()

    if df_destino_atual.empty:
        df_existing = pd.DataFrame()
    else:
        df_existing = df_origem_validos.merge(
            df_destino_atual,
            on="id_origem_norm",
            how="inner",
            suffixes=("_origem", "_dest"),
        )
    return df_new, df_existing


def build_df_expected_by_dest(df_origem_validos: pd.DataFrame) -> pd.DataFrame:
    if df_origem_validos.empty:
        return pd.DataFrame(columns=["dest_key", "EXPECTED_ROWS"])
    return (
        df_origem_validos.groupby("dest_key", as_index=False)
        .size()
        .rename(columns={"size": "EXPECTED_ROWS"})
    )
