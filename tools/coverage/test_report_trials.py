import re
import unittest
from xml.etree import ElementTree as ET

import report_trials as trials


class ReportInputs(unittest.TestCase):
    def test_generated_documents_are_well_formed(self):
        seen = set()
        for generate in (trials.plain_cases, trials.extension_cases, trials.implicit_adoption_cases,
                         trials.form_cases, trials.fresh_form_cases, trials.sources):
            for label, tree in generate():
                self.assertNotIn(label, seen)
                seen.add(label)
                for name, data in tree.items():
                    if name.endswith((".xml", ".mdo", ".project")):
                        with self.subTest(label=label, name=name):
                            ET.fromstring(data)

    def test_bootstrap_cases_preserve_controls_order_and_runtime(self):
        plain = dict(trials.plain_cases())
        incomplete = {"1118-unknown-type", "1118-unknown-type-wide",
                      "1118-fill-nondefault", "1118-predefined"}
        projects = list(trials.bootstrap_cases())
        self.assertEqual([label for label, _ in projects], [k for k in plain if k not in incomplete])
        self.assertEqual([k for k, tree in projects if tree == plain[k]], [
            "control-Catalog", "1111-formatter", "control-Document", "control-DataProcessor",
            "control-BusinessProcess", "control-ChartOfCharacteristicTypes",
        ])
        self.assertEqual(projects, list(trials.bootstrap_cases()))
        for label, tree in projects:
            with self.subTest(label=label):
                pmf = "DT-INF/PROJECT.PMF"
                self.assertEqual(tree[pmf], plain[label][pmf])
                ids = []
                for path, data in tree.items():
                    if not path.endswith(".mdo"):
                        continue
                    obj = ET.fromstring(data)
                    for section in obj.findall("tabularSections"):
                        self.assertEqual([t.tag for t in section.find("producedTypes")],
                                         ["objectType", "rowType"])
                    for item in obj.findall(".//producedTypes/*"):
                        ids.extend((item.attrib["typeId"], item.attrib["valueTypeId"]))
                self.assertEqual(len(ids), len(set(ids)))

    def test_bootstrap_projects_declare_dependencies_and_field_ids(self):
        projects = dict(trials.bootstrap_cases())
        for label, refs in [
            ("1112-search", ["CommonForm.Probe", "Catalog.CovTemplate"]),
            ("1112-characteristics", ["Catalog.CovTemplate", "Catalog.Source", "Catalog.Target"]),
            ("1112-choice", ["Enum.Kind", "BusinessProcess.CovTemplate", "Task.CovTask"]),
            ("control-1118-typed-folders", ["Catalog.Probe", "ChartOfCharacteristicTypes.CovTemplate"]),
            ("control-1118-typed-wide", ["Catalog.Probe", "ChartOfCharacteristicTypes.CovTemplate"]),
        ]:
            with self.subTest(label=label):
                tree = projects[label]
                config = list(ET.fromstring(tree[trials.CONFIG]))
                start = [n.tag for n in config].index("languages") + 1
                owners = [n for n in config[start:] if n.tag != "defaultSearchForm"]
                self.assertEqual([n.text for n in owners], refs)
                for owner in owners:
                    folder = owner.tag[0].upper() + owner.tag[1:]
                    kind, name = owner.text.split(".")
                    obj = ET.fromstring(tree[f"src/{folder}/{name}/{name}.mdo"])
                    self.assertEqual(obj.tag.split("}")[-1], kind)
                    self.assertEqual(obj.findtext("name"), name)
                    if name in ("Source", "Target"):
                        section = obj.find("tabularSections")
                        self.assertEqual(section.findtext("name"), "Rows")
                        self.assertEqual([n.text for n in section.findall("attributes/name")], ["Key", "Value"])

        for label, count in [("control-value-field", 4), ("1118-value-field", 3)]:
            doc = ET.fromstring(projects[label]["src/Documents/CovTemplate/CovTemplate.mdo"])
            fields = doc.find("characteristics")
            self.assertEqual(len(fields), count)
            for field in fields:
                self.assertRegex(field.text, r"^0:[a-f0-9-]{36}$")

    def test_chart_bootstrap_only_changes_hierarchy_and_matching_types(self):
        projects = dict(trials.bootstrap_cases())
        charts = dict(trials.chart_bootstrap_cases())
        self.assertEqual(list(charts), [
            "control-1140-string-empty", "1140-string-folders", "1140-ref-folders", "1140-ref-wide",
        ])
        path = "src/ChartsOfCharacteristicTypes/CovTemplate/CovTemplate.mdo"
        for label, original, size in [
            ("control-1140-string-empty", "control-ChartOfCharacteristicTypes", 0),
            ("1140-string-folders", "control-ChartOfCharacteristicTypes", 3),
            ("1140-ref-folders", "control-1118-typed-folders", 3),
            ("1140-ref-wide", "control-1118-typed-wide", 275),
        ]:
            with self.subTest(label=label):
                tree, base = charts[label], projects[original]
                self.assertEqual({**tree, path: base[path]}, base)
                chart = ET.fromstring(tree[path])
                self.assertEqual(chart.findtext("hierarchical"), "true")
                self.assertEqual(chart.findtext("foldersOnTop"), "true")
                owner = chart.find("type")
                if "string" in label:
                    self.assertEqual(owner.findtext("types"), "String")
                    self.assertEqual(owner.findtext("stringQualifiers/length"), "10")
                else:
                    self.assertEqual([n.tag for n in owner], ["types"])
                    self.assertEqual(owner.findtext("types"), "CatalogRef.Probe")
                if not size:
                    self.assertIsNone(chart.find("predefined"))
                else:
                    rows = chart.find("predefined")
                    items = list(rows.iter("items")) + list(rows.iter("content"))
                    self.assertEqual(len(items), size)
                    self.assertEqual(len({n.attrib["id"] for n in items}), size)
                    self.assertEqual([n.findtext("name") for n in items if n.findtext("isFolder") == "true"],
                                     ["Root", "Group"])
                    self.assertEqual(rows.findtext("items/content/content/name"), "Leaf")
                    for item in items:
                        if item.findtext("isFolder") == "true":
                            self.assertEqual(len(item.find("type")), 0)
                        else:
                            self.assertEqual(ET.tostring(item.find("type")).strip(), ET.tostring(owner).strip())

                # Undo only the intentional edits and check the remaining descriptor byte for byte.
                xml = tree[path].replace(b"<hierarchical>true</hierarchical>\n  ", b"")
                if label == "1140-string-folders":
                    xml = re.sub(rb"\n  <predefined>.*?</predefined>\n", b"", xml, flags=re.DOTALL)
                elif "ref" in label:
                    original_type = re.search(rb"<type>.*?</type>", base[path], re.DOTALL)[0]
                    xml = xml.replace(b"<type><types>CatalogRef.Probe</types></type>", original_type, 1)
                self.assertEqual(xml, base[path])

    def test_mixed_chart_leaf_types_match_owner(self):
        src = trials.mixed_chart_case()
        chart = ET.fromstring(src["src/ChartsOfCharacteristicTypes/CovTemplate/CovTemplate.mdo"])
        self.assertEqual(chart.findtext("hierarchical"), "true")
        types = ["CatalogRef.Product", "ChartOfCharacteristicTypesRef.Property", "ChartOfAccountsRef.Account"]
        self.assertEqual([n.text for n in chart.findall("type/types")], types)
        root = chart.find("predefined/items")
        group = root.find("content")
        for node, name in ((root, "Root"), (group, "Group")):
            self.assertEqual(node.findtext("name"), name)
            self.assertEqual(node.findtext("isFolder"), "true")
            self.assertEqual(len(node.find("type")), 0)
        leaves = group.findall("content")
        self.assertEqual([n.findtext("name") for n in leaves], ["Product", "Property", "Account"])
        self.assertEqual([n.findtext("type/types") for n in leaves], types)
        nodes = [root, group, *leaves]
        self.assertEqual(len({n.attrib["id"] for n in nodes}), len(nodes))
        self.assertEqual(len({n.findtext("code") for n in nodes}), len(nodes))

    def test_root_button_and_editor_share_the_owner_binding(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            cases = dict(trials.form_command_bar_owner_cases(build))
            for owner, name in (("CovTemplate", "Период"), ("CovExplanation_Cov", "СвойПериод")):
                shared = cases[f"1172-shared-renamed-{owner}"]
                form = ET.fromstring(shared[trials.FORM])
                for path in ("{*}AutoCommandBar/{*}ChildItems/{*}Button", "{*}ChildItems/{*}InputField"):
                    self.assertEqual(form.findtext(path + "/{*}DataPath"), f"Объект.{name}")
                self.assertEqual(cases[f"1172-distinct-{owner}"], trials.replace(
                    shared, "DataProcessors/CovExplanation_Cov.xml",
                    b"e7000000-0022-4000-8000-000000000100", b"e7000000-0022-4000-8000-000000000105"))

    def test_saved_field_varies_only_its_owner_or_member_identity(self):
        first, other = "CovTemplate", "CovExplanation_Cov"
        second_path = f"DataProcessors/{other}.xml"
        shared_id = b"e7000000-0022-4000-8000-000000000100"
        for build in ("8.3.27.2214", "8.5.1.1150"):
            cases = dict(trials.form_owner_cases(build))
            self.assertEqual(list(cases), [f"1147-{mode}-{name}"
                                           for mode in ("distinct", "shared", "shared-renamed")
                                           for name in (first, other)])
            control = cases["1147-shared-CovTemplate"]
            for name in (first, other):
                processor = ET.fromstring(control[f"DataProcessors/{name}.xml"])
                member = processor.find("{*}DataProcessor/{*}ChildObjects/{*}Attribute")
                self.assertEqual(member.attrib["uuid"], shared_id.decode())
                self.assertEqual(member.findtext("{*}Properties/{*}Name"), "Период")
            for owner in (first, other):
                with self.subTest(build=build, owner=owner):
                    shared = cases[f"1147-shared-{owner}"]
                    form = ET.fromstring(shared[trials.FORM])
                    editor = form.find("{*}ChildItems/{*}InputField")
                    self.assertEqual(editor.get("name"), "Период")
                    self.assertEqual(editor.findtext("{*}DataPath"), "Объект.Период")
                    attr, = form.findall("{*}Attributes/{*}Attribute")
                    self.assertEqual(attr.get("name"), "Объект")
                    self.assertEqual(attr.findtext("{*}Save/{*}Field"), "Объект.Период")
                    self.assertEqual(attr.findtext("{*}Type/{*}Type"), f"cfg:DataProcessorObject.{owner}")
                    normalized = trials.replace(shared, trials.FORM, owner.encode(), first.encode())
                    self.assertEqual(normalized, control)
                    distinct = cases[f"1147-distinct-{owner}"]
                    self.assertNotEqual(distinct[second_path], shared[second_path])
                    self.assertEqual(trials.replace(distinct, second_path,
                                                    b"e7000000-0022-4000-8000-000000000105", shared_id), shared)
                    renamed = cases[f"1147-shared-renamed-{owner}"]
                    normalized = trials.replace(renamed, second_path, "<Name>СвойПериод</Name>".encode(),
                                                "<Name>Период</Name>".encode())
                    if owner == other:
                        for tag in ("DataPath", "Field"):
                            normalized = trials.replace(
                                normalized, trials.FORM,
                                f"<{tag}>Объект.СвойПериод</{tag}>".encode(),
                                f"<{tag}>Объект.Период</{tag}>".encode(),
                            )
                    self.assertEqual(normalized, shared)

    def test_column_owner_varies_only_the_second_column_uuid(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            with self.subTest(build=build):
                cases = dict(trials.form_column_owner_cases(build))
                self.assertEqual(list(cases), ["1147-column-distinct", "1147-column-shared"])
                shared = cases["1147-column-shared"]
                distinct = cases["1147-column-distinct"]
                other = "DataProcessors/CovExplanation_Cov.xml"
                self.assertEqual(trials.replace(distinct, other, b"e7000000-0022-4000-8000-000000000202",
                                                b"e7000000-0022-4000-8000-000000000102"), shared)
                form = ET.fromstring(shared[trials.FORM])
                attr, = form.findall("{*}Attributes/{*}Attribute")
                self.assertEqual(attr.findtext("{*}Type/{*}Type"), "cfg:DataProcessorObject.CovExplanation_Cov")
                self.assertEqual([n.text for n in form.iterfind(".//{*}DataPath")],
                                 ["Object.Rows", "Object.Rows.Owner.Posted"])
                ids = set()
                for owner, column in (("CovTemplate", "Doc"), ("CovExplanation_Cov", "Owner")):
                    xml = ET.fromstring(shared[f"DataProcessors/{owner}.xml"])
                    section, = xml.findall("{*}DataProcessor/{*}ChildObjects/{*}TabularSection")
                    ids.add(section.get("uuid"))
                    for generated in section.findall("{*}InternalInfo/{*}GeneratedType"):
                        self.assertEqual(generated.get("name"), f"DataProcessor{generated.get('category')}.{owner}.Rows")
                        ids.update(n.text for n in generated)
                    member, = section.findall("{*}ChildObjects/{*}Attribute")
                    self.assertEqual(member.get("uuid"), "e7000000-0022-4000-8000-000000000102")
                    self.assertEqual(member.findtext("{*}Properties/{*}Name"), column)
                    self.assertEqual(member.findtext("{*}Properties/{*}Type/{*}Type"), "cfg:DocumentRef.CovTemplate")
                self.assertEqual(len(ids), 10)

    def test_composite_owner_retains_the_renamed_member_with_or_without_save(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            with self.subTest(build=build):
                cases = dict(trials.form_composite_owner_cases(build))
                self.assertEqual(list(cases), ["1147-composite-with-save", "1147-composite-no-save"])
                saved = cases["1147-composite-with-save"]
                base = dict(trials.form_owner_cases(build))["1147-shared-renamed-CovExplanation_Cov"]
                self.assertEqual(trials.replace(saved, trials.FORM, b"<v8:Type>xs:string</v8:Type>", b""), base)
                save = "<Save><Field>Объект.СвойПериод</Field></Save>".encode()
                self.assertEqual(trials.replace(saved, trials.FORM, save, b""), cases["1147-composite-no-save"])
                for tree in cases.values():
                    form = ET.fromstring(tree[trials.FORM])
                    attr, = form.findall("{*}Attributes/{*}Attribute")
                    self.assertEqual([n.text for n in attr.findall("{*}Type/{*}Type")],
                                     ["cfg:DataProcessorObject.CovExplanation_Cov", "xs:string"])
                    self.assertEqual(form.findtext("{*}ChildItems/{*}InputField/{*}DataPath"), "Объект.СвойПериод")

    def test_ambiguous_owner_replaces_only_the_scalar_type(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            with self.subTest(build=build):
                composite = dict(trials.form_composite_owner_cases(build))
                cases = dict(trials.form_ambiguous_owner_cases(build))
                self.assertEqual(list(cases), ["1147-ambiguous-with-save", "1147-ambiguous-no-save"])
                for label, tree in cases.items():
                    form = ET.fromstring(tree[trials.FORM])
                    attr, = form.findall("{*}Attributes/{*}Attribute")
                    self.assertEqual([n.text for n in attr.findall("{*}Type/{*}Type")],
                                     ["cfg:DataProcessorObject.CovExplanation_Cov",
                                      "cfg:DataProcessorObject.CovTemplate"])
                    normalized = trials.replace(tree, trials.FORM, b"cfg:DataProcessorObject.CovTemplate", b"xs:string")
                    self.assertEqual(normalized, composite[label.replace("ambiguous", "composite")])

    def test_linked_owner_separates_processor_and_catalog_member_ids(self):
        owners = {"CovTemplate": "Begin", "CovExplanation_Cov": "End"}
        for build in ("8.3.27.2214", "8.5.1.1150"):
            cases = dict(trials.form_linked_owner_cases(build))
            self.assertEqual(list(cases), [f"1147-linked-{mode}-{owner}" for mode in ("both", "first", "second")
                                           for owner in owners])
            for owner, leaf in owners.items():
                with self.subTest(build=build, owner=owner):
                    shared = cases[f"1147-linked-both-{owner}"]
                    form = ET.fromstring(shared[trials.FORM])
                    attr, = form.findall("{*}Attributes/{*}Attribute")
                    self.assertEqual(attr.findtext("{*}Type/{*}Type"), f"cfg:DataProcessorObject.{owner}")
                    self.assertIsNone(attr.find("{*}Save"))
                    editor = form.find("{*}ChildItems/{*}InputField")
                    self.assertEqual(editor.get("name"), "Период")
                    self.assertEqual(editor.findtext("{*}DataPath"), f"Объект.Link.{leaf}")
                    identities = []
                    for name, field in owners.items():
                        processor = ET.fromstring(shared[f"DataProcessors/{name}.xml"])[0]
                        catalog = ET.fromstring(shared[f"Catalogs/{name}.xml"])[0]
                        for obj in (processor, catalog):
                            identities.append(obj.attrib["uuid"])
                            identities.extend(n.text for n in obj.findall("{*}InternalInfo/{*}GeneratedType/*"))
                        link = processor.find("{*}ChildObjects/{*}Attribute")
                        self.assertEqual(link.get("uuid"), "e7000000-0022-4000-8000-000000000100")
                        self.assertEqual(link.findtext("{*}Properties/{*}Name"), "Link")
                        self.assertEqual(link.findtext("{*}Properties/{*}Type/{*}Type"), f"cfg:CatalogRef.{name}")
                        child, = catalog.findall("{*}ChildObjects/{*}Attribute")
                        self.assertEqual(child.get("uuid"), "70c725c6-f28c-5078-aa6a-9abe0eac6aae")
                        self.assertEqual(child.findtext("{*}Properties/{*}Name"), field)
                        self.assertEqual(child.findtext("{*}Properties/{*}Type/{*}Type"), "xs:boolean")
                    self.assertEqual(len(identities), len(set(identities)))
                    first = cases[f"1147-linked-first-{owner}"]
                    second = cases[f"1147-linked-second-{owner}"]
                    self.assertEqual(trials.replace(first, "Catalogs/CovExplanation_Cov.xml",
                                                    b"70c725d6-", b"70c725c6-"), shared)
                    self.assertEqual(trials.replace(second, "DataProcessors/CovExplanation_Cov.xml",
                                                    b"e700000a-", b"e7000000-"), shared)

    def test_uppercase_owner_changes_only_the_two_processor_attribute_uuids(self):
        owners = ("CovTemplate", "CovExplanation_Cov")
        for build in ("8.3.27.2214", "8.5.1.1150"):
            base = dict(trials.form_owner_cases(build))
            cases = dict(trials.form_uppercase_owner_cases(build))
            self.assertEqual(list(cases), [f"1147-uppercase-{mode}-{owner}"
                                           for mode in ("distinct", "shared-renamed") for owner in owners])
            for mode, suffix in (("distinct", 5), ("shared-renamed", 0)):
                for owner in owners:
                    with self.subTest(build=build, mode=mode, owner=owner):
                        tree = cases[f"1147-uppercase-{mode}-{owner}"]
                        for name, digit in zip(owners, (0, suffix)):
                            uid = f"E7000000-0022-4000-8000-00000000010{digit}".encode()
                            tree = trials.replace(tree, f"DataProcessors/{name}.xml", uid, uid.lower())
                        self.assertEqual(tree, base[f"1147-{mode}-{owner}"])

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

    def test_fresh_form_bindings_and_save_members(self):
        paths = {
            "1110-number": ["Rows", "Rows.Owner.Number", "Rows.Item"],
            "1117-parent": ["Rows", "Rows.Owner.Parent", "Rows.Item"],
            "1117-posted": ["Object.Rows", "Object.Rows.Doc.Posted"],
            "1117-active-alone": ["Rows", "Rows.Active"],
            "1117-period-save": ["Объект.Период"],
        }
        for build in ("8.3.27.2214", "8.5.1.1150"):
            cases = dict(trials.fresh_form_cases(build))
            self.assertEqual(list(cases), [*paths, "1117-picture-distinct", "1117-picture-shared",
                                           "1117-picture-shadow"])
            for label, expected in paths.items():
                with self.subTest(build=build, label=label):
                    form = ET.fromstring(cases[label][trials.FORM])
                    self.assertEqual([p.text for p in form.findall(".//{*}DataPath")], expected)
            active = ET.fromstring(cases["1117-active-alone"][trials.FORM])
            editor, = active.findall(".//{*}CheckBoxField")
            self.assertEqual(editor.get("name"), "RowsАктивность")
            self.assertEqual(editor.findtext("{*}DataPath"), "Rows.Active")

            saved = cases["1117-period-save"]
            attr, = ET.fromstring(saved[trials.FORM]).findall("{*}Attributes/{*}Attribute")
            self.assertEqual(attr.findtext("{*}Type/{*}Type"), "cfg:DataProcessorObject.CovExplanation_Cov")
            self.assertEqual([p.text for p in attr.findall("{*}Save/{*}Field")],
                             ["Объект.Период", "Объект.Flag"])
            ids = []
            for owner in ("CovTemplate", "CovExplanation_Cov"):
                obj = ET.fromstring(saved[f"DataProcessors/{owner}.xml"])
                members = obj.findall("{*}DataProcessor/{*}ChildObjects/{*}Attribute")
                self.assertEqual([m.findtext("{*}Properties/{*}Name") for m in members], ["Период", "Flag"])
                ids.append([m.get("uuid") for m in members])
            self.assertEqual(ids[0][0], ids[1][0])
            self.assertNotEqual(ids[0][1], ids[1][1])

    def test_fresh_picture_controls_vary_only_column_id_or_foreign_name(self):
        for build in ("8.3.27.2214", "8.5.1.1150"):
            with self.subTest(build=build):
                cases = dict(trials.fresh_form_cases(build))
                shared = cases["1117-picture-shared"]
                first, other = "DataProcessors/CovTemplate.xml", "DataProcessors/CovExplanation_Cov.xml"
                self.assertEqual(trials.replace(cases["1117-picture-distinct"], other,
                                                b"e7000000-0022-4000-8000-000000000202",
                                                b"e7000000-0022-4000-8000-000000000102"), shared)
                self.assertEqual(trials.replace(shared, first, b"<Name>Doc</Name>", b"<Name>RowsOwner</Name>"),
                                 cases["1117-picture-shadow"])
                column = ".//{*}TabularSection/{*}ChildObjects/{*}Attribute"
                local = ET.fromstring(shared[other]).find(column)
                self.assertEqual(local.get("uuid"), ET.fromstring(shared[first]).find(column).get("uuid"))
                self.assertEqual(local.findtext("{*}Properties/{*}Name"), "Owner")
                self.assertEqual(local.findtext("{*}Properties/{*}Type/{*}Type"), "xs:decimal")
                form = ET.fromstring(shared[trials.FORM])
                self.assertEqual(form.findtext(".//{*}Attribute/{*}Type/{*}Type"),
                                 "cfg:DataProcessorObject.CovExplanation_Cov")
                picture, = form.findall(".//{*}Table/{*}ChildItems/{*}PictureField")
                self.assertEqual(picture.get("name"), "RowsOwner")
                self.assertEqual(picture.findtext("{*}DataPath"), "Object.Rows.Owner")
                self.assertEqual(picture.findtext("{*}ValuesPicture/{*}Ref"), "CommonPicture.CovTemplate")
                self.assertIn("CommonPictures/CovTemplate.xml", shared)
                self.assertEqual(ET.fromstring(shared["Configuration.xml"]).findtext(".//{*}CommonPicture"),
                                 "CovTemplate")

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
