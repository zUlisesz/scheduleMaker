"""Lee un PDF de programación académica (tabla NRC/Clave/Materia/Secc/Dias/Hora/Profesor)
y lo convierte en secciones del modelo. Una fila del PDF = un bloque horario; las filas
con el mismo NRC se agrupan en una sola sección."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from model import Section, parse_blocks

COLUMNS = {
    "nrc": "nrc", "clave": "clave", "materia": "materia", "secc": "seccion",
    "seccion": "seccion", "dias": "dias", "dia": "dias", "hora": "hora",
    "horario": "hora", "profesor": "profesor",
}
REQUIRED = {"nrc", "clave", "materia", "seccion", "dias", "hora", "profesor"}


class PdfImportError(ValueError):
    """El PDF no se pudo leer o no contiene la tabla esperada."""


@dataclass
class ParseResult:
    sections: list[Section]
    warnings: list[str] = field(default_factory=list)
    suggested_name: str = ""


def _clean(cell) -> str:
    return " ".join((cell or "").split())


def _header_map(row) -> dict[int, str] | None:
    found = {i: COLUMNS[k] for i, c in enumerate(row) if (k := _clean(c).lower().rstrip(".")) in COLUMNS}
    return found if REQUIRED <= set(found.values()) else None


def _section_code(text: str) -> str:
    # El PDF (exportado de Excel) escribe la sección con letra O: «OO6», «O1O»
    text = text.strip()
    return text.upper().replace("O", "0") if re.fullmatch(r"[O0-9]+", text, re.I) else text


def _suggest_name(doc: pymupdf.Document, path: Path) -> str:
    """Intenta «CU2 PLAN 2024» del encabezado; si no, el nombre del archivo."""
    for t in doc[0].find_tables().tables:
        head = t.extract()[0][-1] if t.extract() else None
        if head and _clean(head):
            return _clean(head)
    return path.stem.replace("_", " ")


def parse_pdf(path: str | Path) -> ParseResult:
    path = Path(path)
    try:
        doc = pymupdf.open(str(path))
    except Exception as e:  # archivo corrupto, no es PDF…
        raise PdfImportError(f"No se pudo abrir el PDF: {e}") from None

    with doc:
        columns: dict[int, str] | None = None
        groups: dict[str, dict] = {}
        warnings: list[str] = []
        for page_no, page in enumerate(doc, 1):
            for table in page.find_tables().tables:
                for row in table.extract():
                    if (m := _header_map(row)) is not None:
                        columns = m  # fila de encabezados de columnas
                        continue
                    if columns is None or not row or not _clean(row[0]).isdigit():
                        continue  # títulos repetidos en cada página
                    r = {name: _clean(row[i]) if i < len(row) else "" for i, name in columns.items()}
                    g = groups.setdefault(r["nrc"], {**r, "blocks": [], "bad": False})
                    try:
                        g["blocks"] += parse_blocks(r["dias"], r["hora"])
                    except ValueError as e:
                        g["bad"] = True
                        warnings.append(f"NRC {r['nrc']} (pág. {page_no}): {e}")
        if columns is None:
            raise PdfImportError("No se encontró la tabla NRC / Clave / Materia / Secc / Dias / Hora / Profesor.")

        sections = []
        for nrc, g in groups.items():
            if g["bad"] or not g["blocks"] or not g["clave"] or not g["materia"]:
                if not g["bad"]:
                    warnings.append(f"NRC {nrc}: datos incompletos, se omitió.")
                continue
            sections.append(Section(
                nrc=nrc, clave=g["clave"], materia=g["materia"], seccion=_section_code(g["seccion"]),
                profesor=g["profesor"], blocks=tuple(sorted(set(g["blocks"]))),
            ))
        if not sections:
            raise PdfImportError("El PDF no contiene secciones válidas.")
        return ParseResult(sections, warnings, _suggest_name(doc, path))
