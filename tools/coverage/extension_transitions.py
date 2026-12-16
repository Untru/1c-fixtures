"""Make disposable source inputs. These trees have no native proof status."""
import argparse
from pathlib import Path
import re
import shutil
import uuid

ROOT = Path(__file__).resolve().parents[2]
BUILDS = {"8.3.27.2214": "2.20", "8.5.1.1150": "2.21"}
INDEX_MODES = {"control": "DontIndex", "indexed": "Index", "ordered": "IndexWithAdditionalOrder"}
VERSIONS = {"before": "1.2.0.4", "report": "1.2.0.5", "control": "1.2.0.6",
            "indexed": "1.2.0.7", "ordered": "1.2.0.8"}
NAMESPACE = uuid.UUID("c8faba96-425a-462b-aa65-7aeaa62e41ed")


def uid(key):
    return str(uuid.uuid5(NAMESPACE, key))


def read(path):
    return path.read_text(encoding="utf-8-sig")


def write(path, text):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8-sig"))


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected one occurrence of {old}")
    return text.replace(old, new)


def clone(text, key):
    return re.sub(r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b",
                  lambda m: uid(key + "/" + m[0]), text)


def add_member(tree, anchor, kind, name):
    path = tree / "Configuration.xml"
    write(path, replace(read(path), anchor, anchor + f"\n\t\t\t<{kind}>{name}</{kind}>"))


def register(donor, mode, dimension=4):
    if dimension not in range(1, 8) or mode not in INDEX_MODES.values():
        raise ValueError("unknown dimension or indexing mode")
    text = read(donor)
    resources = re.findall(r'<Resource uuid=.*?</Resource>', text, re.S)
    dimensions = re.findall(r'<Dimension uuid=.*?</Dimension>', text, re.S)
    if len(resources) != 3 or len(dimensions) != 2:
        raise ValueError("unexpected register seed")
    fields = []
    for i in range(9):
        name = f"Metric{i+1}"
        fields.append(clone(resources[1], name).replace("Amount", name))
    for i, length in enumerate([20, 40, 100, 30, 70, None, None]):
        name = f"Key{i+1}"
        field = clone(dimensions[1], name).replace("Identifier", name)
        if length:
            field = replace(field, "<v8:Length>100</v8:Length>", f"<v8:Length>{length}</v8:Length>")
        else:
            original = re.search(r"<Type>.*?</Type>", field, re.S)[0]
            typ = re.search(r"<Type>.*?</Type>", resources[i - 5], re.S)[0]
            typ = typ.replace(">DateTime<", ">Date<").replace(">15<", ">10<").replace(">2<", ">0<")
            field = replace(field, original, typ)
        if i < 2:
            field = replace(field, "<MainFilter>false", "<MainFilter>true")
        if i + 1 == dimension:
            field = replace(field, "<Indexing>DontIndex", f"<Indexing>{mode}")
        fields.append(field)
    block = "\n\t\t\t".join(fields)
    return text[:text.index(resources[0])] + block + text[text.index(dimensions[-1]) + len(dimensions[-1]):]


def rights(tree, count, edition=None):
    objects = "".join(
        f"\n\t<object><name>Document.Probe{i:02}</name><right><name>Read</name>"
        "<value>true</value></right></object>" for i in range(1, count+1))
    header = (f' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:type="Rights" version="{edition}"'
              if edition else "")
    write(tree / "Roles/Cov_Access/Ext/Rights.xml",
          f'<?xml version="1.0" encoding="UTF-8"?>\n<Rights xmlns="http://v8.1c.ru/8.2/roles"{header}>'
          "\n\t<setForNewObjects>false</setForNewObjects>"
          "\n\t<setForAttributesByDefault>false</setForAttributesByDefault>"
          "\n\t<independentRightsOfChildObjects>false</independentRightsOfChildObjects>"
          + objects + "\n</Rights>")


def form(edition, adopted):
    content = '<AutoCommandBar name="FormCommandBar" id="-1"/><Attributes/>'
    inherited = f'<BaseForm version="{edition}">{content}</BaseForm>' if adopted else ""
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<Form xmlns="http://v8.1c.ru/8.3/xcf/logform" '
            f'version="{edition}">\n\t{content}\n\t{inherited}\n</Form>')


def schema():
    return """<?xml version="1.0" encoding="UTF-8"?>
<DataCompositionSchema xmlns="http://v8.1c.ru/8.1/data-composition-system/schema" xmlns:dcscom="http://v8.1c.ru/8.1/data-composition-system/common" xmlns:dcscor="http://v8.1c.ru/8.1/data-composition-system/core" xmlns:dcsset="http://v8.1c.ru/8.1/data-composition-system/settings" xmlns:v8="http://v8.1c.ru/8.1/data/core" xmlns:v8ui="http://v8.1c.ru/8.1/data/ui" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
    <dataSource><name>LocalSource</name><dataSourceType>Local</dataSourceType></dataSource>
    <dataSet xsi:type="DataSetObject">
        <name>ProbeData</name>
        <field xsi:type="DataSetFieldField">
            <dataPath>Owner</dataPath>
            <field>Owner</field>
            <valueType><v8:Type xmlns:d19p1="http://v8.1c.ru/8.1/data/enterprise/current-config">d19p1:CatalogRef.Cov_Own</v8:Type></valueType>
        </field>
        <dataSource>LocalSource</dataSource>
        <objectName>ProbeData</objectName>
    </dataSet>
	<settingsVariant>
		<dcsset:name>Default</dcsset:name>
		<dcsset:presentation xsi:type="xs:string">Default</dcsset:presentation>
		<dcsset:settings xmlns:style="http://v8.1c.ru/8.1/data/ui/style" xmlns:sys="http://v8.1c.ru/8.1/data/ui/fonts/system" xmlns:web="http://v8.1c.ru/8.1/data/ui/colors/web" xmlns:win="http://v8.1c.ru/8.1/data/ui/colors/windows"/>
	</settingsVariant>
</DataCompositionSchema>"""


