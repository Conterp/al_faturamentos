from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from tqdm.auto import tqdm

from src.config.settings import (
    BOARD_ORIGEM_ID,
    COL_OUTRAS_DED,
    COLUMN_ID_TO_LABEL,
    CREATE_COLUMN_IDS,
    LOG_PREFIX,
)
from src.core.monday.execute_monday_query import (
    _extract_column_maps,
    query_items_by_ids,
)
from src.core.utils import as_decimal, normalize_text


def _safe_json_load(raw_value: Optional[str]) -> Optional[Dict[str, Any]]:
    if not raw_value:
        return None
    try:
        parsed = json.loads(raw_value)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _column_value_to_internal(
    column_id: str,
    text_value: Optional[str],
    raw_value: Optional[str],
) -> Optional[Any]:
    if column_id == "name":
        return None

    txt = (text_value or "").strip()

    if column_id.startswith("dropdown_"):
        labels = [x.strip() for x in txt.split(",") if x.strip()]
        return {"labels": labels} if labels else None

    if column_id.startswith("color_"):
        return {"label": txt} if txt else None

    if column_id.startswith("date_"):
        parsed = _safe_json_load(raw_value)
        if parsed and parsed.get("date"):
            return {"date": str(parsed["date"])[:10]}
        if re.match(r"^\d{4}-\d{2}-\d{2}$", txt):
            return {"date": txt}
        return None

    if column_id.startswith("numeric_"):
        val = as_decimal(txt)
        return 0 if val is None else val

    if column_id.startswith("text_"):
        return txt if txt else ""

    return txt if txt else ""


def _to_view_value(value: Any) -> Any:
    if isinstance(value, dict):
        if "labels" in value:
            return ", ".join(str(x) for x in value.get("labels", []))
        if "label" in value:
            return str(value.get("label"))
        if "date" in value:
            return str(value.get("date"))
        return json.dumps(value, ensure_ascii=False)
    return value


def _roundup_2(value: float) -> float:
    return float(np.ceil(float(value) * 100.0) / 100.0)


def _to_percent_decimal(value: Any) -> float:
    if value is None:
        return 0.0
    s = str(value).strip().replace("%", "").strip()
    if not s:
        return 0.0
    num = as_decimal(s)
    if num is None:
        return 0.0
    return float(num) / 100.0 if num > 1 else float(num)


def _label_from_value(value: Any) -> str:
    if isinstance(value, dict):
        if "label" in value:
            return str(value.get("label") or "").strip()
        if "labels" in value and value.get("labels"):
            return str(value.get("labels")[0]).strip()
    if value is None:
        return ""
    return str(value).strip()


def _num_from_value(value: Any) -> float:
    n = as_decimal(value)
    return 0.0 if n is None else float(n)


def _to_iso_date(value: Any) -> Optional[str]:
    if isinstance(value, dict):
        d = value.get("date")
        if d:
            return str(d)[:10]
    s = str(value or "").strip()
    return s[:10] if re.match(r"^\d{4}-\d{2}-\d{2}$", s[:10]) else None


def _medicao_a_emissao_days(raw_rec: Dict[str, Any]) -> int:
    dt_emissao = _to_iso_date(raw_rec.get("date_mkpdkd3h"))
    dt_fim = _to_iso_date(raw_rec.get("date_mkpd4q77"))
    if not dt_emissao or not dt_fim:
        return 0
    try:
        d1 = pd.to_datetime(dt_emissao)
        d2 = pd.to_datetime(dt_fim)
        return int((d1 - d2).days)
    except Exception:
        return 0


