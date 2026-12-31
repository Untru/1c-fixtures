"""Synthetic issue inputs only. No converter diagnostics or expected output."""
from pathlib import Path
import base64
import re
import struct
import uuid
import zlib

from model_trials import ROOT, form_probe, read_tree

INPUTS = Path(__file__).resolve().parent / "trial_inputs" / "reports"
CONFIG = "src/Configuration/Configuration.mdo"
BUILD = "8.3.27.2214"
FORM = "CommonForms/CovProbe/Ext/Form.xml"


def replace(tree, path, old, new):
    data = tree[path]
    if data.count(old) != 1:
        raise ValueError(f"expected one anchor in {path}")
    return {**tree, path: data.replace(old, new)}


def child(tree, path, kind, snippet):
    end = f"</mdclass:{kind}>".encode()
    return replace(tree, path, end, snippet.encode() + b"\n" + end)


def typed_values(tree, path, kind):
    # The Linux MDO declares the value namespaces once on the object.
    tag = f"<mdclass:{kind} ".encode()
    return replace(tree, path, tag, tag +
                   b'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
                   b'xmlns:core="http://g5.1c.ru/v8/dt/mcore" ')


def predefined_trials(leaf_type, wide):
    # Vary the first leaf independently of its valid siblings at three depths.
    # UnknownType is synthetic. The original type is unknown.
    def rows(tag, start, end):
        return "".join(
            f'<{tag} id="a1000000-0000-4000-8000-{3000+i:012d}"><name>Leaf{i}</name>'
            f'<description>Leaf{i}</description><code>{100+i}</code>'
            f'<type><types>CatalogRef.Probe</types></type></{tag}>'
            for i in range(start, end)
        ) if wide else ""

    nested = rows("content", 0, 4)
    siblings = rows("content", 4, 7)
    items = rows("items", 7, 272)
    return f"""
  <predefined><items id="a1000000-0000-4000-8000-000000001200">
    <name>Root</name><description>Root</description><isFolder>true</isFolder><code>01</code><type/>
    <content id="a1000000-0000-4000-8000-000000001211">
      <name>Group</name><description>Group</description><isFolder>true</isFolder><code>02</code><type/>
      <content id="a1000000-0000-4000-8000-000000001212"><name>Leaf</name>
        <description>Leaf</description><code>03</code><type><types>{leaf_type}</types></type>
      </content>{nested}</content>{siblings}
  </items>{items}</predefined>"""


def plain_cases():
    for kind in ["Catalog", "Document", "DataProcessor", "BusinessProcess", "ChartOfCharacteristicTypes"]:
        base = read_tree(INPUTS / kind)
        path, = [s for s in base if s.endswith("/CovTemplate.mdo")]
        yield "control-" + kind, base
        if kind == "Catalog":
            yield "1111-formatter", {**base, ".settings/com.e1c.g5.v8.dt.formatter.bsl.prefs":
                                      b"eclipse.preferences.version=1\n"}
            yield "1112-search", child(base, CONFIG, "Configuration",
                                       "<defaultSearchForm>CommonForm.Probe</defaultSearchForm>")
            yield "1112-characteristics", child(base, path, kind, """
  <characteristics>
    <characteristicTypes>Catalog.Source.TabularSection.Rows</characteristicTypes>
    <keyField>Catalog.Source.TabularSection.Rows.Attribute.Key</keyField>
    <characteristicValues>Catalog.Target.TabularSection.Rows</characteristicValues>
    <typeField>Catalog.Target.TabularSection.Rows.Attribute.Key</typeField>
    <valueField>Catalog.Target.TabularSection.Rows.Attribute.Value</valueField>
    <multipleValuesKeyField>-1</multipleValuesKeyField>
    <multipleValuesOrderField>-1</multipleValuesOrderField>
  </characteristics>""")
        elif kind == "Document":
            for probe in (False, True):
                value = "" if probe else "<valueField>Value</valueField>"
                label = "1118-value-field" if probe else "control-value-field"
                yield label, child(base, path, kind, f"""
  <characteristics><keyField>Key</keyField><objectField>Ref</objectField>
    <typeField>Property</typeField>{value}</characteristics>""")
        elif kind == "ChartOfCharacteristicTypes":
            for label, leaf_type, wide in [
                ("control-1118-typed-folders", "CatalogRef.Probe", False),
                ("control-1118-typed-wide", "CatalogRef.Probe", True),
                ("1118-unknown-type", "UnknownType", False),
                ("1118-unknown-type-wide", "UnknownType", True),
            ]:
                yield label, child(base, path, kind, predefined_trials(leaf_type, wide))
            yield "1118-predefined", child(base, path, kind, """
  <predefined><items id="a1000000-0000-4000-8000-000000001200">
    <name>Row</name><isFolder>true</isFolder>
    <content id="a1000000-0000-4000-8000-000000001211"><name>Group</name><isFolder>true</isFolder>
      <content id="a1000000-0000-4000-8000-000000001212"><name>Entry</name>
        <type><types>Boolean</types></type></content></content>
  </items></predefined>""")
        else:
            for probe in (False, True):
                if kind == "DataProcessor":
                    fragment = '<fillValue xsi:type="core:UndefinedValue"/>' if probe else ""
                    label = "1118-fill"
                else:
                    parameter = """<choiceParameters><name>Filter.Kind</name>
      <value xsi:type="core:ReferenceValue"><value>Enum.Kind.EnumValue.Test</value></value>
    </choiceParameters>""" if probe else ""
                    fragment = f"""<attributes uuid="b1000000-0000-4000-8000-000000001201">
      <name>Flag</name><type><types>Boolean</types></type>{parameter}
    </attributes>"""
                    label = "1112-choice"
                source = typed_values(base, path, kind) if probe else base
                yield label if probe else "control-" + label, child(source, path, kind, f"""
  <tabularSections uuid="a1000000-0000-4000-8000-000000001201">
    <name>Rows</name>{fragment}
  </tabularSections>""")


    # Explicit section-level data must never be silently dropped when
    # consuming a default UndefinedValue from a sparse EDT descriptor.
    base = read_tree(INPUTS / "DataProcessor")
    path, = [s for s in base if s.endswith("/CovTemplate.mdo")]
    base = typed_values(base, path, "DataProcessor")
    yield "1118-fill-nondefault", child(base, path, "DataProcessor", """
  <tabularSections uuid="a1000000-0000-4000-8000-000000001201">
    <name>Rows</name>
    <fillValue xsi:type="core:BooleanValue">
      <value>true</value>
    </fillValue>
  </tabularSections>""")


