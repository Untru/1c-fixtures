import re
import unittest
from xml.etree import ElementTree as ET

import report_trials as trials


class ReportInputs(unittest.TestCase):
    def test_generated_documents_are_well_formed(self):
        seen = set()
        for generate in (trials.plain_cases, trials.extension_cases, trials.form_cases, trials.sources):
            for label, tree in generate():
                self.assertNotIn(label, seen)
                seen.add(label)
                for name, data in tree.items():
                    if name.endswith((".xml", ".mdo", ".project")):
                        with self.subTest(label=label, name=name):
                            ET.fromstring(data)

    def test_siblings_and_base_references(self):
        pairs = {key: (base, src) for key, base, src in trials.context_cases()}
        control, ext = pairs["control-context"]
        duplicate, same = pairs["1119-duplicate"]
        self.assertEqual(ext, same)
        self.assertEqual([p for p in control if control[p] != duplicate[p]],
                         ["DataProcessors/CovExplanation_Cov.xml"])
        self.assertEqual(sum(x.count(b"e7000000-0022-4000-8000-000000000100")
                             for x in duplicate.values()), 2)
        self.assertIn(b'version="2.17"', pairs["1065-217"][1]["Configuration.xml"])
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
        self.assertEqual(len(set(blobs.values())), 3)
        self.assertEqual(len(set(map(len, blobs.values()))), 1)
