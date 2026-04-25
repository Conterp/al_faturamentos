from __future__ import annotations

import unicodedata
from typing import Any, Optional

import numpy as np


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    text = " ".join(text.split())
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return text.upper()


def normalize_id(value: Any) -> str:
    return normalize_text(value).replace(" ", "")


def as_decimal(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (float, int, np.integer, np.floating)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    text = text.replace(".", "").replace(",", ".") if "," in text else text
    try:
        return float(text)
    except ValueError:
        return None


def get_dest_key_by_contrato(contrato: str, destinations: dict) -> Optional[str]:
    contrato_norm = normalize_text(contrato)
    if not contrato_norm:
        return None
    for dest_key, cfg in destinations.items():
        for kw in cfg["ctt_keywords"]:
            if normalize_text(kw) in contrato_norm:
                return dest_key
    return None