def _trial_id(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:1c-fixtures:trials:" + key))


def _produced_types(owner, tags=("objectType", "rowType")):
    entries = "".join(
        f'<{tag} typeId="{_trial_id(owner + tag)}" valueTypeId="{_trial_id(owner + tag + "-value")}"/>'
        for tag in tags
    )
    return f"<producedTypes>{entries}</producedTypes>"


def _add_edt_owner(tree, kind, name, descriptor, *, append=False):
    collection = kind[0].lower() + kind[1:] + "s"
    entry = f"<{collection}>{kind}.{name}</{collection}>".encode()
    # Source and Target follow the existing catalog. Other dependencies
    # precede the owner that refers to them in Configuration.mdo.
    if append:
        end = b"</mdclass:Configuration>"
        tree = replace(tree, CONFIG, end, entry + end)
    else:
        end = b"</languages>"
        tree = replace(tree, CONFIG, end, end + b"\n  " + entry)
    tree[f"src/{kind}s/{name}/{name}.mdo"] = descriptor.encode()
    return tree


def _add_edt_catalog(tree, name, *, rows=False):
    path = INPUTS / "Catalog/src/Catalogs/CovTemplate/CovTemplate.mdo"
    descriptor = path.read_bytes().decode().replace("CovTemplate", name)
    # Clone the catalog with separate object and generated type identities.
    descriptor = re.sub(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",
                        lambda match: _trial_id(name + match[0]), descriptor)
    if rows:
        attributes = "".join(
            f'<attributes uuid="{_trial_id(name + field)}"><name>{field}</name>'
            '<type><types>Boolean</types></type></attributes>'
            for field in ("Key", "Value")
        )
        section = (f'<tabularSections uuid="{_trial_id(name)}">{_produced_types(name)}'
                   f'<name>Rows</name>{attributes}</tabularSections>')
        descriptor = descriptor.replace("</mdclass:Catalog>", section + "</mdclass:Catalog>")
    return _add_edt_owner(tree, "Catalog", name, descriptor, append=rows)


def bootstrap_cases():
    """Complete the standalone EDT projects while retaining the original PMF and case order."""
    for label, tree in plain_cases():
        if label in ("1118-unknown-type", "1118-unknown-type-wide",
                     "1118-fill-nondefault", "1118-predefined"):
            continue
        path, = [p for p in tree if p.endswith("/CovTemplate.mdo")]
        if label == "1112-search":
            form = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<mdclass:CommonForm xmlns:mdclass="http://g5.1c.ru/v8/dt/metadata/mdclass" '
                    f'uuid="{_trial_id("commonform")}"><name>Probe</name>'
                    '<formType>Managed</formType></mdclass:CommonForm>')
            tree = _add_edt_owner(tree, "CommonForm", "Probe", form)
        elif label == "1112-characteristics":
            for name in ("Source", "Target"):
                tree = _add_edt_catalog(tree, name, rows=True)
        elif label in ("control-value-field", "1118-value-field"):
            tree = dict(tree)
            tree[path] = re.sub(
                rb"(<(?:object|key|type|value)Field>)(Ref|Key|Property|Value)<",
                lambda m: m[1] + f"0:{_trial_id(m[2].decode())}<".encode(), tree[path],
            )
        elif label in ("control-1118-fill", "1118-fill", "control-1112-choice", "1112-choice"):
            rows = b"<name>Rows</name>"
            tree = replace(tree, path, rows, _produced_types("trial").encode() + rows)
            if label == "1112-choice":
                types = _produced_types("Kind", ("refType", "managerType", "listType"))
                enum = f"""<?xml version="1.0" encoding="UTF-8"?>
<mdclass:Enum xmlns:mdclass="http://g5.1c.ru/v8/dt/metadata/mdclass" uuid="{_trial_id('Kind')}">
{types}
<name>Kind</name><enumValues uuid="{_trial_id('Test')}"><name>Test</name></enumValues></mdclass:Enum>"""
                tree = _add_edt_owner(tree, "Enum", "Kind", enum)
        elif label in ("control-1118-typed-folders", "control-1118-typed-wide"):
            tree = _add_edt_catalog(tree, "Probe")
        yield label, tree


def chart_bootstrap_cases():
    """Hierarchical charts with matching owner and leaf types for first application."""
    projects = dict(bootstrap_cases())
    kind = "ChartOfCharacteristicTypes"
    path = "src/ChartsOfCharacteristicTypes/CovTemplate/CovTemplate.mdo"

    def hierarchical(label):
        anchor = b"<foldersOnTop>true</foldersOnTop>"
        return replace(projects[label], path, anchor, b"<hierarchical>true</hierarchical>\n  " + anchor)

    control = hierarchical("control-" + kind)
    yield "control-1140-string-empty", control

    # Copy the complete String(10) declaration, including its qualifiers, to the leaf.
    string_type, = re.findall(rb"<type>.*?</type>", control[path], re.DOTALL)
    tree = child(control, path, kind, predefined_trials("String", False))
    yield "1140-string-folders", replace(tree, path, b"<type><types>String</types></type>", string_type)

    for size in ("folders", "wide"):
        tree = hierarchical("control-1118-typed-" + size)
        yield "1140-ref-" + size, replace(tree, path, string_type, b"<type><types>CatalogRef.Probe</types></type>")


def mixed_chart_case():
    """EDT conversion only: three reference kinds in one nested predefined folder."""
    chart = dict(chart_bootstrap_cases())["control-1140-string-empty"]
    kind = "ChartOfCharacteristicTypes"
    path = "src/ChartsOfCharacteristicTypes/CovTemplate/CovTemplate.mdo"
    members = (("Product", "CatalogRef.Product"),
               ("Property", "ChartOfCharacteristicTypesRef.Property"),
               ("Account", "ChartOfAccountsRef.Account"))
    types = "".join(f"<types>{ref}</types>" for _, ref in members)
    original, = re.findall(rb"<type>.*?</type>", chart[path], re.DOTALL)
    chart = replace(chart, path, original, f"<type>{types}</type>".encode())
    leaves = "".join(f"""
        <content id="{_trial_id(name)}">
          <name>{name}</name><description>{name}</description><code>0{i}</code>
          <type><types>{ref}</types></type>
        </content>""" for i, (name, ref) in enumerate(members, 3))
    return child(chart, path, kind, f"""
  <predefined>
    <items id="{_trial_id("Root")}">
      <name>Root</name><description>Root</description><isFolder>true</isFolder><code>01</code><type/>
      <content id="{_trial_id("Group")}">
        <name>Group</name><description>Group</description><isFolder>true</isFolder><code>02</code><type/>
        {leaves}
      </content>
    </items>
  </predefined>""")