def _calc_derived_outputs(raw_rec: Dict[str, Any]) -> Dict[str, Any]:
    tipo = normalize_text(_label_from_value(raw_rec.get("color_mkpe91rv")))
    cliente = normalize_text(_label_from_value(raw_rec.get("color_mkpjvjks")))

    valor_bruto = _num_from_value(raw_rec.get("numeric_mkpda90d"))
    iss_aliquota = _to_percent_decimal(raw_rec.get("numeric_mkpkfjfs"))
    irrf_aliquota = _to_percent_decimal(raw_rec.get("numeric_mkpk9f94"))
    mao_obra = _num_from_value(raw_rec.get("numeric_mkpjkpjc"))
    inss_aliquota = _to_percent_decimal(raw_rec.get("text_mkpdjshw"))

    eh_medicao = tipo == "MEDICAO"
    cliente_especial = cliente in {"PETROBRAS", "ENEVA"}

    pis_valor = _roundup_2(valor_bruto * 0.0065) if eh_medicao else ""
    cofins_valor = _roundup_2(valor_bruto * 0.03) if eh_medicao else 0.0
    csll_valor = _roundup_2(valor_bruto * 0.01) if eh_medicao else 0.0

    pcc_valor = _num_from_value(pis_valor) + _num_from_value(cofins_valor) + _num_from_value(csll_valor)
    iss_valor = _roundup_2(iss_aliquota * valor_bruto)
    irrf_valor = _roundup_2(valor_bruto * irrf_aliquota)

    valor_material_equip = (valor_bruto - mao_obra) if cliente_especial else ""
    base_inss = mao_obra if cliente_especial else valor_bruto
    inss_retido = _roundup_2(inss_aliquota * base_inss)

    return {
        "Pis Valor": pis_valor,
        "Cofins Valor": cofins_valor,
        "Csll Valor": csll_valor,
        "Pcc Valor": _roundup_2(pcc_valor),
        "Iss Valor": iss_valor,
        "Irrf Valor": irrf_valor,
        "Valor Material E Equipamento": valor_material_equip,
        "Inss Retido": inss_retido,
        "Medicao A Emissao": _medicao_a_emissao_days(raw_rec),
    }


_VIEW_ORDER = [
    "Id Origem", "Documentos", "Destino", "Prefeitura", "Contrato", "Tipo Faturamento", "Cliente",
    "RmNlFrs", "Numero Contrato", "Data Emissao", "Periodo Medicao Inicio", "Periodo Medicao Fim", "Medicao A Emissao",
    "Valor Bruto", "Pis Valor", "Cofins Valor", "Csll Valor", "Pcc Valor",
    "Iss Aliquota", "Iss Valor", "Irrf Aliquota", "Irrf Valor",
    "Valor Mao De Obra", "Valor Material E Equipamento", "Inss Aliquota", "Inss Retido",
    "Retencao Contratual", "Valor Liquido Nf", "Total Impostos", "Outras Deducoes",
    "Status Cliente", "Protocolo",
]


def build_df_enriched(
    df_novos: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if df_novos.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    ids_list = sorted(df_novos["origem_item_id"].astype(str).tolist())
    cols = [c for c in CREATE_COLUMN_IDS if c != "name"] + [COL_OUTRAS_DED]

    origin_items = query_items_by_ids(
        item_ids=ids_list,
        column_ids=cols,
        operation_name="enrich_new_items_by_ids",
    )
    by_id = {
        str(item.get("id", "")): item
        for item in origin_items
        if str((item.get("board") or {}).get("id", "")) == str(BOARD_ORIGEM_ID)
    }

    rows_raw: List[Dict[str, Any]] = []
    rows_view: List[Dict[str, Any]] = []
    missing_rows: List[Dict[str, Any]] = []

    for _, row in tqdm(df_novos.iterrows(), total=len(df_novos), desc="Enriquecendo novos itens"):
        origem_item_id = str(row["origem_item_id"])
        item = by_id.get(origem_item_id)
        if not item:
            missing_rows.append({"origem_item_id": origem_item_id, "dest_key": row.get("dest_key")})
            continue

        cmap = _extract_column_maps(item.get("column_values", []))

        raw_rec: Dict[str, Any] = {
            "origem_item_id": origem_item_id,
            "name": row["name"],
            "dest_key": row["dest_key"],
        }
        view_rec: Dict[str, Any] = {
            "Id Origem": origem_item_id,
            "Documentos": row["name"],
            "Destino": row["dest_key"],
        }

        for col_id in CREATE_COLUMN_IDS:
            if col_id == "name":
                continue
            parsed_col = _column_value_to_internal(
                column_id=col_id,
                text_value=cmap.get(col_id, {}).get("text"),
                raw_value=cmap.get(col_id, {}).get("value"),
            )
            raw_rec[col_id] = parsed_col
            view_rec[COLUMN_ID_TO_LABEL.get(col_id, col_id)] = _to_view_value(parsed_col)

        calc_out = _calc_derived_outputs(raw_rec)
        for k, v in calc_out.items():
            view_rec[k] = v

        rows_raw.append(raw_rec)
        rows_view.append(view_rec)

    df_raw = pd.DataFrame(rows_raw)
    df_view = pd.DataFrame(rows_view)

    if not df_view.empty:
        for col in _VIEW_ORDER:
            if col not in df_view.columns:
                df_view[col] = ""
        df_view = df_view[_VIEW_ORDER]

    df_missing = pd.DataFrame(missing_rows)

    print(f"{LOG_PREFIX} [INFO] Enrich concluido. raw={len(df_raw)} | missing={len(df_missing)}")
    return df_raw, df_view, df_missing
