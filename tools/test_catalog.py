"""Tests for tools/catalog.py. Run: python3 -I -m unittest discover -s tools -p "test_*.py" (from the content folder)."""
import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import catalog

CONTENT = Path(__file__).resolve().parent.parent


class CatalogValidation(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for name in ("manifest.json", "dhikrs.json", "routines.json"):
            shutil.copy(CONTENT / name, self.root / name)
        (self.root / "media").mkdir()

    def edit(self, name, change):
        path = self.root / name
        document = json.loads(path.read_text(encoding="utf-8"))
        change(document)
        path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")

    def problems(self):
        report, *_ = catalog.validate(self.root)
        return report.problems

    def assertRejected(self, fragment):
        problems = self.problems()
        self.assertTrue(any(fragment in problem for problem in problems), f"{fragment!r} not in {problems}")

    def test_shipped_content_is_valid_and_its_digests_are_current(self):
        self.assertEqual([], catalog.validate(CONTENT)[0].problems)
        self.assertEqual(0, catalog.main([]), "manifest digests are stale: run tools/catalog.py --write")

    def test_updated_at_must_be_a_utc_instant(self):
        for value in ("2026-12-01T00:00:00Z", "2026-12-01T00:00:00.5Z", "2026-12-01T00:00:00.123456789Z"):
            self.edit("manifest.json", lambda m, v=value: m.update(updatedAt=v))
            self.assertEqual([], [p for p in self.problems() if "updatedAt" in p], value)
        for value in ("2026-12-01T00:00:00+00:00", "2026-12-01T00:00:00+02:00", "2026-12-01", "yesterday", "2026-13-01T00:00:00Z", 5, None):
            self.edit("manifest.json", lambda m, v=value: m.update(updatedAt=v))
            self.assertRejected("updatedAt")

    def test_patterns_match_the_whole_value(self):
        self.edit("dhikrs.json", lambda d: d["items"][0].update(id="dhikr.subhanallah\n"))
        self.assertRejected("id must match")

    def test_category_limits(self):
        self.edit("manifest.json", lambda m: m.update(categories=m["categories"] + [
            {"id": f"extra{i}", "names": {"tr": "x"}} for i in range(catalog.MAX_CATEGORIES)
        ]))
        self.assertRejected("at most 64")

    def test_category_name_length_and_blank_names(self):
        self.edit("manifest.json", lambda m: m["categories"][0].update(names={"tr": "x" * (catalog.MAX_CATEGORY_NAME + 1)}))
        self.assertRejected("non-blank names")
        self.edit("manifest.json", lambda m: m["categories"][0].update(names={"tr": "  "}))
        self.assertRejected("non-blank names")

    def test_routine_rules(self):
        def break_routines(document):
            # Target the intended fixtures by stable ID, independent of catalog size and order.
            by_id = {item["id"]: item for item in document["items"]}
            first = by_id["routine.namaz-sonrasi-tesbihat"]
            second = by_id["routine.gunluk-istigfar-salavat"]
            first["steps"][0]["dhikrId"] = "dhikr.yok"
            second["steps"][0]["targetCount"] = None
            del second["steps"][2]["targetCount"]
        self.edit("routines.json", break_routines)
        self.assertRejected("unknown dhikr 'dhikr.yok'")
        self.assertRejected("unlimited but not the last step")
        self.assertRejected("needs targetCount")

    def test_step_with_a_non_text_dhikr_reference_is_reported_not_a_crash(self):
        self.edit("routines.json", lambda d: d["items"][0]["steps"][0].update(dhikrId=["x"]))
        self.assertRejected("unknown dhikr")

    def test_structure_errors_do_not_crash(self):
        self.edit("dhikrs.json", lambda d: d.update(items=[1]))
        self.assertRejected("must be a JSON object")
        (self.root / "routines.json").write_text("[]", encoding="utf-8")
        self.assertRejected("must each be a JSON object")

    def test_unknown_category_and_duplicate_ids(self):
        def change(document):
            document["items"][0]["category"] = "yok"
            document["items"][1]["id"] = document["items"][0]["id"]
        self.edit("dhikrs.json", change)
        self.assertRejected("unknown category")
        self.assertRejected("duplicate id")

    def test_main_reports_stale_digests_and_write_fixes_them(self):
        self.edit("dhikrs.json", lambda d: d["items"][0].update(name="Başka ad"))
        module_root = catalog.ROOT
        catalog.ROOT = self.root
        try:
            self.assertEqual(1, catalog.main([]))
            self.assertEqual(0, catalog.main(["--write"]))
            self.assertEqual(0, catalog.main([]))
        finally:
            catalog.ROOT = module_root


if __name__ == "__main__":
    unittest.main()