def extension_base(tree):
    return {".project": tree[".project"], "DT-INF/PROJECT.PMF": tree["PROJECT.PMF"],
            CONFIG: tree["Configuration.mdo"]}


def extension_cases():
    tree = read_tree(INPUTS / "extension")
    base = extension_base(tree)
    yield "control-extension", base
    yield "1122-implicit", replace(base, CONFIG,
        b"<configurationExtensionPurpose>Customization</configurationExtensionPurpose>", b"")
    for label, flag in [("1113", "commandInterface"), ("1114", "logo")]:
        marker = b"<defaultRunMode>Checked</defaultRunMode>"
        yield label + "-Extended", replace(base, CONFIG, marker, marker + (
            f"\n    <{flag}>Extended</{flag}>").encode())
    for label, flags in [
        ("1113-interfaces", ["sessionModule", "commandInterface", "mainSectionCommandInterface"]),
        ("1114-images", ["logo", "splash"]),
    ]:
        states = "".join(f"<{key}>Extended</{key}>" for key in flags)
        yield label, replace(base, CONFIG, b"<defaultLanguage>Checked",
            states.encode() + b"<defaultLanguage>Checked")
    for kind, name, file in [
        ("CommonModule", "ProbeModule", "Module"),
        ("Catalog", "ProbeCatalog", "Catalog"),
        ("Document", "ProbeDocument", "Document"),
        ("InformationRegister", "ProbeSparseHistory", "Register"),
    ]:
        tag = kind[0].lower() + kind[1:] + "s"
        path = f"src/{kind}s/{name}/{name}.mdo"
        src = child(base, CONFIG, "Configuration", f"  <{tag}>{kind}.{name}</{tag}>")
        src[path] = tree[file + ".mdo"]
        yield ("1116-sparse" if file == "Register" else "control-" + file + "-adopted"), src
        if kind == "CommonModule":
            implicit = replace(src, path,
                b' extendedConfigurationObject="22222222-2222-4222-8222-222222222222"', b'')
            yield "1121-no-base", implicit
            implicit = replace(implicit, path,
                b"<extendedConfigurationObject>Checked</extendedConfigurationObject>",
                b"<synonym>Extended</synonym><global>Checked</global><clientManagedApplication>Checked</clientManagedApplication>")
            implicit = replace(implicit, path, b"<objectBelonging>",
                b"<synonym><key>ru</key><value>Probe</value></synonym><objectBelonging>")
            implicit = replace(implicit, path, b"</extension>",
                b"<serverCall>Checked</serverCall><returnValuesReuse>Checked</returnValuesReuse></extension>")
            yield "1121-implicit", replace(implicit, path, b"</mdclass:CommonModule>",
                b"<returnValuesReuse>DuringSession</returnValuesReuse></mdclass:CommonModule>")
        elif kind == "Catalog":
            checked = replace(src, path, b"<predefined>Extended", b"<predefined>Checked")
            member = b"<name>ProbeMember</name>"
            yield "1120-predefined", replace(checked, path, member, member + b"""
        <extension xsi:type="mdclassExtension:PredefinedItemExtension">
          <state>AdoptedCheck</state>
        </extension>""")
        elif kind == "Document":
            for controlled in (False, True):
                flags = """<extension xsi:type="mdclassExtension:BasicFeatureExtension">
        <synonym>Extended</synonym><choiceForm>Extended</choiceForm>
      </extension>""" if controlled else ""
                yield "1120-owned" if controlled else "control-1120-owned", child(src, path, kind, f"""
  <tabularSections uuid="d1000000-0000-4000-8000-000000001231"
      extendedConfigurationObject="b1000000-0000-4000-8000-000000001231">
    <name>Rows</name><objectBelonging>Adopted</objectBelonging>
    <extension xsi:type="mdclassExtension:MdObjectExtension">
      <extendedConfigurationObject>Checked</extendedConfigurationObject>
    </extension>
    <attributes uuid="d1000000-0000-4000-8000-000000001232">
      <name>ProbeAmount</name>
      <synonym><key>ru</key><value>Probe amount</value></synonym>{flags}
      <type><types>Number</types><numberQualifiers><precision>10</precision></numberQualifiers></type>
    </attributes>
  </tabularSections>""")


def implicit_adoption_cases():
    """Vary the top-level binding only. Nested adopted attributes keep their own IDs."""
    tree = read_tree(INPUTS / "extension")
    base = extension_base(tree)
    for kind in ("Catalog", "Document", "Report"):
        name = "Probe" + kind
        tag = kind.lower() + "s"
        path = f"src/{kind}s/{name}/{name}.mdo"
        src = child(base, CONFIG, "Configuration", f"  <{tag}>{kind}.{name}</{tag}>")
        descriptor = tree[kind + ".mdo"]
        label = "1121-" + kind.lower()
        yield label + "-explicit", {**src, path: descriptor}
        implicit = re.sub(rb' extendedConfigurationObject="[^"]+"', b"", descriptor, count=1)
        implicit = implicit.replace(b"<extendedConfigurationObject>Checked</extendedConfigurationObject>",
                                    b"", 1)
        yield label + "-implicit", {**src, path: implicit}


