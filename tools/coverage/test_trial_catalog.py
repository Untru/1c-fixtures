import unittest
from unittest.mock import patch

from trial_catalog import BUILDS, cases, edited, publish, read_domains, select
from trial_model import check_inputs


class CatalogTests(unittest.TestCase):
    def test_button_order_keeps_the_original_probes(self):
        from trial_catalog import prerequisite, trial_trees
        path = "CommonForms/CovProbe/Ext/Form.xml"
        command = b"\t\t\t<CommandName>0</CommandName>\r\n"
        for build, edition in BUILDS.items():
            index, _ = read_domains(build)
            for extension in (False, True):
                trees = dict(trial_trees(build, "buttons", extension))
                self.assertEqual(len(trees), 13 if edition == "2.21" else 12)
                self.assertEqual("Form.Button.showAsCard=true" in trees, edition == "2.21")
                probes = dict(trial_trees(build, "probes", extension))
                for i, (name, tree) in enumerate(trees.items(), 1):
                    if extension:
                        self.assertIn(f"<Version>1.14.0.{i}</Version>".encode(), tree["Configuration.xml"])
                    if name == "empty-Button":
                        self.assertEqual(tree[path], probes[name][path])
                        continue
                    self.assertEqual(prerequisite(name), "empty-Button")
                    prop, value = name.split("=")
                    self.assertIn(prop, cases(tree, index, edition)[0])
                    tag = prop.split(".")[-1]
                    tag = tag[0].upper() + tag[1:]
                    line = f"\t\t\t<{tag}>{value}</{tag}>\r\n".encode()
                    self.assertEqual(tree[path].count(command + line), 1)
                    self.assertEqual(tree[path].replace(line, b""), trees["empty-Button"][path])
                    self.assertEqual(tree[path].replace(command + line, line + command), probes[name][path])

    def test_layout_prerequisites_and_version(self):
        from trial_catalog import eligible, prerequisite, trial_trees
        path = "CommonForms/CovProbe/Ext/Form.xml"
        for build, edition in BUILDS.items():
            index, _ = read_domains(build)
            for extension in (False, True):
                trees = dict(trial_trees(build, "layout", extension))
                self.assertEqual(len(trees), 9 if edition == "2.21" else 5)
                for i, (key, tree) in enumerate(trees.items(), 1):
                    if extension:
                        self.assertIn(f"<Version>1.9.0.{i}</Version>".encode(), tree["Configuration.xml"])
                    if key.startswith("empty-"):
                        continue
                    parent = prerequisite(key)
                    self.assertIn(parent, trees)
                    results = {key: {"status": "exact"}, parent: {"status": "different"}}
                    self.assertFalse(eligible(key, results))
                    prop, value = key.split("=")
                    self.assertIn(prop, cases(tree, index, edition)[0])
                    tag = prop.split(".")[-1]
                    tag = tag[0].upper() + tag[1:]
                    line = f"\t\t\t<{tag}>{value}</{tag}>\r\n".encode()
                    self.assertEqual(tree[path].count(line), 1)
                    self.assertEqual(tree[path].replace(line, b""), trees[parent][path])
                if edition == "2.21":
                    button = trees["Form.Button.showAsCard=true"][path]
                    self.assertLess(button.index(b"<CommandName>"), button.index(b"<ShowAsCard>"))
                    radio = trees["Form.RadioButtonField.orientation=HorizontalIfPossible"][path]
                    self.assertIn(b"<RadioButtonType>Auto</RadioButtonType>", radio)
                else:
                    self.assertNotIn("empty-RadioButtonField", trees)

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
