"""Modelo de datos y carga del catálogo (CSV)."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

DAYS = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado"]
DAY_SHORT = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]
DAY_CODES = {"L": 0, "A": 1, "M": 2, "J": 3, "V": 4, "S": 5}  # MV: Mié/Vie, AJ: Mar/Jue
FIRST_HOUR, LAST_HOUR = 8, 17  # filas 08:00 ... 17:00

Slot = tuple[int, int]  # (indice_dia, hora)

DEFAULT_CSV = Path(__file__).with_name("PA_PRIMAVERA_2027_CU2_ICC.csv")


@dataclass(frozen=True)
class Section:
    nrc: str
    clave: str
    materia: str
    seccion: str
    profesor: str
    blocks: tuple[tuple[int, int, int], ...]  # (dia, hora_inicio, hora_fin_exclusiva)

    @property
    def slots(self) -> frozenset[Slot]:
        return frozenset((d, h) for d, a, b in self.blocks for h in range(a, b))

    @property
    def hours(self) -> int:
        return len(self.slots)

    def describe(self) -> str:
        """Texto corto: 'Lun 10:00-11:00 · Mié 10:00-12:00'."""
        return " · ".join(
            f"{DAY_SHORT[d]} {a:02d}:00-{b:02d}:00" for d, a, b in self.blocks
        )


def _parse_range(text: str) -> tuple[int, int]:
    ini, fin = text.strip().split("-")
    h_ini = int(ini.split(":")[0])
    h_fin = int(fin.split(":")[0]) + 1  # 11:59 -> termina al inicio de la hora 12
    return h_ini, h_fin


def _parse_horario_original(text: str) -> list[tuple[int, int, int]]:
    """Interpreta cadenas como 'L 10:00-10:59 | MV 10:00-11:59' o 'AJ 10:00-11:59'."""
    blocks: list[tuple[int, int, int]] = []
    for part in filter(None, (p.strip() for p in text.split("|"))):
        codes, rng = part.split(None, 1)
        a, b = _parse_range(rng)
        for ch in codes.upper():
            if ch not in DAY_CODES:
                raise ValueError(f"Código de día desconocido: {ch!r} en {text!r}")
            blocks.append((DAY_CODES[ch], a, b))
    blocks.sort()
    return blocks


def load_catalog(path: str | Path = DEFAULT_CSV) -> list[Section]:
    sections: list[Section] = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            horario_orig = (row.get("Horario_Original") or "").strip()
            if horario_orig:
                blocks = _parse_horario_original(horario_orig)
            else:
                blocks = []
                for i, day in enumerate(DAYS):
                    for rng in filter(None, (r.strip() for r in row[day].split("|"))):
                        a, b = _parse_range(rng)
                        blocks.append((i, a, b))
            sections.append(
                Section(
                    nrc=row["NRC"].strip(),
                    clave=row["Clave"].strip(),
                    materia=row["Materia"].strip(),
                    seccion=row["Seccion"].strip(),
                    profesor=row["Profesor"].strip(),
                    blocks=tuple(blocks),
                )
            )
    return sections


CATALOG: list[Section] = load_catalog()
BY_NRC: dict[str, Section] = {s.nrc: s for s in CATALOG}
CATALOG_KEYS: list[str] = sorted({s.clave for s in CATALOG})