def containers():
    """Change only the configinfo header in the small fixed donor."""
    path = ROOT / "8.3.27.2342/extensions/basic/variants/CovTemplate.cfe.b64"
    raw = base64.b64decode(path.read_bytes())
    index = raw[47:47 + int(raw[18:26], 16)]
    offset, = [pos for name, pos, _ in struct.iter_unpack("<III", index)
               if raw[name + 51:name + 71] == "configinfo".encode("utf-16-le")]
    size = int(raw[offset + 2:offset + 10], 16)
    capacity = int(raw[offset + 11:offset + 19], 16)
    start = offset + 31
    body = zlib.decompress(raw[start:start + size], -15)
    old = b"{216,0,\r\n{80327,0}"
    if body.count(old) != 1 or raw[offset + 20:offset + 28] != b"7fffffff":
        raise ValueError("unexpected configinfo donor")
    yield "control-216", raw
    feature = b"{544c1f2f-77ae-4cc4-ab6b-ce73c2b11176}"
    for name, field in [
        ("1108-217", b"{217,0,\r\n{80327,1," + feature + b"}"),
        ("1108-80314", b"{217,0,\r\n{80314,1," + feature + b"}"),
        ("1108-80317", b"{217,0,\r\n{80317,1," + feature + b"}"),
        ("1109-80317", b"{216,0,\r\n{80317,0}"),
    ]:
        codec = zlib.compressobj(9, wbits=-15)
        changed = codec.compress(body.replace(old, field)) + codec.flush()
        if len(changed) > capacity:
            raise ValueError("configinfo no longer fits a single page")
        yield name, (raw[:offset+2] + f"{len(changed):08x}".encode()
                     + raw[offset+10:start] + changed.ljust(capacity, b"\0")
                     + raw[start + capacity:])



def bound_columns(build, column=None, *, tree=False):
    base = form_probe(build, "Table")
    field = form_probe(build, "InputField")[FORM].decode().split("<ChildItems>")[1].split("</ChildItems>")[0]
    fields = []
    for name, member, first in [("EditorOwner", "Owner", 14), ("EditorItem", "Item", 17)]:
        if column is None:
            name = "RowsOwner" if member == "Owner" else "RowsOwnerItem"
        control = field.replace("Probe", name)
        for offset in range(3):
            control = control.replace(f'id="{offset+1}"', f'id="{first+offset}"')
        link = f"""<ChoiceParameterLinks>
          <xr:Link><xr:Name>Filter.Owner</xr:Name>
            <xr:DataPath xsi:type="xs:string">Items.Probe.CurrentData.{column}</xr:DataPath>
            <xr:ValueChange>DontChange</xr:ValueChange></xr:Link>
        </ChoiceParameterLinks>""" if column is not None and member == "Item" else ""
        fields.append(control.replace("<ContextMenu ", f"<DataPath>Rows.{member}</DataPath>{link}<ContextMenu "))
    tag = b'<Table name="Probe" id="1">'
    representation = b"<Representation>Tree</Representation>" if tree else b""
    base = replace(base, FORM, tag, tag + representation + b"<DataPath>Rows</DataPath>")
    base = replace(base, FORM, b"</Table>", ("<ChildItems>" + "".join(fields) + "</ChildItems></Table>").encode())
    columns = "".join(f"""<Column name="{member}" id="{i}">
        <Type><v8:Type>xs:string</v8:Type><v8:StringQualifiers><v8:Length>0</v8:Length>
        <v8:AllowedLength>Variable</v8:AllowedLength></v8:StringQualifiers></Type></Column>"""
        for i, member in enumerate(("Owner", "Item"), 2))
    kind = "ValueTree" if tree else "ValueTable"
    return replace(base, FORM, b"<Attributes/>", f"""<Attributes><Attribute name="Rows" id="1">
      <Type><v8:Type>v8:{kind}</v8:Type></Type><Columns>{columns}</Columns></Attribute></Attributes>""".encode())


def add_form_owner(src, build, kind, name="CovTemplate"):
    donor = ROOT / ("8.5.1.1150" if build == "8.5.1.1150" else "8.3.27.2342")
    folder = kind + ("es" if kind == "BusinessProcess" else "s")
    path = f"{folder}/{name}.xml"
    src = {**src, path: (donor / folder.lower() / "native" / path).read_bytes()}
    return declare_owner(src, kind, name)


def declare_owner(src, kind, name):
    declaration = f"<{kind}>{name}</{kind}></ChildObjects>".encode()
    return replace(src, "Configuration.xml", b"</ChildObjects>", declaration)


def reference_form(build, kind, member):
    src = bound_columns(build, tree=kind == "Catalog")
    owner = "CovHierarchical_true" if member == "Parent" else "CovTemplate"
    src = add_form_owner(src, build, kind, owner)
    if kind == "BusinessProcess":
        donor = ROOT / ("8.5.1.1150" if build == "8.5.1.1150" else "8.3.27.2342")
        task = "Tasks/CovTask.xml"
        src[task] = (donor / "businessprocesses/native" / task).read_bytes()
        src = declare_owner(src, "Task", "CovTask")
    xml = src[FORM].decode()
    tag = '<Column name="Owner" id="2">'
    start = xml.index(tag) + len(tag)
    typed = f"<Type><v8:Type>cfg:{kind}Ref.{owner}</v8:Type></Type>"
    xml = xml[:start] + typed + xml[xml.index("</Column>", start):]
    xml = xml.replace("Rows.Owner</DataPath>", f"Rows.Owner.{member}</DataPath>")
    src[FORM] = xml.replace('RowsOwner"', f'RowsOwner{member}"').encode()
    return src


def document_field(build, member):
    src = add_form_owner(form_probe(build, "Table"), build, "Document")
    src = add_form_owner(src, build, "DataProcessor")
    section = b"""<ChildObjects><TabularSection uuid="e7000000-0022-4000-8000-000000000101">
      <InternalInfo>
        <xr:GeneratedType name="DataProcessorTabularSection.CovTemplate.Rows" category="TabularSection">
          <xr:TypeId>ec000000-0022-4000-8000-000000000101</xr:TypeId>
          <xr:ValueId>ec000000-0022-4000-8000-000000000102</xr:ValueId></xr:GeneratedType>
        <xr:GeneratedType name="DataProcessorTabularSectionRow.CovTemplate.Rows" category="TabularSectionRow">
          <xr:TypeId>ec000000-0022-4000-8000-000000000103</xr:TypeId>
          <xr:ValueId>ec000000-0022-4000-8000-000000000104</xr:ValueId></xr:GeneratedType>
      </InternalInfo><Properties><Name>Rows</Name><FillChecking>DontCheck</FillChecking>
        <LineNumberLength>5</LineNumberLength></Properties><ChildObjects>
      <Attribute uuid="e7000000-0022-4000-8000-000000000102">
      <Properties><Name>Doc</Name><Type><v8:Type>cfg:DocumentRef.CovTemplate</v8:Type></Type>
        <FillChecking>DontCheck</FillChecking></Properties>
      </Attribute></ChildObjects></TabularSection></ChildObjects>"""
    src = replace(src, "DataProcessors/CovTemplate.xml", b"<ChildObjects/>", section)
    src = table_field(src, build, "CheckBoxField", "RowsDoc" + member, "Object.Rows", "Doc." + member)
    fields = b"""<Attributes><Attribute name="Object" id="1">
      <Type><v8:Type>cfg:DataProcessorObject.CovTemplate</v8:Type></Type>
      <MainAttribute>true</MainAttribute></Attribute></Attributes>"""
    return replace(src, FORM, b"<Attributes/>", fields)


