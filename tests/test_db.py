import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import MAX_NAME, Store


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.s = Store(":memory:")

    def test_create_list_sorted(self):
        self.s.create("beta")
        self.s.create("Alfa")
        self.assertEqual([n for _, n in self.s.list_schedules()], ["Alfa", "beta"])

    def test_name_is_trimmed_and_collapsed(self):
        i = self.s.create("  Semestre   A ")
        self.assertEqual(self.s.list_schedules(), [(i, "Semestre A")])

    def test_duplicate_case_insensitive(self):
        self.s.create("Horario 1")
        with self.assertRaises(ValueError):
            self.s.create("HORARIO 1")

    def test_invalid_names(self):
        for bad in ("", "   ", "x" * (MAX_NAME + 1)):
            with self.assertRaises(ValueError):
                self.s.create(bad)
        self.s.create("x" * MAX_NAME)

    def test_rename_and_conflict(self):
        a = self.s.create("A")
        self.s.create("B")
        self.s.rename(a, "C")
        self.assertIn("C", [n for _, n in self.s.list_schedules()])
        with self.assertRaises(ValueError):
            self.s.rename(a, "b")
        self.s.rename(a, "c")  # mismo horario, solo cambia mayúsculas

    def test_save_load_roundtrip_and_isolation(self):
        a, b = self.s.create("A"), self.s.create("B")
        self.s.save_nrcs(a, ["3", "1", "2"])
        self.s.save_nrcs(b, ["9"])
        self.assertEqual(self.s.load_nrcs(a), ["3", "1", "2"])
        self.assertEqual(self.s.load_nrcs(b), ["9"])
        self.s.save_nrcs(a, ["1"])
        self.assertEqual(self.s.load_nrcs(a), ["1"])
        self.assertEqual(self.s.load_nrcs(b), ["9"])

    def test_save_dedupes(self):
        a = self.s.create("A")
        self.s.save_nrcs(a, ["1", "1", "2"])
        self.assertEqual(self.s.load_nrcs(a), ["1", "2"])

    def test_delete_cascades(self):
        a = self.s.create("A")
        self.s.save_nrcs(a, ["1"])
        self.s.delete(a)
        self.assertEqual(self.s.list_schedules(), [])
        left = self.s._db.execute("SELECT COUNT(*) FROM schedule_sections").fetchone()[0]
        self.assertEqual(left, 0)

    def test_settings(self):
        self.assertIsNone(self.s.get_setting("dark"))
        self.assertEqual(self.s.get_setting("dark", "0"), "0")
        self.s.set_setting("dark", "1")
        self.s.set_setting("dark", "0")
        self.assertEqual(self.s.get_setting("dark"), "0")

    def test_persists_on_disk(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.db")
            s1 = Store(p)
            i = s1.create("Disco")
            s1.save_nrcs(i, ["5"])
            s1.close()
            s2 = Store(p)
            self.assertEqual(s2.list_schedules(), [(i, "Disco")])
            self.assertEqual(s2.load_nrcs(i), ["5"])
            s2.close()


if __name__ == "__main__":
    unittest.main()
