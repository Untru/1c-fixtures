"""List or materialize individual XML inputs without running a converter."""
import argparse
from collections import defaultdict
import itertools
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

from trial_model import BUILDS, INPUTS, check_inputs, observe, properties_in, read_domains
from model_trials import (ROOT, binding_controls, button_controls, controls, extension_controls, form_controls,
                          layout_controls, read_tree, sheet_variants, splice, typed_controls)


def cases(tree, index, edition):
    found, scalar = set(), {}
    for path, data in sorted(tree.items()):
        if not path.endswith(".xml"):
            continue
        root = ET.fromstring(data)
        found.update(observe(root, index, edition))
        order = {node: i for i, node in enumerate(root.iter())}
        for key, domain, node in properties_in(root, index, edition):
            if not len(node) and node.text in domain:
                scalar.setdefault(key, (path, order[node], node.text, sorted(domain)))
    return found, scalar


def mutations(seeds, results, index, edition, pairs, fields_filter=None):
    """Try each available non-default scalar in the smallest passing control."""
    choices, combinations = {}, {}
    for name, tree in sorted(seeds.items(), key=lambda item: (sum(map(len, item[1].values())), item[0])):
        if not eligible(name, results):
            continue
        _, fields = cases(tree, index, edition)
        by_path = defaultdict(list)
        for key, (path, position, old, values) in fields.items():
            if fields_filter and key not in fields_filter:
                continue
            for new in values:
                if old == new:
                    continue
                change = (key + "=" + new, position, new)
                choices.setdefault(change[0], (name, path, [change]))
                by_path[path].append(change)
        if pairs:
            for path, changes in by_path.items():
                for a, b in itertools.combinations(changes, 2):
                    if a[1] == b[1]:
                        continue
                    combinations.setdefault(tuple(sorted([a[0], b[0]])), (name, path, [a, b]))
    for name, path, changes in itertools.chain(choices.values(), combinations.values()):
        source = seeds[name]
        changed = splice(source[path], {pos: value for _, pos, value in changes})
        tree = {**source, path: changed}
        expected = sorted(item[0] for item in changes)
        if not set(expected) <= observe(ET.fromstring(changed), index, edition):
            raise ValueError(f"failed to materialize {expected}")
        yield dict(control=name, path=path, targets=expected), tree


def form_candidates(build, index, probes):
    from model_trials import form_probe
    elements = {"Button", "ButtonGroup", "CalendarField", "CheckBoxField", "CommandBar",
                "FormattedDocumentField", "HTMLDocumentField", "InputField", "LabelDecoration",
                "Page", "Pages", "PeriodField", "PictureDecoration", "Popup", "ProgressBarField",
                "Table", "TextDocumentField", "TrackBarField", "UsualGroup"}
    for element in sorted(elements):
        yield "empty-" + element, form_probe(build, element)
    for (owner, element, prop), (key, values) in sorted(index.items()):
        if owner != "Form" or element not in elements or prop in {
                "DataPath", "Type", "CommandName", "ContextMenu", "ExtendedTooltip", "AutoCommandBar"}:
            continue
        # Use only scalar domain tokens. Sample names/expressions are never copied.
        if not values:
            values = probes[key]
        for value in sorted(values):
            tree = form_probe(build, element, prop, value)
            actual, _ = cases(tree, index, BUILDS[build])
            if key not in actual:
                raise ValueError(f"invalid probe: {key}")
            yield key + "=" + value, tree


