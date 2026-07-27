"""KSE-100 constituent symbols to track.

Paste your KSE-100 ticker list here. One entry per symbol, exactly as PSX
displays it on the trading board (case-sensitive, e.g. "OGDC", "LUCK", "HBL").

You can also load this from a CSV/JSON file instead of hardcoding it -- see
`load_from_csv()` below for an example if your list is large.
"""

from __future__ import annotations

import csv
from pathlib import Path

# --- Fill this in with your KSE-100 list --------------------------------
KSE100_SYMBOLS: list[str] = [
    "CNERGY", "TSBL", "TPLP", "PRL", "FNEL", "TPL", "WTL", "BOP", "KEL", "UNITY",
    "MLCF", "LOTCHEM", "UNIC", "PACE", "SSGC", "DCL", "HASCOLNC", "SGPL", "GGL", "PIBTL",
    "PAEL", "WASL", "FCCL", "PIAHCLA", "KOSM", "THCCL", "TPLRF1", "EPCLPS", "DFSM", "PSX",
    "SLM", "DGKC", "NRL", "GCIL", "BGL", "AKBL", "OBOY", "NPL", "TELE", "OGDC",
    "WAVESAPP", "PPL", "BLUEX", "SPSL", "PTC", "NML", "NCPL", "QTECH", "LSECL", "SNGP",
    "YOUW", "AGHA", "ATRL", "BECO", "FPJM", "ASL", "SYS", "PSO", "AIRLINK", "PAKRI",
    "PASLNC", "UBL", "ENGROH", "POWER", "TOMCL", "SEARL", "HUBC", "LUCK", "HUMNL", "EPCL",
    "FFL", "FCSC", "FATIMA", "ITANZXB", "BAFL", "FABL", "GTYR", "AHCL", "NBP", "GGGL",
    "ITTEFAQ", "BNL", "TRG", "MZNPETF", "ICIBL", "HBL", "SPEL", "ASCNC", "MUGHAL", "SYM",
    "STL", "SNBL", "PIOC", "JSMFETF", "CEPB", "SLGL", "LOADS", "BIFO", "TREET", "TBL",
]
# --------------------------------------------------------------------------


def load_from_csv(path: str | Path) -> list[str]:
    """Optional helper: load symbols from a one-column CSV file instead.

    Usage:
        KSE100_SYMBOLS = load_from_csv("app/kse100_symbols.csv")
    """
    p = Path(path)
    with p.open(newline="") as f:
        reader = csv.reader(f)
        return [row[0].strip() for row in reader if row and row[0].strip()]


def get_symbols() -> list[str]:
    if not KSE100_SYMBOLS:
        raise ValueError(
            "KSE100_SYMBOLS is empty. Paste your KSE-100 ticker list into "
            "app/symbols.py (or point load_from_csv() at a CSV file) before "
            "starting the tracker."
        )
    return KSE100_SYMBOLS
