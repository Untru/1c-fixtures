"""Disposable model candidates made exclusively from public coverage XML."""
from pathlib import Path
import re
import uuid
from xml.etree import ElementTree as ET
from xml.parsers import expat
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2] / "coverage"
MD = "{http://v8.1c.ru/8.3/MDClasses}"
NAMESPACE = uuid.UUID("e7f11c60-514b-424d-b54c-569aa097958c")
OPEN = re.compile(rb"""<(?:[^>"']|"[^"]*"|'[^']*')*>""")


def splice(raw, edits):
    """Replace preorder scalar positions without reserializing namespaces."""
    parser = expat.ParserCreate()
    stack, spans = [], []
    counter = 0

    def start(tag, _attrs):
        nonlocal counter
        if stack and stack[-1][0] in edits:
            raise ValueError("structured value")
        stack.append((counter, parser.CurrentByteIndex))
        counter += 1

    def end(tag):
        index, offset = stack.pop()
        if index not in edits:
            return
        match = OPEN.match(raw, offset)
        if match is None:
            raise ValueError("missing start tag")
        value = escape(edits[index]).encode()
        if match[0].endswith(b"/>"):
            spans.append((match.end()-2, match.end(), b">" + value + b"</" + tag.encode() + b">"))
        else:
            spans.append((match.end(), parser.CurrentByteIndex, value))

    parser.StartElementHandler, parser.EndElementHandler = start, end
    parser.Parse(raw, True)
    if len(spans) != len(edits):
        raise ValueError("unmatched scalar")
    for begin, finish, value in reversed(spans):
        raw = raw[:begin] + value + raw[finish:]
    return raw


def read_tree(path):
    return {p.relative_to(path).as_posix(): p.read_bytes()
            for p in sorted(path.rglob("*")) if p.is_file()}


def child_sources(directory):
    donors = {}
    text = (directory / "InformationRegisters/CovTemplate.xml").read_bytes().decode("utf-8-sig")
    scalar = re.search(r"<Dimension .*?(<Type>.*?</Type>)", text, re.S)[1]
    for folder in ("Catalogs", "InformationRegisters", "AccountingRegisters"):
        for path in sorted((directory / folder).glob("*.xml")):
            text = path.read_bytes().decode("utf-8-sig")
            for kind in ("Attribute", "Dimension", "Resource", "TabularSection"):
                if kind in donors:
                    continue
                for match in re.finditer(fr'<{kind} uuid=".*?</{kind}>', text, re.S):
                    body = match[0]
                    if kind in ("Attribute", "TabularSection"):
                        body = re.sub(r"<Type>.*?</Type>", scalar, body, flags=re.S)
                    if "cfg:" in body or "xs:" not in body:
                        continue
                    donors[kind] = (path.stem, body)
                    break
    return donors


