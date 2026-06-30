from __future__ import annotations

import os
from typing import Any, Dict, Optional

from dotenv import load_dotenv

load_dotenv()


def _get_str(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.getenv(name)
    if value is None:
        return default
    value = value.strip()
    return value if value else default


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not str(value).strip():
        return default
    return int(value)


def _get_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or not str(value).strip():
        return default
    return float(value)


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or not str(value).strip():
        return default
    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "y", "sim", "s"}:
        return True
    if normalized in {"0", "false", "no", "n", "nao"}:
        return False
    raise ValueError(f"Variavel {name} invalida para bool: {value}")


def _mask_token(token: Optional[str], head: int = 4, tail: int = 3) -> str:
    if not token:
        return "MISSING"
    if len(token) <= head + tail:
        return "*" * len(token)
    return f"{token[:head]}...{token[-tail:]} (len={len(token)})"


def _preview(value: Optional[str], size: int = 12) -> str:
    if not value:
        return "MISSING"
    value = str(value)
    return value[:size] + ("..." if len(value) > size else "")


LOG_PREFIX: str = _get_str("PIPELINE_LOG_PREFIX", "[FATURAMENTO]") or "[FATURAMENTO]"
API_URL: str = _get_str("MONDAY_BASE_URL", "https://api.monday.com/v2") or "https://api.monday.com/v2"
TOKEN_MONDAY: Optional[str] = _get_str("MONDAY_API_TOKEN")

HEADERS: Dict[str, str] = {
    "Authorization": TOKEN_MONDAY or "",
    "Content-Type": "application/json",
}

MAX_RETRIES: int = _get_int("MONDAY_MAX_RETRIES", 5)
REQUEST_TIMEOUT: int = _get_int("MONDAY_REQUEST_TIMEOUT", 60)
BASE_DELAY: float = _get_float("MONDAY_BACKOFF_BASE", 1.0)
BACKOFF_FACTOR: float = _get_float("MONDAY_BACKOFF_FACTOR", 2.0)
MAX_DELAY: float = _get_float("MONDAY_BACKOFF_CAP", 30.0)
JITTER_MIN: float = _get_float("MONDAY_JITTER_MIN", 0.0)
JITTER_MAX: float = _get_float("MONDAY_JITTER_MAX", 0.5)

PAGE_LIMIT: int = _get_int("MONDAY_PAGE_LIMIT", 500)
MOSTRAR_PROGRESSO: bool = _get_bool("PIPELINE_SHOW_PROGRESS", True)

ACTION_SLEEP_SECONDS: float = _get_float("MONDAY_ACTION_SLEEP_SECONDS", 0.15)
CREATE_SLEEP_SECONDS: float = _get_float("MONDAY_CREATE_SLEEP_SECONDS", 0.15)

CREATE_DRY_RUN: bool = _get_bool("PIPELINE_CREATE_DRY_RUN", False)
DELETE_DUPLICATE_DRY_RUN: bool = _get_bool("PIPELINE_DELETE_DUPLICATE_DRY_RUN", False)
DELETE_WRONG_BOARD_DRY_RUN: bool = _get_bool("PIPELINE_DELETE_WRONG_BOARD_DRY_RUN", False)
DELETE_NO_ORIGIN_DRY_RUN: bool = _get_bool("PIPELINE_DELETE_NO_ORIGIN_DRY_RUN", False)
UPDATE_DRY_RUN: bool = _get_bool("PIPELINE_UPDATE_DRY_RUN", False)

# ---------------------------------------------------------------------------
# n8n
# ---------------------------------------------------------------------------
N8N_SUMMARY_WEBHOOK_URL: Optional[str] = _get_str("N8N_SUMMARY_WEBHOOK_URL")
N8N_REQUEST_TIMEOUT: int = _get_int("N8N_REQUEST_TIMEOUT", 60)

BOARD_ORIGEM_ID: str = "8788746861"  # DDA_Ativo
COL_CONTRATO: str = "dropdown_mkpdt8jr"
COL_ID_ORIGEM: str = "text_mm2ntbsn"
COL_OUTRAS_DED: str = "numeric_mkq2y0xp"

ORIGIN_GROUP_IDS_TO_IGNORE: set = {
    "group_mkza4cjr",  # Entradas. 2026
    "group_mkppvhyn",  # Entradas. 2025
    "group_mkpkwv5t",  # Canceladas
    "group_mkt9wqc",   # Recebimento 2025
    "group_mkt9rd82",  # Recebimento 2024
}