def dimension_case(platform, tree, mode, dimension, version):
    """Derive a single-field candidate from an existing disposable control."""
    relative = "InformationRegisters/Cov_Delivery.xml"
    donor = ROOT / "coverage" / platform / "extensions/restructuring/input/update" / relative
    body = register(donor, mode, dimension)
    path = tree / "Configuration.xml"
    conf = replace(read(path), f'<Version>{VERSIONS["control"]}</Version>', f"<Version>{version}</Version>")
    write(tree / relative, body)
    write(path, conf)


def add_report_members(base, before, edition, catalog, document_count):
    document = read(before / "Documents/Cov_ExistingDoc.xml")
    # All referenced documents belong to the main configuration.
    documents = []
    for i in range(1, document_count + 1):
        name = f"Probe{i:02}"
        documents.append(f"<Document>{name}</Document>")
        write(base / f"Documents/{name}.xml", clone(document, name).replace("Cov_ExistingDoc", name))
    main_form = clone(read(before / "CommonForms/Cov_ActivationForm.xml"), "main")
    main_id = re.search(r'<CommonForm uuid="([^"]+)"', main_form)[1]
    write(base / "CommonForms/Cov_Report.xml", main_form.replace("Cov_ActivationForm", "Cov_Report"))
    write(base / "CommonForms/Cov_Report/Ext/Form.xml", form(edition, False))
    main = read(base / "Configuration.xml")
    main = replace(main, f"<Catalog>{catalog}</Catalog>",
                   f"<CommonForm>Cov_Report</CommonForm>\n\t\t\t<Catalog>{catalog}</Catalog>\n\t\t\t"
                   + "\n\t\t\t".join(documents))
    write(base / "Configuration.xml", main)
    role = clone(read(before / "Roles/ОсновнаяРоль.xml"), "role").replace("ОсновнаяРоль", "Cov_Access")
    write(before / "Roles/Cov_Access.xml", role)
    add_member(before, "<Role>ОсновнаяРоль</Role>", "Role", "Cov_Access")
    descriptor = re.sub(r"<Properties>.*?</Properties>", f"""<InternalInfo/>
		<Properties>
			<ObjectBelonging>Adopted</ObjectBelonging>
			<Name>Cov_Report</Name>
			<Comment/>
			<ExtendedConfigurationObject>{main_id}</ExtendedConfigurationObject>
		</Properties>""", clone(main_form, "adoption"), flags=re.S)
    write(before / "CommonForms/Cov_Report.xml", descriptor)
    add_member(before, "<CommonForm>Cov_ActivationForm</CommonForm>", "CommonForm", "Cov_Report")


def add_report_assets(tree, edition):
    write(tree / "CommonForms/Cov_Report/Ext/Form.xml", form(edition, True))
    template = clone(read(tree / "CommonTemplates/Cov_ActivationText.xml"), "schema")
    write(tree / "CommonTemplates/Cov_Schema.xml",
          template.replace("Cov_ActivationText", "Cov_Schema").replace("TextDocument", "DataCompositionSchema"))
    write(tree / "CommonTemplates/Cov_Schema/Ext/Template.xml", schema())
    add_member(tree, "<CommonTemplate>Cov_ActivationText</CommonTemplate>", "CommonTemplate", "Cov_Schema")


def generate(platform, root):
    edition = BUILDS[platform]
    seed = ROOT / "coverage" / platform / "extensions/restructuring/input"
    root.mkdir(parents=True, exist_ok=False)
    base, before = root / "base", root / "before"
    shutil.copytree(seed / "base", base)
    shutil.copytree(seed / "baseline", before)
    add_report_members(base, before, edition, "CovTemplate", 46)
    rights(before, 44)
    conf = before / "Configuration.xml"
    write(conf, replace(read(conf), "<Version>1.2.0.0</Version>", f'<Version>{VERSIONS["before"]}</Version>'))
    for case in ("report", *INDEX_MODES):
        tree = root / case
        shutil.copytree(before, tree)
        path = tree / "Configuration.xml"
        write(path, replace(read(path), f'<Version>{VERSIONS["before"]}</Version>',
                            f"<Version>{VERSIONS[case]}</Version>"))
        if case == "report":
            rights(tree, 46)
            add_report_assets(tree, edition)
        else:
            relative = "InformationRegisters/Cov_Delivery.xml"
            write(tree / relative, register(seed / "update" / relative, INDEX_MODES[case]))
            add_member(tree, "<InformationRegister>Cov_Existing</InformationRegister>",
                       "InformationRegister", "Cov_Delivery")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=BUILDS)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    generate(args.platform, args.destination)