def specialize(body, owner, kind):
    """Keep the child layout of its target family, including field defaults."""
    plain = owner in ("Report", "DataProcessor")
    register = owner.endswith("Register")
    lines = []
    depth = 3
    for raw in body.splitlines():
        line = raw.strip()
        if not line:
            continue
        tag = line[1:].split(">")[0].split(" ")[0].rstrip("/")
        if line.startswith("</"):
            depth -= 1
        if tag == "Use" and owner not in ("Catalog", "ChartOfCharacteristicTypes"):
            continue
        if plain and tag in ("Indexing", "DataHistory", "FullTextSearch", "LineNumberLength"):
            continue
        if register and tag in ("Master", "MainFilter", "TypeReductionMode", "FillFromFillingValue",
                                 "FillValue", "DataHistory"):
            continue
        if kind == "Resource" and tag == "Indexing":
            continue
        if kind == "Dimension" and owner == "Sequence" and depth == 5 and tag not in (
                "Name", "Synonym", "Comment", "Type", "/Type"):
            if line.endswith(">") and "</" not in line and not line.endswith("/>"):
                raise ValueError("unexpected structured sequence property")
            continue
        if tag == "FillChecking" and ((not register and not plain and kind == "Attribute")
                                      or (plain and depth == 7)):
            lines.extend(["\t"*depth + item for item in (
                "<FillFromFillingValue>false</FillFromFillingValue>", '<FillValue xsi:type="xs:string"/>')])
        if kind == "Attribute" and (owner, tag) in (("Catalog", "Indexing"),
                                                   ("ChartOfCharacteristicTypes", "FullTextSearch")):
            lines.append("\t"*depth + "<Use>ForItem</Use>")
        if tag == "DenyIncompleteValues":
            extras = {
                "AccountingRegister": ["<Balance>true</Balance>", "<AccountingFlag/>"],
            }
            lines.extend("\t"*depth + item for item in extras.get(owner, []))
        if tag == "Indexing" and owner == "CalculationRegister":
            if kind == "Dimension":
                lines.append("\t"*depth + "<BaseDimension>false</BaseDimension>")
            lines.append("\t"*depth + "<ScheduleLink/>")
        if tag == "/Properties" and owner == "Sequence":
            lines.extend("\t"*(depth+1) + item for item in ("<DocumentMap/>", "<RegisterRecordsMap/>"))
        lines.append("\t"*depth + line)
        if tag == "FullTextSearch" and owner == "AccumulationRegister" and kind == "Dimension":
            lines.append("\t"*depth + "<UseInTotals>true</UseInTotals>")
        if not line.startswith("</") and not line.endswith("/>") and "</" not in line:
            depth += 1
    return "\r\n".join(lines).lstrip()


def references(main, source, descriptor):
    # Include the referenced, independently authored peers from the same set.
    keys = re.findall(r'(?:>|:)(?:Document(?:Object|Ref)?|CommonModule|ChartOfAccounts|ChartOfCalculationTypes|Task|Constant)\.(\w+)', descriptor)
    for key in sorted(set(keys)):
        for path in sorted(main.glob(f"*/{key}.xml")):
            data = path.read_bytes()
            owner = ET.fromstring(data)[0].tag.removeprefix(MD)
            if not any(f"{owner}{suffix}.{key}" in descriptor for suffix in ("", "Object", "Ref")):
                continue
            relative = path.relative_to(main).as_posix()
            if relative in source:
                continue
            source[relative] = data
            side = path.with_suffix("")
            if side.is_dir():
                source.update({f"{path.parent.name}/{key}/{k}": v for k, v in read_tree(side).items()})
    config = source["Configuration.xml"].decode("utf-8-sig")
    order = ET.parse(main / "Configuration.xml").getroot()[0].find(MD+"ChildObjects")
    wanted = {(ET.fromstring(data)[0].tag.removeprefix(MD), Path(rel).stem)
              for rel, data in source.items() if rel.count("/") == 1 and rel.endswith(".xml")}
    children = []
    for item in order:
        kind = item.tag.removeprefix(MD)
        if (kind, item.text) in wanted:
            children.append(f"<{kind}>{item.text}</{kind}>")
    if len(children) != len(wanted):
        raise ValueError("unregistered peer")
    config = re.sub(r"<ChildObjects>.*?</ChildObjects>",
                    "<ChildObjects>\r\n\t\t\t" + "\r\n\t\t\t".join(children) + "\r\n\t\t</ChildObjects>",
                    config, flags=re.S)
    source["Configuration.xml"] = config.encode("utf-8-sig")


def add_child(original, kind, donor, owner, name):
    source, body = donor
    body = body.replace("CatalogTabularSection", owner + "TabularSection")
    body = body.replace("." + source + ".", "." + name + ".")
    body = re.sub(r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b",
                  lambda m: str(uuid.uuid5(NAMESPACE, owner + "/" + kind + "/" + m[0])), body)
    text = original.decode("utf-8-sig")
    child = "\r\n\t\t\t" + specialize(body, owner, kind)
    if owner == "AccountingRegister" and kind == "Dimension":
        text = text.replace("<ChildObjects>", "<ChildObjects>" + child, 1)
    elif "<ChildObjects/>" in text:
        text = text.replace("<ChildObjects/>", "<ChildObjects>" + child + "\r\n\t\t</ChildObjects>", 1)
    elif "</ChildObjects>" in text:
        pos = text.rindex("\r\n\t\t</ChildObjects>")
        text = text[:pos] + child + text[pos:]
    else:
        return None
    return text.encode("utf-8-sig")