DESTINATIONS: Dict[str, Dict[str, Any]] = {
    "ENEVA": {
        "board_id": "18409900436",
        "board_name": "ENEVA - Faturamento",
        "group_id": "group_mkyapeyr",
        "ctt_keywords": ["ENEVA"],
    },
    "FS_BIO_CPT01": {
        "board_id": "18409900516",
        "board_name": "FS Bio E CPT01 - Faturamento",
        "group_id": "group_mkyapeyr",
        "ctt_keywords": ["FS BIOENERGIA"],
    },
    "SPTS": {
        "board_id": "18409899725",
        "board_name": "SPTS - Faturamento",
        "group_id": "group_mkyapeyr",
        "ctt_keywords": ["SPT"],
    },
    "ATP": {
        "board_id": "18409900555",
        "board_name": "ATP - Faturamento",
        "group_id": "group_mkyapeyr",
        "ctt_keywords": ["ATP", "DESPARAFINACAO"],
    },
    "FLUIDOS_MAR": {
        "board_id": "18409900625",
        "board_name": "Fluidos E Mar - Faturamento",
        "group_id": "group_mkyapeyr",
        "ctt_keywords": ["SERGIPE MAR", "FLUIDO", "EST. FLUIDOS"],
    },
}

DESTINATION_EXECUTION_ORDER = list(DESTINATIONS.keys())

CREATE_COLUMN_IDS = [
    "name",
    "dropdown_mkpd38hz",
    "dropdown_mkpdt8jr",
    "color_mkpe91rv",
    "color_mkpjvjks",
    "text_mkpjdte0",
    "text_mkpdq0b3",
    "date_mkpdkd3h",
    "date_mkpd7dcx",
    "date_mkpd4q77",
    "numeric_mkpda90d",
    "numeric_mkpkfjfs",
    "numeric_mkpk9f94",
    "numeric_mkpjkpjc",
    "text_mkpdjshw",
    "numeric_mkpjxb5",
    "numeric_mkpd2619",
    "numeric_mkpjb2t8",
    "numeric_mkq2y0xp",
    "color_mkybbvry",
    "text_mkppn0x3",
]

COMPLETENESS_COLS = [
    "numeric_mkpda90d",
    "numeric_mkpd2619",
    "date_mkpdkd3h",
    "date_mkpd7dcx",
    "date_mkpd4q77",
    "text_mkpdq0b3",
    "text_mkppn0x3",
]

COLUMN_ID_TO_LABEL: Dict[str, str] = {
    "name": "Documentos",
    "dropdown_mkpd38hz": "Prefeitura",
    "dropdown_mkpdt8jr": "Contrato",
    "color_mkpe91rv": "Tipo Faturamento",
    "color_mkpjvjks": "Cliente",
    "text_mkpjdte0": "RmNlFrs",
    "text_mkpdq0b3": "Numero Contrato",
    "date_mkpdkd3h": "Data Emissao",
    "date_mkpd7dcx": "Periodo Medicao Inicio",
    "date_mkpd4q77": "Periodo Medicao Fim",
    "numeric_mkpda90d": "Valor Bruto",
    "numeric_mkpkfjfs": "Iss Aliquota",
    "numeric_mkpk9f94": "Irrf Aliquota",
    "numeric_mkpjkpjc": "Valor Mao De Obra",
    "text_mkpdjshw": "Inss Aliquota",
    "numeric_mkpjxb5": "Retencao Contratual",
    "numeric_mkpd2619": "Valor Liquido Nf",
    "numeric_mkpjb2t8": "Total Impostos",
    "numeric_mkq2y0xp": "Outras Deducoes",
    "color_mkybbvry": "Status Cliente",
    "text_mkppn0x3": "Protocolo",
    "text_mm2ntbsn": "Id Origem",
}

SOURCE_TO_DEST_COLUMN_ID_MAP: Dict[str, str] = {
    "text_mkppn0x3": "text_mkyk3wgk",   # Protocolo
    "color_mkybbvry": "color_mkybq3bn",  # Status Cliente
}


def check_required_envs() -> None:
    missing = [
        name
        for name, value in [
            ("MONDAY_API_TOKEN", TOKEN_MONDAY),
            ("N8N_SUMMARY_WEBHOOK_URL", N8N_SUMMARY_WEBHOOK_URL),
        ]
        if not value
    ]

    if missing:
        missing_lines = "\n".join(f"  - {name}" for name in missing)
        raise RuntimeError(f"Variaveis obrigatorias ausentes:\n{missing_lines}")

    print(f"{LOG_PREFIX} [INFO] Configuracao carregada com sucesso")
    print(f"{LOG_PREFIX} [INFO] Monday URL: {API_URL}")
    print(f"{LOG_PREFIX} [INFO] Token: {_mask_token(TOKEN_MONDAY)}")
    print(
        f"{LOG_PREFIX} [INFO] n8n: webhook={_preview(N8N_SUMMARY_WEBHOOK_URL)} "
        f"| timeout={N8N_REQUEST_TIMEOUT}s"
    )
    print(
        f"{LOG_PREFIX} [INFO] Dry-runs => "
        f"create={CREATE_DRY_RUN} | "
        f"dup_delete={DELETE_DUPLICATE_DRY_RUN} | "
        f"wrong_board_delete={DELETE_WRONG_BOARD_DRY_RUN} | "
        f"no_origin_delete={DELETE_NO_ORIGIN_DRY_RUN} | "
        f"update_outras_ded={UPDATE_DRY_RUN}"
    )

if __name__ == "__main__":
    check_required_envs()