"""Check synthetic source identities and bindings without a converter or platform."""
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from combined_update import generate, owner_case


def files(tree):
    return {p.relative_to(tree).as_posix(): p.read_bytes() for p in tree.rglob("*") if p.is_file()}


def metadata(tree, path):
    return ET.parse(tree / path).getroot()[0]


class CombinedUpdate(unittest.TestCase):
    def test_versioned_inputs(self):
        for build, edition in (("8.3.27.2214", "2.20"), ("8.5.1.1150", "2.21"), ("8.5.1.1529", "2.21")):
            with self.subTest(build=build), tempfile.TemporaryDirectory() as scratch:
                root = Path(scratch) / "versions"
                generate(build, root)
                with self.assertRaises(FileExistsError):
                    generate(build, root)
                self.assertFalse(any(root.rglob("manifest.json")))
                self.assertEqual([p.name for p in root.rglob("*.cfe")], ["before.cfe"])
                ids = set()
                for name, version, count in (("before", "1.2.0.7", 55), ("update", "1.2.0.8", 57),
                                             ("combined", "1.2.0.9", 63)):
                    tree = root / name
                    config = ET.parse(tree / "Configuration.xml").getroot()
                    self.assertEqual(config.get("version"), edition)
                    self.assertEqual(config[0].findtext("{*}Properties/{*}Name"), "CovCombined")
                    self.assertEqual(config[0].findtext("{*}Properties/{*}Version"), version)
                    ids.add(config[0].attrib["uuid"])
                    self.assertEqual(len(files(tree)), count)
                self.assertEqual(len(ids), 1)
                self.check_structure(root)
                self.check_bindings(root / "combined-base", root / "combined", edition)

    def check_structure(self, root):
        before, update, combined = (files(root / name) for name in ("before", "update", "combined"))
        doc = "Documents/Cov_ExistingDoc.xml"
        register = "InformationRegisters/Cov_VerifiedRegister.xml"
        self.assertEqual({p for p in before if before[p] != update[p]}, {"Configuration.xml", doc})
        self.assertEqual(update.keys() - before.keys(), {"Catalogs/Cov_VerifiedAddition.xml", register})
        self.assertEqual({p for p in update if update[p] != combined[p]}, {"Configuration.xml"})
        self.assertEqual(combined.keys() - update.keys(), {
            "Roles/Cov_Access.xml", "Roles/Cov_Access/Ext/Rights.xml",
            "CommonForms/Cov_Report.xml", "CommonForms/Cov_Report/Ext/Form.xml",
            "CommonTemplates/Cov_Schema.xml", "CommonTemplates/Cov_Schema/Ext/Template.xml",
        })
        for tree in ("before", "update"):
            document = metadata(root / tree, doc)
            attrs = document.findall("{*}ChildObjects/{*}Attribute")
            expected = ["Note", "Amount"] + (["RegressionTag"] if tree == "update" else [])
            self.assertEqual([a.findtext("{*}Properties/{*}Name") for a in attrs], expected)
            self.assertEqual(len({a.attrib["uuid"] for a in attrs}), len(attrs))
        types = [node.text for node in metadata(root / "update", register).findall(".//{*}Type/{*}Type")]
        self.assertIn("cfg:DocumentRef.Cov_ExistingDoc", types)
        self.assertIn("cfg:CatalogRef.Cov_Own", types)

    def check_bindings(self, base, combined, edition):
        form = "CommonForms/Cov_Report.xml"
        original = metadata(base, form)
        adopted = metadata(combined, form)
        self.assertNotEqual(original.attrib["uuid"], adopted.attrib["uuid"])
        self.assertEqual(adopted.findtext("{*}Properties/{*}ObjectBelonging"), "Adopted")
        self.assertEqual(adopted.findtext("{*}Properties/{*}ExtendedConfigurationObject"), original.attrib["uuid"])
        body = ET.parse(combined / "CommonForms/Cov_Report/Ext/Form.xml")
        self.assertEqual(body.find("{*}BaseForm").attrib["version"], edition)
        rights = ET.parse(combined / "Roles/Cov_Access/Ext/Rights.xml").getroot()
        self.assertEqual(rights.attrib["version"], edition)
        members = [(obj.findtext("{*}name"), obj.findtext("{*}right/{*}name"), obj.findtext("{*}right/{*}value"))
                   for obj in rights.findall("{*}object")]
        self.assertEqual(members, [("Document.Probe01", "Read", "true"), ("Document.Probe02", "Read", "true")])
        for name in ("Probe01", "Probe02"):
            self.assertEqual(metadata(base, f"Documents/{name}.xml").findtext("{*}Properties/{*}Name"), name)
        template = ET.parse(combined / "CommonTemplates/Cov_Schema/Ext/Template.xml")
        self.assertEqual(template.findtext(".//{*}valueType/{*}Type"), "d19p1:CatalogRef.Cov_Own")
        self.assertEqual(metadata(combined, "Catalogs/Cov_Own.xml").findtext("{*}Properties/{*}Name"), "Cov_Own")

    def test_same_uuid_with_distinct_catalog_owners(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "versions"
            generate("8.3.27.2214", root)
            base = root / "combined-base"
            for different, second in ((False, "SharedTag"), (True, "OtherTag")):
                target = root / second
                owner_case(base, target, different_names=different)
                attrs = [metadata(target, f"Catalogs/{name}.xml").find("{*}ChildObjects/{*}Attribute")
                         for name in ("CovExternalCatalog", "CovAdoptedType")]
                self.assertEqual(attrs[0].attrib["uuid"], attrs[1].attrib["uuid"])
                self.assertEqual([a.findtext("{*}Properties/{*}Name") for a in attrs], ["SharedTag", second])
            same, different = files(root / "SharedTag"), files(root / "OtherTag")
            self.assertEqual({p for p in same if same[p] != different[p]}, {"Catalogs/CovAdoptedType.xml"})
