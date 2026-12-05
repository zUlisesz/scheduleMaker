"""Reglas de negocio puras"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from model import Section, Slot

OK, DUPLICATE_NRC, DUPLICATE_SUBJECT, OVERLAP = "ok", "duplicate_nrc", "duplicate_subject", "overlap"


@dataclass(frozen=True)
class Check:
    status: str
    conflict: Section | None = None
    cells: frozenset[Slot] = frozenset()

    @property
    def ok(self) -> bool:
        return self.status == OK


def can_add(selected: list[Section], section: Section) -> Check:
    for s in selected:
        if s.nrc == section.nrc:
            return Check(DUPLICATE_NRC, s)
    for s in selected:
        if s.clave == section.clave:
            return Check(DUPLICATE_SUBJECT, s)
    for s in selected:
        common = s.slots & section.slots
        if common:
            return Check(OVERLAP, s, frozenset(common))
    return Check(OK)


def add(selected: list[Section], section: Section) -> list[Section]:
    if not can_add(selected, section).ok:
        return selected
    return [*selected, section]


def remove(selected: list[Section], nrc: str) -> list[Section]:
    return [s for s in selected if s.nrc != nrc]


def replace_subject(selected: list[Section], section: Section) -> tuple[list[Section], Check]:
    """Cambia la sección de una materia ya elegida. Si la nueva choca con
    otra materia, no cambia nada y devuelve el choque."""
    rest = [s for s in selected if s.clave != section.clave]
    chk = can_add(rest, section)
    if not chk.ok:
        return selected, chk
    return [*rest, section], chk


def occupancy(selected: list[Section]) -> dict[Slot, Section]:
    return {slot: s for s in selected for slot in s.slots}


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip()


def search(catalog: list[Section], query: str) -> list[Section]:
    q = normalize(query)
    if not q:
        return list(catalog)
    terms = q.split()
    scored: list[tuple[int, int, Section]] = []
    for i, s in enumerate(catalog):
        materia = normalize(s.materia)
        hay = " ".join([materia, normalize(s.clave), normalize(s.profesor), s.nrc, s.seccion])
        if not all(t in hay for t in terms):
            continue
        if s.nrc.startswith(q):
            score = 0
        elif materia.startswith(q):
            score = 1
        elif q in materia:
            score = 2
        else:
            score = 3
        scored.append((score, i, s))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [s for _, _, s in scored]