def _boolean_attribute(name, suffix):
    return f"""<Attribute uuid="e7000000-0022-4000-8000-00000000010{suffix}">
      <Properties><Name>{name}</Name><Type><v8:Type>xs:boolean</v8:Type></Type></Properties>
      </Attribute>"""


def saved_processor_field(build):
    src = add_form_owner(form_probe(build, "InputField"), build, "DataProcessor")
    attrs = _boolean_attribute("Период", 0) + _boolean_attribute("Flag", 1)
    src = replace(src, "DataProcessors/CovTemplate.xml", b"<ChildObjects/>",
                  ("<ChildObjects>" + attrs + "</ChildObjects>").encode())
    typed = "<Type><v8:Type>cfg:DataProcessorObject.CovTemplate</v8:Type></Type>"
    fields = f"""<Attributes><Attribute name="Объект" id="1">{typed}
      <MainAttribute>true</MainAttribute><Save><Field>Объект.Период</Field>
      <Field>Объект.Flag</Field></Save></Attribute><Attribute name="Другой" id="2">
      {typed}</Attribute></Attributes>"""
    src = replace(src, FORM, b"<ContextMenu ", "<DataPath>Другой.Период</DataPath><ContextMenu ".encode())
    return replace(src, FORM, b"<Attributes/>", fields.encode())


def form_owner_cases(build=BUILD):
    """Vary the owner, attribute UUID and name independently of the editor name."""
    other = "CovExplanation_Cov"
    src = add_form_owner(saved_processor_field(build), build, "DataProcessor", other)
    src[FORM] = src[FORM].replace(b"Probe", "Период".encode())
    attrs, = re.findall(rb"<Attributes>.*?</Attributes>", src[FORM], re.DOTALL)
    for mode, suffix, name in (("distinct", 5, "Период"), ("shared", 0, "Период"),
                               ("shared-renamed", 0, "СвойПериод")):
        member = f"""<ChildObjects><Attribute uuid="e7000000-0022-4000-8000-00000000010{suffix}">
          <Properties><Name>{name}</Name><Type><v8:Type>xs:boolean</v8:Type></Type></Properties>
        </Attribute></ChildObjects>"""
        pair = replace(src, f"DataProcessors/{other}.xml", b"<ChildObjects/>", member.encode())
        for owner in ("CovTemplate", other):
            binding = "Объект." + (name if owner == other else "Период")
            tree = replace(pair, FORM, "Другой.Период".encode(), binding.encode())
            fields = f"""<Attributes><Attribute name="Объект" id="1">
              <Type><v8:Type>cfg:DataProcessorObject.{owner}</v8:Type></Type>
              <MainAttribute>true</MainAttribute><Save><Field>{binding}</Field></Save>
            </Attribute></Attributes>"""
            yield f"1147-{mode}-{owner}", replace(tree, FORM, attrs, fields.encode())


def form_command_bar_owner_cases(build=BUILD):
    """Bind the root command bar and the editor to the same processor member."""
    forms = dict(form_owner_cases(build))
    for owner in ("CovTemplate", "CovExplanation_Cov"):
        src = forms[f"1147-shared-renamed-{owner}"]
        binding, = re.findall(rb"<DataPath>(.*?)</DataPath>", src[FORM])
        bar = f"""<AutoCommandBar name="FormCommandBar" id="-1"><ChildItems>
          <Button name="Bind" id="4"><Type>CommandBarButton</Type>
            <DataPath>{binding.decode()}</DataPath>
            <ExtendedTooltip name="BindExtendedTooltip" id="5"/>
          </Button>
        </ChildItems></AutoCommandBar>"""
        shared = replace(src, FORM, b'<AutoCommandBar name="FormCommandBar" id="-1"/>', bar.encode())
        yield f"1172-shared-renamed-{owner}", shared
        yield f"1172-distinct-{owner}", replace(
            shared, "DataProcessors/CovExplanation_Cov.xml",
            b"e7000000-0022-4000-8000-000000000100", b"e7000000-0022-4000-8000-000000000105")


def form_column_owner_cases(build=BUILD):
    """Keep section and generated type IDs distinct while varying only the document column ID."""
    other = "CovExplanation_Cov"
    path = f"DataProcessors/{other}.xml"
    src = add_form_owner(document_field(build, "Posted"), build, "DataProcessor", other)
    section, = re.findall(rb"<ChildObjects><TabularSection .*?</TabularSection></ChildObjects>",
                          src["DataProcessors/CovTemplate.xml"], re.DOTALL)
    second = (section.replace(b".CovTemplate.Rows", f".{other}.Rows".encode())
              .replace(b"ec000000-", b"ec111111-")
              .replace(b"e7000000-0022-4000-8000-000000000101", b"e7000000-0022-4000-8000-000000000201")
              .replace(b"<Name>Doc</Name>", b"<Name>Owner</Name>"))
    src = replace(src, path, b"<ChildObjects/>", second)
    src = replace(src, FORM, b"DataProcessorObject.CovTemplate", f"DataProcessorObject.{other}".encode())
    src = replace(src, FORM, b"Object.Rows.Doc.Posted", b"Object.Rows.Owner.Posted")
    yield "1147-column-distinct", replace(src, path, b"e7000000-0022-4000-8000-000000000102",
                                          b"e7000000-0022-4000-8000-000000000202")
    yield "1147-column-shared", src