def asset_controls(build):
    """Use public test bodies as candidate inputs, never as new platform evidence."""
    seed = ROOT / build / "corpus-template-bodies/native"
    base = read_tree(seed)
    yield "template-bodies", base
    samples = INPUTS
    for name in ("dcs-area-template", "dcs-link-expressions", "dcs-link-parameter",
                 "dcs-output-parameters", "dcs-parameter-scalar-types", "dcs-query-union-link"):
        path = samples / "dcs" / (name + ".xml")
        yield name, {**base, "CommonTemplates/CovDataCompositionParameters/Ext/Template.xml": path.read_bytes()}
    for name in ("template_fonts", "page_breaks/both", "page_breaks/horizontal"):
        path = samples / "external" / name / "Template.xml"
        yield name, {**base, "CommonTemplates/CovBodyTemplate/Ext/Template.xml": path.read_bytes()}
    # Keep the original cross-version trials above. Independently exercise
    # the settings namespaces of the target edition before compiling.
    dcs = "CommonTemplates/CovDataCompositionParameters/Ext/Template.xml"
    setting = re.compile(rb"<dcsset:settings [^>]+>")
    declaration = setting.search(base[dcs])[0]
    evidence = samples / "dcs"
    paths = {"filter": evidence / "filter.xml"}
    for name in ("link-expressions", "link-parameter", "output-parameters", "parameter-scalar-types",
                 "area-template", "query-union-link"):
        paths[name] = evidence / ("dcs-" + name + ".xml")
    for name, path in paths.items():
        raw = path.read_bytes()
        text = setting.sub(declaration, raw)
        if name in {"area-template", "query-union-link"}:
            text = text.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            text = text.replace(b"</template>\t<settingsVariant>", b"</template>\r\n\t<settingsVariant>")
            text = text.removesuffix(b"\r\n")
            text = re.sub(rb"<(query|dcsat:expression)>.*?</\1>",
                          lambda match: match[0].replace(b"&quot;", b'"'), text, flags=re.S)
        if name == "filter" or raw != text:
            yield "dcs-profile-" + name, {**base, dcs: text}
    mxl = "CommonTemplates/CovBodyTemplate/Ext/Template.xml"
    template = (samples / "external/page_breaks/both/Template.xml").read_bytes()
    cells = re.sub(rb"\t<(vertical|horizontal)PageBreak>.*?</\1PageBreak>\r?\n", b"", template, flags=re.S)
    document = re.compile(rb"<document [^>]+>")
    cells = document.sub(document.search(base[mxl])[0], cells, count=1)
    yield "sheet-cells", {**base, mxl: cells}
    picture = [
        ("drawingType", "Picture"), ("id", 1), ("formatIndex", 1),
        ("beginRow", 0), ("beginRowOffset", 0), ("endRow", 0), ("endRowOffset", 100),
        ("beginColumn", 0), ("beginColumnOffset", 0), ("endColumn", 0), ("endColumnOffset", 100),
        ("autoSize", "false"), ("pictureSize", "Proportionally"), ("zOrder", 1), ("pictureIndex", 0),
    ]
    drawing = "\t<drawing>\r\n" + "".join(f"\t\t<{k}>{v}</{k}>\r\n" for k, v in picture) + "\t</drawing>\r\n"
    pictured = base[mxl].replace(b"\t<templateMode>", drawing.encode() + b"\t<templateMode>")
    yield "sheet-picture", {**base, mxl: pictured}
    for name, xml in sheet_variants(base[mxl], cells, pictured):
        yield name, {**base, mxl: xml}
    # Exercise a report-owned schema independently of common templates.
    report = next(tree for name, tree in controls(build) if name == "minimal-Report")
    yield "report-control", report
    owner = "Reports/CovTemplate.xml"
    body = report[owner].replace(b"<ChildObjects/>", b"<ChildObjects>\r\n\t\t\t<Template>MainSchema</Template>\r\n\t\t</ChildObjects>")
    folder = "Reports/CovTemplate/Templates/MainSchema"
    definition = evidence / "MainSchema.xml"
    header = body.split(b"\t<Report ", 1)[0]
    descriptor = header + b"\t<Template " + definition.read_bytes().split(b"\t<Template ", 1)[1]
    schema = setting.sub(declaration, paths["filter"].read_bytes())
    yield "report-schema", {**report, owner: body, folder + ".xml": descriptor,
                            folder + "/Ext/Template.xml": schema}


def profile_controls(build):
    """Keep a valid owner context for page breaks, fonts, grants and period filters."""
    templates = read_tree(ROOT / build / "corpus-template-bodies/native")
    yield "template-bodies", templates
    sheet = "CommonTemplates/CovBodyTemplate/Ext/Template.xml"
    header = re.compile(rb"<document [^>]+>")
    declaration = header.search(templates[sheet])[0]
    for label, folder in (("fonts", "template_fonts"), ("both", "page_breaks/both"),
                          ("horizontal", "page_breaks/horizontal")):
        raw = (INPUTS / "external" / folder / "Template.xml").read_bytes()
        xml, count = header.subn(declaration, raw)
        if count != 1:
            raise ValueError("expected one spreadsheet document")
        if label == "fonts" and BUILDS[build] == "2.21":
            for code, style in ((b"-59", b"TitleLevel2"), (b"-51", b"TitleLevel4")):
                ref = b'<font ref="' + code + b'"'
                if xml.count(ref) != 1:
                    raise ValueError("expected one numeric title font")
                xml = xml.replace(ref, b'<font ref="style:' + style + b'"')
        yield "sheet-profile-" + label, {**templates, sheet: xml}

    role = read_tree(ROOT / build / "corpus-nested-subsystem-rights/native")
    yield "role-owner", role
    # Rights equal to the role default disappear from the XML projection.
    path = "Roles/CovNestedSubsystemRights/Ext/Rights.xml"
    rights = role[path]
    if rights.count(b"<setForNewObjects>false</setForNewObjects>") != 1 or rights.count(b"<value>true</value>") != 3:
        raise ValueError("unexpected nested subsystem grants")
    reversed_role = edited(role, ["Rights.Rights.setForNewObjects=true"], build)
    reversed_role[path] = reversed_role[path].replace(b"<value>true</value>", b"<value>false</value>")
    yield "role-reversed", reversed_role

    register = next(tree for name, tree in controls(build) if name == "minimal-InformationRegister")
    yield "register-owner", register
    for period in ("Year", "Quarter", "Month", "Day", "Second"):
        selection = "InformationRegister.InformationRegister.informationRegisterPeriodicity=" + period
        control = edited(register, [selection], build)
        yield "register-" + period, control
        yield "filter-" + period, edited(control, ["InformationRegister.InformationRegister.mainFilterOnPeriod=true"], build)


