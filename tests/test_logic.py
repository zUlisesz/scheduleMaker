import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import logic
from model import Section, load_catalog


def sec(nrc, clave, blocks):
    return Section(nrc, clave, f"Mat {clave}", "001", "PROF", tuple(blocks))


class CatalogTest(unittest.TestCase):
    def test_load(self):
        cat = load_catalog()
        self.assertEqual(len(cat), 148)
        self.assertEqual(len({s.clave for s in cat}), 33)
        s = next(s for s in cat if s.nrc == "54149")
        # Mié/Jue 10-12, Sáb 11-12
        self.assertEqual(s.slots, {(2, 10), (2, 11), (3, 10), (3, 11), (5, 11)})
        self.assertEqual(s.hours, 5)


class RulesTest(unittest.TestCase):
    def test_overlap_partial(self):
        a = sec("1", "A", [(0, 10, 12)])
        b = sec("2", "B", [(0, 11, 13)])
        chk = logic.can_add([a], b)
        self.assertEqual(chk.status, logic.OVERLAP)
        self.assertEqual(chk.conflict, a)
        self.assertEqual(chk.cells, {(0, 11)})

    def test_adjacent_ok(self):
        a = sec("1", "A", [(0, 10, 12)])
        self.assertTrue(logic.can_add([a], sec("2", "B", [(0, 12, 13)])).ok)

    def test_other_day_ok(self):
        a = sec("1", "A", [(0, 10, 12)])
        self.assertTrue(logic.can_add([a], sec("2", "B", [(1, 10, 12)])).ok)

    def test_duplicate_subject(self):
        a = sec("1", "A", [(0, 10, 12)])
        chk = logic.can_add([a], sec("2", "A", [(1, 8, 9)]))
        self.assertEqual(chk.status, logic.DUPLICATE_SUBJECT)

    def test_duplicate_nrc(self):
        a = sec("1", "A", [(0, 10, 12)])
        self.assertEqual(logic.can_add([a], a).status, logic.DUPLICATE_NRC)

    def test_add_rejected_keeps_list(self):
        a = sec("1", "A", [(0, 10, 12)])
        self.assertEqual(logic.add([a], sec("2", "A", [(1, 8, 9)])), [a])

    def test_remove_frees_cells(self):
        a = sec("1", "A", [(0, 10, 12)])
        sel = logic.remove([a], "1")
        self.assertEqual(logic.occupancy(sel), {})
        self.assertTrue(logic.can_add(sel, sec("2", "B", [(0, 10, 12)])).ok)

    def test_replace_subject(self):
        a = sec("1", "A", [(0, 10, 12)])
        b = sec("2", "B", [(1, 10, 12)])
        a2 = sec("3", "A", [(0, 8, 10)])
        sel, chk = logic.replace_subject([a, b], a2)
        self.assertTrue(chk.ok)
        self.assertEqual({s.nrc for s in sel}, {"2", "3"})

    def test_replace_subject_conflict_noop(self):
        a = sec("1", "A", [(0, 10, 12)])
        b = sec("2", "B", [(1, 10, 12)])
        a2 = sec("3", "A", [(1, 11, 12)])
        sel, chk = logic.replace_subject([a, b], a2)
        self.assertEqual(chk.status, logic.OVERLAP)
        self.assertEqual(sel, [a, b])


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.cat = load_catalog()

    def test_accents_case(self):
        r = logic.search(self.cat, "ÁLGEBRA")
        self.assertTrue(r and all("algebra" in logic.normalize(s.materia) for s in r))

    def test_nrc(self):
        self.assertEqual([s.nrc for s in logic.search(self.cat, "54149")], ["54149"])

    def test_empty_returns_all(self):
        self.assertEqual(len(logic.search(self.cat, "  ")), 148)

    def test_no_match(self):
        self.assertEqual(logic.search(self.cat, "zzzzqqq"), [])


if __name__ == "__main__":
    unittest.main()