def controls(build):
    if build not in {"8.3.27.2214", "8.5.1.1150"}:
        raise ValueError("unrecognized platform")
    root = ROOT / build
    for path in sorted(root.glob("corpus-*/native")):
        if (path / "Configuration.xml").is_file() and len(list(path.rglob("*"))) <= 270:
            yield path.parent.name, read_tree(path)
    main = root / "combined/native"
    minimal = read_tree(root / "corpus-resource-storage/native")
    minimal = {k: v for k, v in minimal.items() if k.startswith("Languages/") or k == "Configuration.xml"}
    config = minimal["Configuration.xml"].decode("utf-8-sig")
    anchor = "<InformationRegister>CovResourceStorageTemplate</InformationRegister>"
    if config.count(anchor) != 1:
        raise ValueError("unexpected control")
    donors = child_sources(main)
    for folder in sorted(main.iterdir()):
        if not folder.is_dir() or folder.name in {"Languages", "Ext"}:
            continue
        candidates = sorted(folder.glob("*.xml"), key=lambda p: (not p.stem.startswith("CovTemplate"), p.name))
        if not candidates:
            continue
        path = candidates[0]
        owner = ET.parse(path).getroot()[0].tag.removeprefix(MD)
        name = path.stem
        source = dict(minimal)
        source["Configuration.xml"] = config.replace(anchor, f"<{owner}>{name}</{owner}>").encode("utf-8-sig")
        key = path.relative_to(main).as_posix()
        source[key] = path.read_bytes()
        side = path.with_suffix("")
        if side.is_dir():
            source.update({f"{folder.name}/{name}/{k}": v for k, v in read_tree(side).items()})
        references(main, source, source[key].decode("utf-8-sig"))
        yield "minimal-" + owner, source
        kinds = []
        if owner in ("AccountingRegister", "AccumulationRegister", "CalculationRegister", "Sequence"):
            kinds.append("Dimension")
        if owner == "CalculationRegister":
            kinds.append("Resource")
        if owner in ("Catalog", "ChartOfCalculationTypes", "ChartOfCharacteristicTypes", "DataProcessor",
                     "Document", "ExchangePlan", "Report", "Task"):
            kinds.append("TabularSection")
        if (kinds and owner != "Sequence") or owner in ("BusinessProcess", "ChartOfAccounts"):
            kinds.append("Attribute")
        for kind in kinds:
            data = add_child(source[key], kind, donors[kind], owner, name)
            if data:
                yield f"child-{owner}-{kind}", {**source, key: data}