def resource_controls(build):
    """Small external XML descriptors and their unmodified owners."""
    minimal = {name: tree for name, tree in controls(build)
               if name in {"minimal-CommonPicture", "minimal-StyleItem", "minimal-Catalog", "minimal-Subsystem"}}
    header = ('<?xml version="1.0" encoding="UTF-8"?>\r\n'
              '<{} xmlns="http://v8.1c.ru/8.3/xcf/extrnprops" xmlns:xr="http://v8.1c.ru/8.3/xcf/readable" '
              'xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
              f'version="{BUILDS[build]}">\r\n')
    base = minimal["minimal-CommonPicture"]
    yield "picture-owner", base
    folder = "CommonPictures/CovTemplate/Ext/"
    path = ROOT / build / "combined/native"
    png = path / "CommonTemplates/CovGraphicalSchemaPng/Ext/Template/Items/Probe/Picture.png"
    for transparent in ("false", "true"):
        picture = (header.format("ExtPicture") + "\t<Picture>\r\n\t\t<xr:Abs>Picture.png</xr:Abs>\r\n"
                   f"\t\t<xr:LoadTransparent>{transparent}</xr:LoadTransparent>\r\n\t</Picture>\r\n</ExtPicture>")
        yield "picture-" + transparent, {**base, folder + "Picture.xml": picture.encode("utf-8-sig"),
                                        folder + "Picture/Picture.png": png.read_bytes()}
    base = minimal["minimal-StyleItem"]
    yield "style-owner", base
    key = "StyleItems/CovTemplate.xml"
    border = base[key].replace(b"<Type>Color</Type>", b"<Type>Border</Type>").replace(
        b'<Value xsi:type="v8ui:Color">#000000</Value>',
        b'<Value xsi:type="v8ui:Border" width="1">\r\n'
        b'\t\t\t\t<v8ui:style xsi:type="v8ui:ControlBorderType">WithoutBorder</v8ui:style>\r\n\t\t\t</Value>')
    yield "style-border", {**base, key: border}
    base = minimal["minimal-Catalog"].copy()
    sub = "Subsystems/CovNavigation"
    base[sub + ".xml"] = minimal["minimal-Subsystem"]["Subsystems/CovTemplate.xml"].replace(
        b"<Name>CovTemplate</Name>", b"<Name>CovNavigation</Name>")
    base["Configuration.xml"] = base["Configuration.xml"].replace(
        b"\t\t\t<Catalog>", b"\t\t\t<Subsystem>CovNavigation</Subsystem>\r\n\t\t\t<Catalog>", 1)
    yield "command-owner", base
    command = '\t\t<Command name="Catalog.CovTemplate.StandardCommand.OpenList">\r\n'
    for visible in ("false", "true"):
        xml = (header.format("CommandInterface") + "\t<CommandsVisibility>\r\n" + command
               + f"\t\t\t<Visibility>\r\n\t\t\t\t<xr:Common>{visible}</xr:Common>\r\n\t\t\t</Visibility>\r\n"
               "\t\t</Command>\r\n\t</CommandsVisibility>\r\n\t<CommandsPlacement>\r\n" + command
               + "\t\t\t<CommandGroup>NavigationPanelImportant</CommandGroup>\r\n\t\t\t<Placement>Auto</Placement>\r\n"
               "\t\t</Command>\r\n\t</CommandsPlacement>\r\n\t<GroupsOrder>\r\n"
               "\t\t<Group>NavigationPanelImportant</Group>\r\n\t</GroupsOrder>\r\n</CommandInterface>")
        yield "command-" + visible, {**base, sub + "/Ext/CommandInterface.xml": xml.encode("utf-8-sig")}
    yield from binding_controls(build)