def form_composite_owner_cases(build=BUILD):
    """Add a scalar alternative to the single processor type, with and without a saved field."""
    src = dict(form_owner_cases(build))["1147-shared-renamed-CovExplanation_Cov"]
    src = replace(src, FORM, b"</v8:Type>", b"</v8:Type><v8:Type>xs:string</v8:Type>")
    yield "1147-composite-with-save", src
    save = "<Save><Field>Объект.СвойПериод</Field></Save>".encode()
    yield "1147-composite-no-save", replace(src, FORM, save, b"")


def form_ambiguous_owner_cases(build=BUILD):
    """Both candidate processors declare the same UUID under different member names."""
    for label, tree in form_composite_owner_cases(build):
        yield label.replace("composite", "ambiguous"), replace(
            tree, FORM, b"xs:string", b"cfg:DataProcessorObject.CovTemplate")


def form_linked_owner_cases(build=BUILD):
    """Share the processor link ID, the target catalog field ID, or both."""
    owners = {"CovTemplate": "Begin", "CovExplanation_Cov": "End"}
    forms = dict(form_owner_cases(build))
    src = forms["1147-shared-CovTemplate"]
    donor = (ROOT / build / "combined/native/Catalogs/CovBindingProducts.xml").read_bytes()
    children, = re.findall(rb"<ChildObjects>.*?</ChildObjects>", donor, re.DOTALL)
    children = children.replace(b"cfg:CatalogRef.CovBindingUnits", b"xs:boolean")
    for name, field in owners.items():
        src = add_form_owner(src, build, "Catalog", name)
        path = f"Catalogs/{name}.xml"
        if name == "CovExplanation_Cov":
            # The donors reuse the processor's object and generated type IDs.
            src[path] = re.sub(rb"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}",
                               lambda m: _trial_id("catalog-" + m[0].decode()).encode(), src[path])
        src = replace(src, path, b"<ChildObjects/>", children.replace(b"UnitOfMeasure", field.encode()))
        processor = f"DataProcessors/{name}.xml"
        src = replace(src, processor, "<Name>Период</Name>".encode(), b"<Name>Link</Name>")
        src[processor] = src[processor].replace(b"xs:boolean", f"cfg:CatalogRef.{name}".encode(), 1)

    first = replace(src, "Catalogs/CovExplanation_Cov.xml", b"70c725c6-", b"70c725d6-")
    second = replace(src, "DataProcessors/CovExplanation_Cov.xml", b"e7000000-", b"e700000a-")
    for mode, pair in (("both", src), ("first", first), ("second", second)):
        for owner, field in owners.items():
            form = forms[f"1147-shared-{owner}"][FORM]
            tree = replace({**pair, FORM: form}, FORM, "<Save><Field>Объект.Период</Field></Save>".encode(), b"")
            yield f"1147-linked-{mode}-{owner}", replace(
                tree, FORM, "Объект.Период".encode(), f"Объект.Link.{field}".encode())


def form_uppercase_owner_cases(build=BUILD):
    """Keep both named bindings unchanged while uppercasing only the two field UUIDs."""
    forms = dict(form_owner_cases(build))
    owners = ("CovTemplate", "CovExplanation_Cov")
    for mode, suffix in (("distinct", 5), ("shared-renamed", 0)):
        for owner in owners:
            tree = forms[f"1147-{mode}-{owner}"]
            for name, digit in zip(owners, (0, suffix)):
                uid = f"e7000000-0022-4000-8000-00000000010{digit}".encode()
                tree = replace(tree, f"DataProcessors/{name}.xml", uid, uid.upper())
            yield f"1147-uppercase-{mode}-{owner}", tree


def _table_editor(build, kind, name, path):
    child = form_probe(build, kind)[FORM].decode().split("<ChildItems>")[1].split("</ChildItems>")[0]
    for offset in range(3):
        child = child.replace(f'id="{offset+1}"', f'id="{21+offset}"')
    return child.replace("Probe", name).replace("<ContextMenu ", f"<DataPath>{path}</DataPath><ContextMenu ")


def table_field(src, build, kind, name, root, member, representation=""):
    child = _table_editor(build, kind, name, f"{root}.{member}")
    src[FORM] = src[FORM].replace(b"Probe", b"Rows")
    tag = b'<Table name="Rows" id="1">'
    src = replace(src, FORM, tag, tag + f"{representation}<DataPath>{root}</DataPath>".encode())
    return replace(src, FORM, b"</Table>", ("<ChildItems>" + child + "</ChildItems></Table>").encode())


def reference_cases(build):
    for kind, members in [("BusinessProcess", ["Number", "Date", "Ref"]),
                          ("Catalog", ["Ref", "Parent", "Predefined", "PredefinedDataName"])]:
        for member in members:
            yield f"{kind}-{member}", reference_form(build, kind, member)
    for member in ("Posted", "DeletionMark"):
        yield f"Document-{member}", document_field(build, member)
    yield "Save-Owner", saved_processor_field(build)


def register_form(build, member, *, current_editor=True):
    """A nonperiodic record set with a table and a localized field editor."""
    src = form_probe(build, "Table")
    reg = "InformationRegisters/CovTemplate.xml"
    donor = ROOT / ("8.5.1.1150" if build == "8.5.1.1150" else "8.3.27.2342")
    src[reg] = (donor / "informationregisters/native" / reg).read_bytes()
    src = replace(src, reg, b"<WriteMode>Independent</WriteMode>",
                  b"<WriteMode>RecorderSubordinate</WriteMode>")
    src = replace(src, "Configuration.xml", b"</ChildObjects>",
                  b"<InformationRegister>CovTemplate</InformationRegister></ChildObjects>")
    kind = "InputField" if member == "LineNumber" else "CheckBoxField"
    name = "RowsНомерСтроки" if member == "LineNumber" else "RowsАктивность"
    src = table_field(src, build, kind, name, "Rows", member, "<Representation>List</Representation>")
    src = replace(src, FORM, b"<Attributes/>", b"""<Attributes><Attribute name="Rows" id="1">
      <Type><v8:Type>cfg:InformationRegisterRecordSet.CovTemplate</v8:Type></Type>
      </Attribute></Attributes>""")
    if not current_editor:
        return src
    # A second editor outside the table addresses the current row through Items.
    current = src[FORM].decode().split("<ChildItems>")[2].split("</ChildItems>")[0]
    current = current.replace("Rows." + member, "Items.Rows.CurrentData." + member)
    current = current.replace(name, "Current" + member)
    for offset in range(3):
        current = current.replace(f'id="{21+offset}"', f'id="{51+offset}"')
    return replace(src, FORM, b"</Table>", b"</Table>" + current.encode())


