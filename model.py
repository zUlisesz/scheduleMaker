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
    """'10:00-11:59' o '1000-1159' -> (10, 12); la hora final es exclusiva."""
    ini, fin = text.strip().split("-")
    return _hour(ini), _hour(fin) + 1  # 11:59 -> termina al inicio de la hora 12


def _hour(text: str) -> int:
    text = text.strip()
    return int(text.split(":")[0]) if ":" in text else int(text[:-2] or 0)


def parse_blocks(day_codes: str, rng: str) -> list[tuple[int, int, int]]:
    """Códigos de día ('L', 'MV', 'AJ') + rango horario -> bloques (día, ini, fin)."""
    a, b = _parse_range(rng)
    if not 0 <= a < b <= 24:
        raise ValueError(f"Rango horario inválido: {rng!r}")
    blocks = []
    for ch in day_codes.strip().upper():
        if ch not in DAY_CODES:
            raise ValueError(f"Código de día desconocido: {ch!r} en {day_codes!r}")
        blocks.append((DAY_CODES[ch], a, b))
    return blocks


def _parse_horario_original(text: str) -> list[tuple[int, int, int]]:
    """Interpreta cadenas como 'L 10:00-10:59 | MV 10:00-11:59' o 'AJ 10:00-11:59'."""
    blocks: list[tuple[int, int, int]] = []
    for part in filter(None, (p.strip() for p in text.split("|"))):
        codes, rng = part.split(None, 1)
        blocks += parse_blocks(codes, rng)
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


@dataclass(frozen=True)
class Catalog:
    """Conjunto de secciones disponibles (unión de todos los catálogos importados)."""

    sections: tuple[Section, ...] = ()

    @property
    def by_nrc(self) -> dict[str, Section]:
        return {s.nrc: s for s in self.sections}

    @property
    def keys(self) -> list[str]:
        return sorted({s.clave for s in self.sections})

    @property
    def hours_range(self) -> tuple[int, int]:
        """(primera hora, última hora) de la cuadrícula; mínimo 08:00-17:00."""
        first = min([FIRST_HOUR] + [a for s in self.sections for _, a, _ in s.blocks])
        last = max([LAST_HOUR] + [b - 1 for s in self.sections for _, _, b in s.blocks])
        return first, last

    @classmethod
    def from_sections(cls, sections) -> "Catalog":
        return cls(tuple(sections))