def prerequisite(name):
    if name.startswith("binding-"):
        return name.replace("binding-", "attribute-", 1)
    if name.startswith("marking-"):
        return "track-owner"
    if name.startswith(("command-", "style-", "picture-")) and not name.endswith("-owner"):
        return name.split("-", 1)[0] + "-owner"
    if name == "role-reversed":
        return "role-owner"
    if name.startswith("filter-"):
        return name.replace("filter-", "register-", 1)
    if name == "report-schema":
        return "report-control"
    if name.startswith("Form."):
        return "empty-" + name.split(".")[1]
    if name.startswith(("dcs-", "template_fonts", "page_breaks/", "sheet-")):
        return "template-bodies"
    if name.startswith("typed-"):
        return name[6:].rsplit("-", 1)[0]
    if name.startswith(("localized-", "members-")):
        return "minimal-" + name.split("-", 1)[1]
    return None


def eligible(name, results):
    parent = prerequisite(name)
    return (results[name]["status"] == "exact"
            and (not parent or results.get(parent, {}).get("status") == "exact"))


def typed_with_controls(build):
    parents = set()
    for name, tree in typed_controls(build):
        parents.add(prerequisite(name))
        yield name, tree
    for name, tree in controls(build):
        if name in parents:
            yield name, tree


GROUPS = {"regular": 3, "typed": 4, "forms": 5, "assets": 6, "probes": 7, "resources": 8, "layout": 9,
          "buttons": 14, "profiles": 16}


def trial_trees(build, group, extension=False):
    check_inputs()
    index, probes = read_domains(build)
    factory = {"regular": controls, "typed": typed_with_controls, "forms": form_controls,
               "assets": asset_controls, "resources": resource_controls, "layout": layout_controls,
               "buttons": button_controls, "profiles": profile_controls,
               "probes": lambda profile: form_candidates(profile, index, probes)}[group]
    if extension:
        yield from extension_controls(build, None if group == "regular" else factory(build), GROUPS[group])
    else:
        yield from factory(build)


def edited(tree, fields, build):
    index, _ = read_domains(build)
    _, available = cases(tree, index, BUILDS[build])
    by_path, seen = defaultdict(dict), set()
    for item in fields:
        key, sep, value = item.partition("=")
        if not sep or key in seen or key not in available:
            raise ValueError(f"unknown or repeated field: {key}")
        seen.add(key)
        path, pos, old, domain = available[key]
        if value not in domain or value == old:
            raise ValueError(f"unsupported or unchanged value: {item}")
        by_path[path][pos] = value
    changed = tree.copy()
    for path, edits in by_path.items():
        changed[path] = splice(tree[path], edits)
    if not set(fields) <= cases(changed, index, BUILDS[build])[0]:
        raise ValueError("failed to materialize edits")
    return changed


def select(build, group, name, extension=False, fields=()):
    """Return the named source, its control chain and the optional base."""
    controls_by_name = {}
    for label, tree in trial_trees(build, group, extension):
        if label in controls_by_name:
            raise ValueError(f"duplicate trial: {label}")
        controls_by_name[label] = tree
    if name not in controls_by_name:
        raise ValueError(f"unknown trial: {name}")
    source = controls_by_name[name]
    result = {"source": edited(source, fields, build) if fields else source}
    if fields:
        result["control"] = source
    if parent := prerequisite(name):
        result["prerequisite" if fields else "control"] = controls_by_name[parent]
    if extension:
        result["base"] = read_tree(ROOT / build / "extensions/restructuring/input/base")
    return result


def publish(destination, trees):
    """Only write a new directory. Remove incomplete files if any write fails."""
    if not destination.parent.is_dir():
        raise ValueError("destination parent must exist")
    for key, tree in trees.items():
        if key not in {"source", "control", "prerequisite", "base"} or "Configuration.xml" not in tree:
            raise ValueError("invalid source root")
        for name in tree:
            if any(part in {"", ".", ".."} for part in name.split("/")) or "\\" in name or ":" in name:
                raise ValueError("invalid source path")
    destination.mkdir(exist_ok=False)
    try:
        for key, tree in trees.items():
            for relative, content in tree.items():
                path = destination / key / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(content)
    except BaseException:
        shutil.rmtree(destination)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", choices=BUILDS, required=True)
    parser.add_argument("--group", choices=GROUPS, required=True)
    parser.add_argument("--extension", action="store_true")
    parser.add_argument("--set", dest="fields", default=[], action="append", metavar="KEY=VALUE")
    parser.add_argument("--output", type=Path)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--case")
    choice.add_argument("--list", action="store_true")
    args = parser.parse_args()
    try:
        if args.list:
            if args.output or args.fields:
                parser.error("--list excludes --output and --set")
            for name, _ in trial_trees(args.platform, args.group, args.extension):
                print(name)
        else:
            if not args.output:
                parser.error("--case requires --output")
            trees = select(args.platform, args.group, args.case, args.extension, args.fields)
            publish(args.output, trees)
            print(json.dumps({name: len(tree) for name, tree in trees.items()}))
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
