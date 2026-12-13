"""Structural checks on candidate inputs. No platform or converter needed."""
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import extension_transitions as pairs


def parse(root, name):
    return ET.parse(root / name).getroot()


class Transitions(unittest.TestCase):
    def test_editions_and_trees(self):
        for platform, edition in pairs.BUILDS.items():
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as scratch:
                root = Path(scratch) / "pairs"
                pairs.generate(platform, root)
                with self.assertRaises(FileExistsError):
                    pairs.generate(platform, root)
                register = "InformationRegisters/Cov_Delivery.xml"
                self.assertFalse((root / "before" / register).exists())
                for key, indexing in pairs.INDEX_MODES.items():
                    tree = root / key
                    xml = parse(tree, register)
                    fields = xml.findall(".//{*}Dimension/{*}Properties")
                    self.assertEqual(len(fields), 7)
                    self.assertEqual(len(xml.findall(".//{*}Resource")), 9)
                    self.assertEqual([f.findtext("{*}Indexing") for f in fields],
                                     ["DontIndex"] * 3 + [indexing] + ["DontIndex"] * 3)
                    self.assertEqual(fields[3].findtext(".//{*}Length"), "30")
                    self.assertEqual(xml.get("version"), edition)
                versions = {}
                identity = set()
                for key in ("before", "report", *pairs.INDEX_MODES):
                    tree = root / key
                    conf = parse(tree, "Configuration.xml")
                    versions[key] = conf.findtext(".//{*}Version")
                    identity.add(conf[0].get("uuid"))
                    self.assertEqual(conf.get("version"), edition)
                    for path in tree.rglob("*.xml"):
                        ET.parse(path)
                self.assertEqual(len(identity), 1)
                self.assertEqual(len(set(versions.values())), len(versions))
                for key, count in (("before", 44), ("report", 46)):
                    rights = parse(root / key, "Roles/Cov_Access/Ext/Rights.xml")
                    members = [n.text for n in rights.findall("{*}object/{*}name")]
                    self.assertEqual(len(set(members)), count)
                    for name in members:
                        self.assertTrue((root / "base" / "Documents" / (name.split(".")[1] + ".xml")).is_file())
                    self.assertEqual((root / key / "CommonForms/Cov_Report/Ext/Form.xml").exists(), count == 46)
                self.assertTrue((root / "report/CommonTemplates/Cov_Schema/Ext/Template.xml").is_file())
                self.assertFalse((root / "before/CommonTemplates/Cov_Schema.xml").exists())
                self.assertTrue((root / "before/CommonForms/Cov_Report.xml").is_file())
                self.assertTrue((root / "report/CommonForms/Cov_Report/Ext/Form.xml").read_bytes().count(b"<BaseForm "))
                self.assertFalse(any(root.rglob("manifest.json")))
                pairs.dimension_case(platform, root / "control", "Index", 7, "1.2.0.9")
                reg = parse(root / "control", register)
                fields = reg.findall(".//{*}Dimension/{*}Properties")
                self.assertEqual([f.findtext("{*}Indexing") for f in fields], ["DontIndex"] * 6 + ["Index"])
                self.assertEqual(fields[5].findtext(".//{*}DateFractions"), "Date")
                self.assertEqual(fields[6].findtext(".//{*}FractionDigits"), "0")
                self.assertEqual(parse(root / "control", "Configuration.xml").findtext(".//{*}Version"), "1.2.0.9")
                with self.assertRaises(ValueError):
                    pairs.dimension_case(platform, root / "control", "Index", 8, "1.2.0.10")