def fresh_form_cases(build=BUILD):
    """Complete source trees for fresh builds of the #1110 and #1117 form bindings."""
    yield "1110-number", reference_form(build, "BusinessProcess", "Number")
    yield "1117-parent", reference_form(build, "Catalog", "Parent")
    yield "1117-posted", document_field(build, "Posted")
    yield "1117-active-alone", register_form(build, "Active", current_editor=False)

    # Both processors share Период's UUID, but each has its own Flag.
    owner = "DataProcessors/CovExplanation_Cov.xml"
    src = dict(form_owner_cases(build))["1147-shared-CovExplanation_Cov"]
    src = replace(src, owner, b"</ChildObjects>", _boolean_attribute("Flag", 9).encode() + b"</ChildObjects>")
    yield "1117-period-save", replace(src, FORM, b"</Save>", "<Field>Объект.Flag</Field></Save>".encode())

    picture = "CommonPictures/CovTemplate.xml"
    editor = _table_editor(build, "PictureField", "RowsOwner", "Object.Rows.Owner")
    editor = editor.replace("</DataPath>", "</DataPath><TitleLocation>None</TitleLocation>"
                            "<EditMode>EnterOnInput</EditMode><ValuesPicture>"
                            "<xr:Ref>CommonPicture.CovTemplate</xr:Ref>"
                            "<xr:LoadTransparent>false</xr:LoadTransparent></ValuesPicture>")
    for label, src in form_column_owner_cases(build):
        old, = re.findall(rb"<CheckBoxField .*?</CheckBoxField>", src[FORM], re.DOTALL)
        src = replace(src, FORM, old, editor.strip().encode())
        src[picture] = (ROOT / build / "combined/native" / picture).read_bytes()
        src = declare_owner(src, "CommonPicture", "CovTemplate")
        src = replace(src, owner, b"<v8:Type>cfg:DocumentRef.CovTemplate</v8:Type>",
                      b"<v8:Type>xs:decimal</v8:Type><v8:NumberQualifiers><v8:Digits>3</v8:Digits>"
                      b"<v8:FractionDigits>0</v8:FractionDigits><v8:AllowedSign>Nonnegative</v8:AllowedSign>"
                      b"</v8:NumberQualifiers>")
        mode = label.removeprefix("1147-column-")
        yield f"1117-picture-{mode}", src
        if mode == "shared":
            yield "1117-picture-shadow", replace(src, "DataProcessors/CovTemplate.xml",
                                                 b"<Name>Doc</Name>", b"<Name>RowsOwner</Name>")


def movement_form(build, member):
    """Bind the table to a register reached through the recorder document."""
    src = read_tree(ROOT / build / "corpus-recordset-references/native")
    src.update((path, data) for path, data in register_form(build, member).items()
               if path.startswith("CommonForms/"))
    anchor = b"<Document>CovRecorder</Document>"
    src = replace(src, "Configuration.xml", anchor, b"<CommonForm>CovProbe</CommonForm>\r\n\t\t\t" + anchor)
    src = replace(src, FORM, b'<Attribute name="Rows"', b'<Attribute name="Object"')
    src = replace(src, FORM, b"cfg:InformationRegisterRecordSet.CovTemplate",
                  b"cfg:DocumentObject.CovRsRecorder")
    src[FORM] = src[FORM].replace(b"<DataPath>Rows", b"<DataPath>Object.RegisterRecords.CovRsBeta")
    return src