def typed_controls(build):
    """Probe qualifiers, enum members and non-empty localized text in separate controls."""
    main = ROOT / build
    types = main / "extensions/restructuring/input/update/InformationRegisters/Cov_Delivery.xml"
    body = types.read_bytes().decode("utf-8-sig")
    templates = {}
    for block in re.findall(r"<Type>\r\n(.*?)\r\n\t+</Type>", body, re.S):
        type_name = re.search(r"<v8:Type>xs:(\w+)</v8:Type>", block)
        if type_name:
            templates[type_name[1]] = block.splitlines()
    if not {"decimal", "dateTime"} <= templates.keys():
        raise ValueError("missing type witness")
    for name, tree in controls(build):
        if not name.startswith(("minimal-", "child-")):
            continue
        owner = name.split("-")[1]
        path, data = next((key, data) for key, data in tree.items()
                          if key.count("/") == 1 and key.endswith(".xml")
                          and ET.fromstring(data)[0].tag == MD + owner)
        source = data.decode("utf-8-sig")
        if name.startswith("minimal-"):
            if "<Synonym/>" in source:
                synonym = "\r\n".join(["<Synonym>", "\t"*4 + "<v8:item>",
                    "\t"*5 + "<v8:lang>ru</v8:lang>", "\t"*5 + "<v8:content>Probe</v8:content>",
                    "\t"*4 + "</v8:item>", "\t"*3 + "</Synonym>"])
                yield "localized-" + owner, {**tree, path: source.replace("<Synonym/>", synonym, 1).encode("utf-8-sig")}
            if owner == "Enum":
                enum = main / "extensions/restructuring/input/update/Enums/Cov_Provider.xml"
                children = re.search(r"<ChildObjects>.*?</ChildObjects>", enum.read_bytes().decode("utf-8-sig"), re.S)[0]
                if "<ChildObjects/>" in source:
                    yield "members-Enum", {**tree, path: source.replace("<ChildObjects/>", children).encode("utf-8-sig")}
        if name.endswith("-TabularSection"):
            continue
        match = re.search(r"(\t+)<Type>\r\n\t+<v8:Type>(?:xs:string|cfg:DocumentRef\.\w+)</v8:Type>.*?</Type>", source, re.S)
        if not match:
            continue
        indent = match[1]
        for typ, lines in templates.items():
            block = "\r\n".join([indent + "<Type>", *(indent + line[5:] for line in lines), indent + "</Type>"])
            end = source.index("</Properties>", match.end())
            tail = source[match.end():end]
            if typ != "string":
                default = {"decimal": "0", "dateTime": "0001-01-01T00:00:00"}[typ]
                tail = tail.replace('<FillValue xsi:type="xs:string"/>',
                                    f'<FillValue xsi:type="xs:{typ}">{default}</FillValue>', 1)
            text = source[:match.start()] + block + tail + source[end:]
            yield f"typed-{name}-{typ}", {**tree, path: text.encode("utf-8-sig")}


def form_controls(build):
    """Retain all form cases, splitting bulky suites into bounded batches."""
    for folder in sorted((ROOT / build).glob("corpus-*/native")):
        if not (folder / "Configuration.xml").is_file() or len(list(folder.rglob("*"))) <= 270:
            continue
        tree = read_tree(folder)
        owners = {"Configuration.xml": ("CommonForm", "CommonForms/")}
        owners.update({path: ("Form", path[:-4] + "/Forms/") for path in tree
                       if path.startswith("Catalogs/") and path.count("/") == 1 and path.endswith(".xml")})
        declarations = {}
        names = set()
        for path, (tag, prefix) in owners.items():
            pattern = re.compile(fr"\t+<{tag}>([^<]+)</{tag}>\r\n")
            xml = tree[path].decode("utf-8-sig")
            found = set(pattern.findall(xml))
            if found:
                names.update(found)
                declarations[path] = (prefix, xml, pattern)
        if not names:
            raise ValueError(f"large set needs a partition rule: {folder.name}")
        ordered = sorted(names)
        for start in range(0, len(names), 10):
            batch = set(ordered[start:start+10])
            subset = tree.copy()
            for path, (prefix, xml, pattern) in declarations.items():
                trimmed = pattern.sub(lambda m: m[0] if m[1] in batch else "", xml)
                subset[path] = trimmed.encode("utf-8-sig")
                for key in tree:
                    if key.startswith(prefix) and key[len(prefix):].split("/")[0].removesuffix(".xml") not in batch:
                        del subset[key]
            yield f"{folder.parent.name}-{start:03}", subset


