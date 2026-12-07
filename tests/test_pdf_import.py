import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pymupdf

from db import Store
from model import DEFAULT_CSV, Catalog, Section, load_catalog
from pdf_import import PdfImportError, parse_pdf

SAMPLE = ROOT / "PA_PRIMAVERA_2027_CU2_ICC.PDF"
HEADER = ["NRC", "Clave", "Materia", "Secc", "Dias", "Hora", "Profesor"]


def make_pdf(path, rows, header=HEADER):
    """PDF sintético con una tabla con líneas (lo que find_tables reconoce)."""
    doc = pymupdf.open()
    page = doc.new_page()
    widths = [45, 55, 150, 35, 35, 65, 140]
    y = 50
    for row in ([header] if header else []) + rows:
        x = 30
        for w, text in zip(widths, row):
            rect = pymupdf.Rect(x, y, x + w, y + 20)
            page.draw_rect(rect, color=(0, 0, 0), width=0.5)
            page.insert_text((x + 2, y + 14), text, fontsize=8)
            x += w
        y += 20
    doc.save(str(path))
    doc.close()


class SamplePdfTest(unittest.TestCase):
    def test_pdf_matches_csv(self):
        """El PDF de ejemplo debe producir exactamente lo mismo que el CSV."""
        res = parse_pdf(SAMPLE)
        self.assertEqual(res.warnings, [])
        self.assertEqual(res.suggested_name, "CU2 PLAN 2024")
        csv = {s.nrc: s for s in load_catalog(DEFAULT_CSV)}
        pdf = {s.nrc: s for s in res.sections}
        self.assertEqual(len(pdf), 148)
        self.assertEqual(pdf, csv)

    def test_section_letter_o_is_zero(self):
        by = {s.nrc: s for s in parse_pdf(SAMPLE).sections}
        self.assertEqual(by["54149"].seccion, "006")


class SyntheticPdfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def pdf(self, rows, name="x.pdf", **kw):
        p = os.path.join(self.tmp.name, name)
        make_pdf(p, rows, **kw)
        return p

    def test_groups_rows_by_nrc(self):
        p = self.pdf([
            ["90001", "OPT 001", "Optativa Uno", "OO1", "L", "1000-1059", "PEREZ - LOPEZ ANA"],
            ["90001", "OPT 001", "Optativa Uno", "OO1", "MV", "1000-1159", "PEREZ - LOPEZ ANA"],
        ])
        (s,) = parse_pdf(p).sections
        self.assertEqual(s.blocks, ((0, 10, 11), (2, 10, 12), (4, 10, 12)))
        self.assertEqual(s.seccion, "001")

    def test_bad_row_warns_but_does_not_abort(self):
        p = self.pdf([
            ["90001", "OPT 001", "Optativa Uno", "001", "L", "1000-1059", "A B"],
            ["90002", "OPT 002", "Optativa Dos", "001", "XZ", "1000-1059", "C D"],
        ])
        res = parse_pdf(p)
        self.assertEqual([s.nrc for s in res.sections], ["90001"])
        self.assertEqual(len(res.warnings), 1)
        self.assertIn("90002", res.warnings[0])

    def test_no_table_raises(self):
        p = os.path.join(self.tmp.name, "empty.pdf")
        doc = pymupdf.open()
        doc.new_page().insert_text((50, 50), "hola")
        doc.save(p)
        with self.assertRaises(PdfImportError):
            parse_pdf(p)

    def test_not_a_pdf_raises(self):
        p = os.path.join(self.tmp.name, "n.pdf")
        Path(p).write_text("no soy pdf")
        with self.assertRaises(PdfImportError):
            parse_pdf(p)

    def test_add_two_catalogs_and_replace(self):
        store = Store(":memory:")
        base = parse_pdf(SAMPLE).sections
        r1 = store.add_catalog("Base", "pdf", base)
        self.assertEqual((r1.new, r1.updated, r1.unchanged), (148, 0, 0))
        again = store.add_catalog("Otra vez", "pdf", base)
        self.assertEqual((again.new, again.updated, again.unchanged), (0, 0, 148))

        opt = self.pdf([
            ["90001", "OPT 001", "Optativa Uno", "001", "L", "1000-1059", "A B"],
            ["54149", "FCCA 001", "Fundamentos de Matematicas", "OO6", "S", "0900-0959", "NUEVO PROF"],
        ])
        r2 = store.add_catalog("Optativas", "pdf", parse_pdf(opt).sections)
        self.assertEqual((r2.new, r2.updated), (1, 1))
        merged = {s.nrc: s for s in store.load_sections()}
        self.assertEqual(len(merged), 149)
        self.assertEqual(merged["54149"].profesor, "NUEVO PROF")  # el nuevo reemplaza
        self.assertIn("OPT 001", Catalog.from_sections(merged.values()).keys)

        store.delete_catalog(r2.catalog_id)
        back = {s.nrc: s for s in store.load_sections()}
        self.assertNotIn("90001", back)
        self.assertEqual(back["54149"].profesor, "GARCIA - TAMAYO ROSA")


if __name__ == "__main__":
    unittest.main()