def form_cases(build=BUILD):
    yield "control-1117-record-line", register_form(build, "LineNumber")
    yield "1117-record-active", register_form(build, "Active")
    yield "control-1110-bound-table", bound_columns(build)
    yield "control-1117-bound-tree", bound_columns(build, tree=True)
    yield "control-1110-member", bound_columns(build, "Owner")
    yield "1110-alias", bound_columns(build, "EditorOwner")
    nested = bound_columns(build, "EditorOwner")
    nested = replace(nested, FORM, b'<Table name="Probe"',
                     b'<UsualGroup name="Panel" id="30"><ChildItems><Table name="Probe"')
    yield "1110-group", replace(nested, FORM, b"</Table>", b"</Table></ChildItems></UsualGroup>")
    yield "1110-foreign", bound_columns(build, "Unrelated")
    for label, element, path in [
        ("1110-input", "InputField", "Rows.RowsNumber"),
        ("1117-input", "InputField", "Rows.RowsParent"),
        ("1117-check", "CheckBoxField", "Object.Rows.RowsPosted"),
        ("1117-active", "CheckBoxField", "RecordSet.RecordSetActive"),
        ("1117-picture", "PictureField", "Object.Rows.RowsImage"),
    ]:
        base = form_probe(build, element)
        root = path.split(".")[0]
        attribute = f'<Attributes><Attribute name="{root}" id="1"><Type><v8:Type>v8:ValueTable</v8:Type></Type></Attribute></Attributes>'
        base = replace(base, FORM, b"<Attributes/>", attribute.encode())
        yield "control-" + label, base
        yield label, replace(base, FORM, b"<ContextMenu ", f"<DataPath>{path}</DataPath><ContextMenu ".encode())

    base = form_probe(build, "InputField")
    yield "control-link", base
    yield "1110-link", replace(base, FORM, b"<ContextMenu ", b"""<ChoiceParameterLinks>
    <xr:Link><xr:Name>Filter.Owner</xr:Name>
      <xr:DataPath xsi:type="xs:string">Items.Rows.CurrentData.Owner</xr:DataPath>
      <xr:ValueChange>DontChange</xr:ValueChange></xr:Link>
    </ChoiceParameterLinks><ContextMenu """)
    for variant in (False, True):
        save = "<Save><Field>Object.Period</Field></Save>" if variant else ""
        attr = f'<Attributes><Attribute name="Object" id="1"><Type><v8:Type>v8:ValueTable</v8:Type></Type>{save}</Attribute></Attributes>'
        yield "1117-save" if variant else "control-save", replace(base, FORM, b"<Attributes/>", attr.encode())
    html = form_probe(build, "HTMLDocumentField", "DataPath", "Content")
    html = replace(html, FORM, b"<Attributes/>", b"""<Attributes><Attribute name="Content" id="1">
    <Type><v8:Type>xs:string</v8:Type><v8:StringQualifiers><v8:Length>0</v8:Length>
    <v8:AllowedLength>Variable</v8:AllowedLength></v8:StringQualifiers></Type>
    </Attribute></Attributes>""")
    yield "control-html", html
    yield "1117-event", replace(html, FORM, b"</HTMLDocumentField>",
        b'<Events><Event name="OnChange">ProbeChange</Event></Events></HTMLDocumentField>')

    for variant in (False, True):
        line = """<mxl:line width="1" gap="false">
            <v8ui:style xsi:type="v8ui:SpreadsheetDocumentCellLineType">Solid</v8ui:style>
        </mxl:line>""" if variant else ""
        border = "<mxl:border>0</mxl:border>" if variant else ""
        attr = f"""<Attributes><Attribute name="Sheet" id="1">
        <Type><v8:Type xmlns:mxl="http://v8.1c.ru/8.2/data/spreadsheet">mxl:SpreadsheetDocument</v8:Type></Type>
        <Settings xmlns:mxl="http://v8.1c.ru/8.2/data/spreadsheet" xsi:type="mxl:SpreadsheetDocument">
        <mxl:languageSettings>
            <mxl:currentLanguage>en</mxl:currentLanguage>
            <mxl:defaultLanguage>en</mxl:defaultLanguage>
            <mxl:languageInfo><mxl:id>en</mxl:id><mxl:code>English</mxl:code><mxl:description>English</mxl:description></mxl:languageInfo>
        </mxl:languageSettings>
        <mxl:columns><mxl:size>2</mxl:size></mxl:columns>
        <mxl:rowsItem><mxl:index>0</mxl:index><mxl:row>
          <mxl:c><mxl:c><mxl:f>1</mxl:f><mxl:tl><v8:item><v8:lang>en</v8:lang>
          <v8:content>Probe</v8:content></v8:item></mxl:tl></mxl:c></mxl:c>
        </mxl:row></mxl:rowsItem>
        <mxl:templateMode>true</mxl:templateMode><mxl:defaultFormatIndex>1</mxl:defaultFormatIndex>
        <mxl:height>1</mxl:height><mxl:vgRows>1</mxl:vgRows>{line}
        <mxl:font faceName="Arial" height="10" bold="false" italic="false" underline="false"
          strikeout="false" kind="Absolute" scale="100"/>
        <mxl:format><mxl:font>0</mxl:font>{border}<mxl:fillType>Text</mxl:fillType></mxl:format>
        </Settings></Attribute></Attributes>"""
        yield "1117-sheet" if variant else "control-sheet", replace(base, FORM, b"<Attributes/>", attr.encode())


DONOR = ROOT / "8.3.27.2342"


def owners(duplicate=False):
    base = read_tree(DONOR / "dataprocessors/native")
    for i, name in enumerate(["CovTemplate", "CovExplanation_Cov"]):
        path = f"DataProcessors/{name}.xml"
        key = 0 if duplicate else i
        member = f"""<ChildObjects><Attribute uuid="e7000000-0022-4000-8000-00000000010{key}">
          <Properties><Name>ProbeValue</Name><Type><v8:Type>xs:boolean</v8:Type></Type></Properties>
          </Attribute></ChildObjects>"""
        base = replace(base, path, b"<ChildObjects/>", member.encode())
    return base


def context_cases():
    ext = read_tree(DONOR / "extensions/basic/native/CovTemplate")
    yield "control-context", owners(), ext
    yield "1119-duplicate", owners(True), ext
    yield "1122-no-purpose", owners(), replace(
        ext, "Configuration.xml",
        b"<ConfigurationExtensionPurpose>AddOn</ConfigurationExtensionPurpose>", b"",
    )
    yield "1122-ordinary", owners(), read_tree(DONOR / "externaldatasources/native")


def sources():
    base = read_tree(DONOR / "externaldatasources/native")
    yield "control-source", dict(base)
    del base["ExternalDataSources/CovTemplate.xml"]
    base = replace(base, "Configuration.xml", b">CovTemplate</ExternalDataSource>",
                   b">CovNestedEDS_TableRecord</ExternalDataSource>")
    one = {**base, **read_tree(INPUTS / "nested")}
    yield "1117-source", one
    root = "ExternalDataSources/CovNestedEDS_TableRecord"
    table = one[root + "/Tables/CovTable.xml"].decode()
    names = ["CovTable", "CovTable2", "CovTable3", "CovTable4"]
    four = replace(one, root + ".xml", b"<Table>CovTable</Table>",
                   "".join(f"<Table>{name}</Table>" for name in names).encode())
    for name in names[1:]:
        def remap(match):
            return str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:probe:" + name + ":" + match.group()))

        xml = re.sub(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", remap, table)
        four[f"{root}/Tables/{name}.xml"] = xml.replace("CovTable", name).encode()
    yield "1110-source", four


def register_base():
    base = DONOR / "informationregisters/native"
    tree = {"Languages/" + k: v for k, v in read_tree(base / "Languages").items()}
    config = (base / "Configuration.xml").read_bytes()
    tree["Configuration.xml"] = re.sub(
        b"<InformationRegister>(?!CovTemplate<)[^<]+</InformationRegister>", b"", config
    ).replace(b">CovTemplate<", b">ProbeSparseHistory<")
    body = (base / "InformationRegisters/CovTemplate.xml").read_bytes()
    for old, new in [
        (b"CovTemplate", b"ProbeSparseHistory"), (b"CovDimension", b"Key"),
        (b"d51b5ac1-39e5-5b6b-bcdb-1b801e89d2e9", b"b1000000-0000-4000-8000-0000000000e1"),
        (b"f5f97d58-01a3-5428-81fd-08f5d70f69ed", b"b1000000-0000-4000-8000-0000000000e2"),
        (b"<v8:Length>10", b"<v8:Length>50"),
    ]:
        if old not in body:
            raise ValueError("unexpected register donor")
        body = body.replace(old, new)
    tree["InformationRegisters/ProbeSparseHistory.xml"] = body
    return tree
