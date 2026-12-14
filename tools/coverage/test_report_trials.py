import re
import unittest
from xml.etree import ElementTree as ET

import report_trials as trials


class ReportInputs(unittest.TestCase):
    def test_generated_documents_are_well_formed(self):
        seen = set()
        for generate in (trials.plain_cases, trials.extension_cases, trials.implicit_adoption_cases,
                         trials.form_cases, trials.sources):
            for label, tree in generate():
                self.assertNotIn(label, seen)
                seen.add(label)
                for name, data in tree.items():
                    if name.endswith((".xml", ".mdo", ".project")):
                        with self.subTest(label=label, name=name):
                            ET.fromstring(data)

    def test_implicit_adoption_only_removes_the_owner_binding(self):
        cases = dict(trials.implicit_adoption_cases())
        self.assertEqual(len(cases), 6)
        binding = "extendedConfigurationObject"
        for kind in ("Catalog", "Document", "Report"):
            with self.subTest(kind=kind):
                label = "1121-" + kind.lower()
                explicit = cases[label + "-explicit"]
                implicit = cases[label + "-implicit"]
                path = f"src/{kind}s/Probe{kind}/Probe{kind}.mdo"
                self.assertEqual(explicit.keys(), implicit.keys())
                self.assertEqual([key for key in explicit if explicit[key] != implicit[key]], [path])
                config = ET.fromstring(explicit[trials.CONFIG])
                self.assertEqual(config.findtext(kind.lower() + "s"), f"{kind}.Probe{kind}")
                owner = ET.fromstring(explicit[path])
                self.assertEqual(owner.findtext("objectBelonging"), "Adopted")
                self.assertNotEqual(owner.attrib[binding], owner.attrib["uuid"])
                self.assertEqual(owner.findtext("extension/" + binding), "Checked")
                other = ET.fromstring(implicit[path])
                self.assertNotIn(binding, other.attrib)
                self.assertIsNone(other.find("extension/" + binding))
                if kind != "Report":
                    field = other.find("attributes")
                    self.assertEqual(field.findtext("name"), "Ready")
                    self.assertEqual(field.attrib[binding], owner.find("attributes").attrib[binding])
                    self.assertEqual(field.findtext("extension/" + binding), "Checked")
                expected = explicit[path].replace(f' {binding}="{owner.attrib[binding]}"'.encode(), b"")
                expected = expected.replace(f"<{binding}>Checked</{binding}>".encode(), b"", 1)
                self.assertEqual(implicit[path], expected)

    def test_bound_fields_use_declared_columns_on_both_platforms(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            forms = dict(trials.form_cases(build))
            for label, kind in [("control-1110-bound-table", "ValueTable"),
                                ("control-1117-bound-tree", "ValueTree")]:
                form = ET.fromstring(forms[label][trials.FORM])
                attr = form.find(".//{*}Attributes/{*}Attribute")
                self.assertEqual(attr.findtext("{*}Type/{*}Type"), "v8:" + kind)
                self.assertEqual([c.get("name") for c in attr.findall("{*}Columns/{*}Column")],
                                 ["Owner", "Item"])
                fields = form.findall(".//{*}Table/{*}ChildItems/{*}InputField")
                self.assertEqual([(f.get("name"), f.findtext("{*}DataPath")) for f in fields],
                                 [("RowsOwner", "Rows.Owner"), ("RowsOwnerItem", "Rows.Item")])

    def test_reference_cases_include_their_owners(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            cases = dict(trials.reference_cases(build))
            self.assertEqual(len(cases), 10)
            for label, src in cases.items():
                kind = label.split("-")[0]
                if kind == "Save":
                    kind = "DataProcessor"
                config = ET.fromstring(src["Configuration.xml"])
                owner = config.findtext(f".//{{*}}ChildObjects/{{*}}{kind}")
                if label == "Catalog-Parent":
                    catalog = ET.fromstring(src[f"Catalogs/{owner}.xml"])
                    self.assertEqual(catalog.findtext(".//{*}Hierarchical"), "true")
                else:
                    self.assertEqual(owner, "CovTemplate")
                for name, data in src.items():
                    if name.endswith(".xml"):
                        ET.fromstring(data)

    def test_record_set_binding_has_a_subordinate_register(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            src = trials.register_form(build, "Active")
            register = ET.fromstring(src["InformationRegisters/CovTemplate.xml"])
            self.assertEqual(register.findtext(".//{*}WriteMode"), "RecorderSubordinate")
            self.assertEqual(register.findtext(".//{*}InformationRegisterPeriodicity"), "Nonperiodical")
            form = ET.fromstring(src[trials.FORM])
            self.assertEqual(form.findtext(".//{*}Attribute/{*}Type/{*}Type"),
                             "cfg:InformationRegisterRecordSet.CovTemplate")
            self.assertEqual(form.findtext(".//{*}CheckBoxField/{*}DataPath"), "Rows.Active")

    def test_movement_form_binds_both_editors_to_the_document_register(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            for member, editor in (("Active", "CheckBoxField"), ("LineNumber", "InputField")):
                with self.subTest(build=build, member=member):
                    src = trials.movement_form(build, member)
                    config = ET.fromstring(src["Configuration.xml"])
                    self.assertEqual(config.findtext(".//{*}ChildObjects/{*}CommonForm"), "CovProbe")
                    ET.fromstring(src["CommonForms/CovProbe.xml"])
                    document = ET.fromstring(src["Documents/CovRsRecorder.xml"])
                    self.assertIn("InformationRegister.CovRsBeta",
                                  [e.text for e in document.findall(".//{*}RegisterRecords/{*}Item")])
                    register = ET.fromstring(src["InformationRegisters/CovRsBeta.xml"])
                    self.assertEqual(register.findtext(".//{*}WriteMode"), "RecorderSubordinate")
                    form = ET.fromstring(src[trials.FORM])
                    owner = form.find("{*}Attributes/{*}Attribute")
                    self.assertEqual(owner.get("name"), "Object")
                    self.assertEqual(owner.findtext("{*}Type/{*}Type"), "cfg:DocumentObject.CovRsRecorder")
                    items = form.find("{*}ChildItems")
                    table = items.find("{*}Table")
                    path = "Object.RegisterRecords.CovRsBeta"
                    self.assertEqual(table.get("name"), "Rows")
                    self.assertEqual(table.findtext("{*}DataPath"), path)
                    self.assertEqual(table.findtext(f"{{*}}ChildItems/{{*}}{editor}/{{*}}DataPath"),
                                     f"{path}.{member}")
                    self.assertEqual(items.findtext(f"{{*}}{editor}/{{*}}DataPath"),
                                     f"Items.Rows.CurrentData.{member}")

    def test_siblings_and_base_references(self):
        pairs = {key: (base, src) for key, base, src in trials.context_cases()}
        control, ext = pairs["control-context"]
        duplicate, same = pairs["1119-duplicate"]
        self.assertEqual(ext, same)
        self.assertEqual([p for p in control if control[p] != duplicate[p]],
                         ["DataProcessors/CovExplanation_Cov.xml"])
        self.assertEqual(sum(x.count(b"e7000000-0022-4000-8000-000000000100")
                             for x in duplicate.values()), 2)
        probe = pairs["1122-no-purpose"][1]["Configuration.xml"]
        self.assertIn(b"<ObjectBelonging>Adopted", probe)
        self.assertNotIn(b"ConfigurationExtensionPurpose", probe)
        register = trials.register_base()["InformationRegisters/ProbeSparseHistory.xml"]
        sparse = (trials.INPUTS / "extension/Register.mdo").read_bytes()
        for uid in re.findall(b'extendedConfigurationObject="([^"]+)"', sparse):
            self.assertIn(uid, register)
        self.assertNotIn(b"<producedTypes", sparse)

    def test_nested_tables_have_distinct_ids(self):
        for label, tree in trials.sources():
            tables = [ET.fromstring(data) for path, data in tree.items() if "/Tables/" in path]
            self.assertEqual(len(tables), {"control-source": 0, "1117-source": 1, "1110-source": 4}[label])
            ids = [n.attrib["uuid"] for root in tables for n in root.iter() if "uuid" in n.attrib]
            self.assertEqual(len(set(ids)), len(ids))

    def test_manifest_variants_are_distinct_and_fixed_length(self):
        blobs = dict(trials.containers())
        self.assertEqual(len(set(blobs.values())), 5)
        self.assertEqual(len(set(map(len, blobs.values()))), 1)

    def test_predefined_siblings_only_change_the_first_leaf_type(self):
        cases = dict(trials.plain_cases())
        for suffix, size in [("folders", 3), ("wide", 275)]:
            good = cases["control-1118-typed-" + suffix]
            bad = cases["1118-unknown-type" + ("-wide" if suffix == "wide" else "")]
            path, = [key for key, value in good.items() if b"<predefined>" in value]
            self.assertEqual(bad[path].count(b"UnknownType"), 1)
            self.assertEqual(bad[path].replace(b"UnknownType", b"CatalogRef.Probe"), good[path])
            entries = ET.fromstring(good[path]).find("predefined")
            self.assertEqual(len({n.attrib["id"] for n in entries.iter() if "id" in n.attrib}), size)

    def test_reduced_linux_shapes(self):
        plain = dict(trials.plain_cases())
        for label, typed in [("1118-predefined", False), ("control-1118-typed-folders", True)]:
            descriptor, = [v for k, v in plain[label].items() if b"<predefined>" in v]
            row = ET.fromstring(descriptor).find("predefined/items")
            self.assertEqual(row.find("type") is not None, typed)
            self.assertEqual(row.find("content/type") is not None, typed)
            self.assertIsNotNone(row.find("content/content/type/types"))
        extension = dict(trials.extension_cases())
        config = extension["1122-implicit"][trials.CONFIG]
        self.assertIn(b"<objectBelonging>Adopted", config)
        self.assertNotIn(b"<configurationExtensionPurpose>", config)
        controlled = extension["1120-owned"]["src/Documents/ProbeDocument/ProbeDocument.mdo"]
        self.assertIn(b"<synonym>Extended", controlled)
        self.assertEqual(extension["1120-predefined"]["src/Catalogs/ProbeCatalog/ProbeCatalog.mdo"]
                         .count(b"<state>AdoptedCheck"), 2)
        forms = dict(trials.form_cases())
        xml = ET.fromstring(forms["1117-sheet"][trials.FORM])
        self.assertIsNotNone(xml.find(".//{http://v8.1c.ru/8.1/data/ui}style"))
        self.assertIn(b'<Event name="OnChange">', forms["1117-event"][trials.FORM])
