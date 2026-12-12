import unittest
from xml.etree import ElementTree as ET

import model_trials as trials


class ModelTrials(unittest.TestCase):
    def test_binding_changes_only_the_data_path(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            trees = dict(trials.binding_controls(build))
            self.assertEqual(len(trees), 14)
            path = "CommonForms/CovProbe/Ext/Form.xml"
            for name, tree in trees.items():
                if not name.startswith("binding-"):
                    continue
                form = ET.fromstring(tree[path])
                self.assertEqual(form.find(".//{*}Attribute").get("name"), form.findtext(".//{*}DataPath"))
                original = trees[name.replace("binding-", "attribute-")]
                self.assertEqual(tree[path].replace(b"\t\t\t<DataPath>FieldValue</DataPath>\r\n", b""), original[path])

    def test_button_order_and_check_box_default(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            path = "CommonForms/CovProbe/Ext/Form.xml"
            button = trials.form_probe(build, "Button", "Shape", "Oval")[path]
            self.assertLess(button.index(b"<CommandName>"), button.index(b"<Shape>"))
            check = trials.form_probe(build, "CheckBoxField")[path]
            self.assertEqual(b"<CheckBoxType>Auto" in check, build == "8.3.27.2214")
            three = trials.form_probe(build, "CheckBoxField", "ThreeState", "true")[path]
            self.assertNotIn(b"<CheckBoxType>", three)

    def test_sheet_variants_refuse_missing_structure(self):
        with self.assertRaisesRegex(ValueError, "spreadsheet anchor missing"):
            next(trials.sheet_variants(b"", b"<document/>", b""))

    def test_byte_splice_is_scoped(self):
        raw = b'\xef\xbb\xbf<x xmlns="urn:x">\r\n<a>Off</a><a>Off</a><a/>\r\n</x>'
        result = trials.splice(raw, {2: "On", 3: "A&B"})
        self.assertEqual(result, raw.replace(b"<a>Off</a><a/>", b"<a>On</a><a>A&amp;B</a>"))
        with self.assertRaises(ValueError):
            trials.splice(raw, {0: "Bad"})
        with self.assertRaises(ValueError):
            trials.splice(raw, {4: "Bad"})

    def test_controls_and_shapes(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            trees = dict(trials.controls(build))
            self.assertIn("minimal-InformationRegister", trees)
            self.assertIn("child-Document-Attribute", trees)
            self.assertIn("child-Report-TabularSection", trees)
            self.assertIn("child-AccountingRegister-Dimension", trees)
            for name, tree in trees.items():
                with self.subTest(name=name):
                    self.assertIn("Configuration.xml", tree)
                    for path, data in tree.items():
                        if path.endswith(".xml"):
                            ET.fromstring(data)
                    self.assertFalse(any(".." in path.split("/") for path in tree))

    def test_extension_order_and_version(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            versions = set()
            for name, tree in trials.extension_controls(build):
                root = ET.fromstring(tree["Configuration.xml"])[0]
                version = root.findtext("{*}Properties/{*}Version")
                self.assertTrue(version.startswith("1.3.0."))
                self.assertNotIn(version, versions)
                versions.add(version)
                if name == "minimal-Subsystem":
                    self.assertEqual([n.tag.split("}")[-1] for n in root.find("{*}ChildObjects")],
                                     ["Subsystem", "Role"])
                self.assertFalse(any(path.startswith("Languages/") for path in tree))
            self.assertGreater(len(versions), 60)
            sample = [("single", next(trials.typed_controls(build))[1])]
            for series in range(4, 8):
                name, tree = next(trials.extension_controls(build, sample, series))
                self.assertEqual(name, "single")
                expected = "1.7.1.1" if series == 7 else f"1.{series}.0.1"
                self.assertIn(f"<Version>{expected}</Version>".encode(), tree["Configuration.xml"])

    def test_form_batches_preserve_coverage(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            found = set()
            expected = set()
            for folder in (trials.ROOT / build).glob("corpus-*/native"):
                if (folder / "Configuration.xml").is_file() and len(list(folder.rglob("*"))) > 270:
                    expected.update((folder.parent.name, p.relative_to(folder).as_posix(), p.read_bytes())
                                    for p in folder.rglob("Form.xml"))
            for name, tree in trials.form_controls(build):
                for path, data in tree.items():
                    if path.endswith("/Ext/Form.xml"):
                        item = (name.rsplit("-", 1)[0], path, data)
                        self.assertNotIn(item, found)
                        found.add(item)
            self.assertTrue(expected)
            self.assertEqual(found, expected)

    def test_fill_value_matches_its_own_type(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            checked = set()
            for name, tree in trials.typed_controls(build):
                if not name.startswith("typed-"):
                    continue
                for key, xml in tree.items():
                    if not key.endswith(".xml"):
                        continue
                    for prop in ET.fromstring(xml).iter(trials.MD + "Properties"):
                        value = prop.find(trials.MD + "FillValue")
                        if value is None:
                            continue
                        kind = value.get("{http://www.w3.org/2001/XMLSchema-instance}type")
                        if kind and kind.startswith("xs:"):
                            checked.add(kind)
                            self.assertEqual(kind, prop.findtext("{*}Type/{*}Type"), (build, name, key))
            self.assertTrue({"xs:decimal", "xs:string", "xs:dateTime"} <= checked)

    def test_typed_and_form_inputs(self):
        trees = dict(trials.typed_controls("8.3.27.2214"))
        for scalar in ("decimal", "dateTime"):
            body = trees["typed-child-Document-Attribute-" + scalar]["Documents/CovTemplate.xml"]
            self.assertIn(f"<v8:Type>xs:{scalar}</v8:Type>".encode(), body)
        table = trials.form_probe("8.5.1.1150", "Table", "ReadOnly", "true")
        root = ET.fromstring(table["CommonForms/CovProbe/Ext/Form.xml"])
        self.assertEqual(root.findtext(".//{*}Table/{*}ReadOnly"), "true")
        self.assertEqual(len(root.findall(".//{*}AdditionSource")), 3)
        with self.assertRaises(ValueError):
            trials.form_probe("8.5.1.1150", "Table/>")
