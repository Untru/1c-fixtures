import unittest
from unittest.mock import patch

from trial_catalog import BUILDS, cases, edited, publish, read_domains, select
from trial_model import check_inputs


class CatalogTests(unittest.TestCase):
    def test_standalone_edit_and_controls(self):
        field = "ExtPicture.Picture.loadTransparent"
        for build, edition in BUILDS.items():
            index, _ = read_domains(build)
            for extension in (False, True):
                trees = select(build, "resources", "picture-false", extension, [field + "=true"])
                self.assertEqual("base" in trees, extension)
                self.assertEqual(trees["prerequisite"],
                                 select(build, "resources", "picture-owner", extension)["source"])
                for name, value in [("source", "true"), ("control", "false")]:
                    self.assertIn(field + "=" + value, cases(trees[name], index, edition)[0])
                for fields in [["x=true"], [field + "=false"], [field + "=unknown"], [field + "=true"] * 2]:
                    with self.assertRaises(ValueError):
                        edited(trees["control"], fields, build)

    def test_reject_invalid_source_and_existing_destination(self):
        from pathlib import Path
        here = Path(__file__).resolve().parent
        with self.assertRaises(FileExistsError):
            publish(here, {"source": {"Configuration.xml": b""}})
        with self.assertRaises(ValueError):
            publish(here, {"source": {"Configuration.xml": b"", "../other": b""}})

    def test_detect_tampering(self):
        check_inputs()
        with patch("trial_model.Path.read_bytes", return_value=b"broken"):
            with self.assertRaisesRegex(ValueError, "input changed"):
                check_inputs()
        with patch("trial_model.projection", return_value=[["a", "b", "c", "k", [], []]] * 2):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                read_domains(next(iter(BUILDS)))