def sheet_variants(simple, cells, picture):
    """Vary one spreadsheet structure per input, keeping existing XML bytes."""
    def lines(level, *parts):
        return "".join("\t" * level + part + "\r\n" for part in parts).encode()

    def change(xml, old, new):
        if old not in xml:
            raise ValueError(f"spreadsheet anchor missing: {old!r}")
        return xml.replace(old, new, 1)

    formatting = lines(2, "<topBorder>0</topBorder>", "<rightBorder>0</rightBorder>",
                       "<verticalAlignment>Center</verticalAlignment>", "<textPlacement>Wrap</textPlacement>",
                       "<fillType>Parameter</fillType>", "<bySelectedColumns>false</bySelectedColumns>",
                       "<indent>1</indent>", "<autoIndent>0</autoIndent>", "<mask/>")
    body = change(cells, lines(2, "<border>0</border>", "<fillType>Parameter</fillType>"), formatting)
    yield "sheet-format", change(body, b"</parameter>", b"</parameter>\r\n\t\t\t\t\t<detailParameter>Probe</detailParameter>")

    # Column and row formats precede the cell formats in first-use order.
    columns = lines(2, "<columnsItem>", "\t<index>0</index>", "\t<column>",
                    "\t\t<formatIndex>1</formatIndex>", "\t</column>", "</columnsItem>")
    width = lines(1, "<format>", "\t<width>20</width>", "</format>")
    height = lines(1, "<format>", "\t<height>66</height>", "</format>")
    body = change(cells, b"\t</columns>", columns + b"\t</columns>")
    body = change(body, b"\t\t<row>", b"\t\t<row>\r\n\t\t\t<formatIndex>2</formatIndex>")
    body = change(body, width, b"")
    body = change(body, b"\t<format>", width + height + b"\t<format>")
    body = change(body, b"<defaultFormatIndex>4", b"<defaultFormatIndex>1")
    for value in (3, 2, 1):
        body = change(body, f"<f>{value}</f>".encode(), f"<f>{value + 2}</f>".encode())
    yield "sheet-formats-by-position", body

    item = lines(1, '<namedItem xsi:type="NamedItemDrawing">', "\t<name>Probe</name>",
                 "\t<drawingID>1</drawingID>", "</namedItem>")
    yield "sheet-named-picture", change(picture, b"\t<font faceName=", item + b"\t<font faceName=")

    merge = lines(1, "<merge>", "\t<r>0</r>", "\t<c>0</c>", "\t<w>1</w>", "</merge>")
    body = change(simple, merge, b"")
    body = change(body, b"\t\t\t\t<c>", b"\t\t\t\t<i>1</i>\r\n\t\t\t\t<c>")
    blank = lines(1, "<rowsItem>", "\t<index>1</index>", "\t<indexTo>2</indexTo>",
                  "\t<row>", "\t\t<empty>true</empty>", "\t</row>", "</rowsItem>")
    body = change(body, b"\t<templateMode>", blank + b"\t<templateMode>")
    body = change(body, b"<height>1", b"<height>3")
    yield "sheet-empty-range", change(body, b"<vgRows>1", b"<vgRows>3")


def layout_controls(build):
    """Isolate container selection and 2.21 button layout from scalar discovery."""
    cases = [("Pages", "CurrentRowUse", ("DontUse",)),
             ("UsualGroup", "CurrentRowUse", ("Use", "DontUse"))]
    if build == "8.5.1.1150":
        cases.extend([("Button", "ShowAsCard", ("true",)),
                      ("RadioButtonField", "Orientation", ("HorizontalIfPossible",))])
    for element, prop, values in cases:
        yield "empty-" + element, form_probe(build, element, layout=True)
        key = "Form." + element + "." + prop[0].lower() + prop[1:]
        for value in values:
            yield key + "=" + value, form_probe(build, element, prop, value, layout=True)


def button_controls(build):
    """Keep the command before the measured display properties on a single button."""
    yield "empty-Button", form_probe(build, "Button", layout=True)
    properties = [("ShapeRepresentation", ("Always", "None", "WhenActive")),
                  ("ToolTipRepresentation", ("Balloon", "Button", "None", "ShowAuto", "ShowBottom",
                                             "ShowLeft", "ShowRight", "ShowTop"))]
    if build == "8.5.1.1150":
        properties.append(("ShowAsCard", ("true",)))
    for prop, values in properties:
        key = "Form.Button." + prop[0].lower() + prop[1:]
        for value in values:
            yield key + "=" + value, form_probe(build, "Button", prop, value, layout=True)


def binding_controls(build):
    """Compare unbound and bound controls with identical attribute declarations."""
    numeric = ["<v8:Type>xs:decimal</v8:Type>", "<v8:NumberQualifiers>",
               "\t<v8:Digits>10</v8:Digits>", "\t<v8:FractionDigits>0</v8:FractionDigits>",
               "\t<v8:AllowedSign>Any</v8:AllowedSign>", "</v8:NumberQualifiers>"]
    types = {
        "TrackBarField": numeric, "ProgressBarField": numeric,
        "CalendarField": ["<v8:Type>xs:dateTime</v8:Type>", "<v8:DateQualifiers>",
                          "\t<v8:DateFractions>Date</v8:DateFractions>", "</v8:DateQualifiers>"],
        "TextDocumentField": ['<v8:Type xmlns:d5p1="http://v8.1c.ru/8.1/data/txtedt">d5p1:TextDocument</v8:Type>'],
        "PeriodField": ["<v8:Type>v8:StandardPeriod</v8:Type>"],
    }
    path = "CommonForms/CovProbe/Ext/Form.xml"
    for element, lines in types.items():
        tree = form_probe(build, element)
        attribute = "\r\n".join([
            "<Attributes>", '\t\t<Attribute name="FieldValue" id="1">', "\t\t\t<Type>",
            *("\t\t\t\t" + line for line in lines),
            "\t\t\t</Type>", "\t\t</Attribute>", "\t</Attributes>"])
        control = tree[path].replace(b"<Attributes/>", attribute.encode())
        yield "attribute-" + element, {**tree, path: control}
        bound = control.replace(b"\t\t\t<ContextMenu", b"\t\t\t<DataPath>FieldValue</DataPath>\r\n\t\t\t<ContextMenu", 1)
        yield "binding-" + element, {**tree, path: bound}
    for marking in ("TopLeft", "DontShow", "BothSides"):
        yield "marking-" + marking, form_probe(build, "TrackBarField", "MarkingAppearance", marking)
    yield "track-owner", form_probe(build, "TrackBarField")


def extension_controls(build, candidates=None, series=3):
    """Try owned objects in a clean-room extension, with a separate base source."""
    seed = ROOT / build / "extensions/restructuring/input/baseline"
    raw = (seed / "Configuration.xml").read_bytes().decode("utf-8-sig")
    role = {path: value for path, value in read_tree(seed).items() if path.startswith("Roles/")}
    reference = ET.parse(ROOT / build / "combined/native/Configuration.xml").getroot()
    order = list(dict.fromkeys(node.tag for node in reference[0].find(MD + "ChildObjects")))
    for i, (name, tree) in enumerate(controls(build) if candidates is None else candidates, start=1):
        if candidates is None and (not name.startswith(("minimal-", "child-")) or name == "minimal-Role"):
            continue
        if "Catalogs/CovTemplate.xml" in tree:
            tree = {key.replace("Catalogs/CovTemplate", "Catalogs/Cov_Probe"):
                    data.replace(b"CovTemplate", b"Cov_Probe") if key.endswith(".xml") else data
                    for key, data in tree.items()}
        incoming = ET.fromstring(tree["Configuration.xml"])[0].find(MD + "ChildObjects")
        nodes = [(node.tag, node.text) for node in incoming if node.tag != MD + "Language"]
        nodes.append((MD + "Role", "ОсновнаяРоль"))
        members = "".join(f"\r\n\t\t\t<{tag}>{value}</{tag}>" for tag, value in
                          ((key.removeprefix(MD), value) for key, value in
                           sorted(nodes, key=lambda n: order.index(n[0])))) + "\r\n\t\t"
        extension = re.sub(r"<ChildObjects>.*?</ChildObjects>", "<ChildObjects>" + members + "</ChildObjects>", raw, flags=re.S)
        revision = 1 if series == 7 else 0
        extension = extension.replace("<Version>1.2.0.0</Version>", f"<Version>1.{series}.{revision}.{i}</Version>")
        source = {key: value for key, value in tree.items() if not key.startswith("Languages/")}
        source.update(role)
        source["Configuration.xml"] = extension.encode("utf-8-sig")
        yield name, source


def form_probe(build, element, prop=None, value=None, *, layout=False):
    """Construct one unbound UI probe. The platform may require additional context."""
    for token in (element, prop or "Probe"):
        if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", token):
            raise ValueError("invalid element name")
    root = ROOT / build / "corpus-form-observed-scalars/native"
    source = read_tree(root / "Languages")
    tree = {"Languages/" + k: v for k, v in source.items()}
    descriptor = (root/"CommonForms/CovButtonCheck_true.xml").read_bytes().decode("utf-8-sig")
    config = (root/"Configuration.xml").read_bytes().decode("utf-8-sig")
    config = re.sub(r"\t+<CommonForm>.*?</CommonForm>\r\n", "", config)
    config = config.replace("\t\t</ChildObjects>", "\t\t\t<CommonForm>CovProbe</CommonForm>\r\n\t\t</ChildObjects>")
    tree["Configuration.xml"] = config.encode("utf-8-sig")
    tree["CommonForms/CovProbe.xml"] = descriptor.replace("CovButtonCheck_true", "CovProbe").encode("utf-8-sig")
    template = (root/"CommonForms/CovButtonCheck_true/Ext/Form.xml").read_bytes().decode("utf-8-sig")
    children = []
    if element == "Button":
        children.append("<Type>UsualButton</Type>")
    if (element == "CheckBoxField" and prop != "CheckBoxType" and build == "8.3.27.2214"
            and not (prop == "ThreeState" and value == "true")):
        children.append("<CheckBoxType>Auto</CheckBoxType>")
    after_command = {"CommandUniqueness", "PictureLocation", "RepresentationInContextMenu", "Shape"}
    if layout:
        after_command.update({"ShapeRepresentation", "ShowAsCard", "ToolTipRepresentation"})
        if element == "RadioButtonField":
            children.append("<RadioButtonType>Auto</RadioButtonType>")
    if element == "Button" and prop in after_command:
        children.append("<CommandName>0</CommandName>")
    if prop:
        children.append(f"<{prop}>{escape(value)}</{prop}>")
    if element == "Button" and prop not in after_command:
        children.append("<CommandName>0</CommandName>")
    if element.endswith(("Field", "Decoration")) or element == "Table":
        children.append('<ContextMenu name="ProbeКонтекстноеМеню" id="2"/>')
    if element == "Table":
        children.append('<AutoCommandBar name="ProbeКоманднаяПанель" id="3"/>')
    tooltip = 4 if element == "Table" else 3 if element.endswith(("Field", "Decoration")) else 2
    children.append(f'<ExtendedTooltip name="ProbeРасширеннаяПодсказка" id="{tooltip}"/>')
    if element == "Table":
        witness = root / "CommonForms/CovTableAllowRootChoice_true/Ext/Form.xml"
        original = witness.read_text(encoding="utf-8-sig")
        services = re.search(r"<SearchStringAddition .*?</SearchControlAddition>", original, re.S)[0]
        children.extend(line.removeprefix("\t\t\t") for line in services.splitlines())
    lines = [f'<{element} name="Probe" id="1">', *("\t" + item for item in children), f"</{element}>"]
    if element == "Page":
        lines = ['<Pages name="Pages" id="20">', '\t<ExtendedTooltip name="PagesРасширеннаяПодсказка" id="21"/>',
                 '\t<ChildItems>', *('\t\t'+line for line in lines), '\t</ChildItems>', '</Pages>']
    body = "\r\n".join("\t\t"+line for line in lines)
    template = re.sub(r'\t\t<Button name="Probe".*?</Button>', lambda _: body, template, flags=re.S)
    tree["CommonForms/CovProbe/Ext/Form.xml"] = template.encode("utf-8-sig")
    return tree
