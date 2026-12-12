"""Portable property index for synthetic inputs. See trial_inputs/NOTICE.md."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

INPUTS = Path(__file__).resolve().with_name("trial_inputs")
BUILDS = {"8.3.27.2214": "2.20", "8.5.1.1150": "2.21"}
MD = "http://v8.1c.ru/8.3/MDClasses"
FORM = "http://v8.1c.ru/8.3/xcf/logform"
CORE = "{http://v8.1c.ru/8.1/data/core}"


READABLE = "{http://v8.1c.ru/8.3/xcf/readable}"
APP = "{http://v8.1c.ru/8.2/managed-application/core}"
EMBEDDED = {
    "{http://v8.1c.ru/8.2/roles}Rights",
    "{http://v8.1c.ru/8.3/xcf/extrnprops}CommandInterface",
    "{http://v8.1c.ru/8.3/xcf/extrnprops}ExtPicture",
    "{http://v8.1c.ru/8.2/data/spreadsheet}document",
    "{http://v8.1c.ru/8.1/data-composition-system/schema}DataCompositionSchema",
}
DCS = {f"{{http://v8.1c.ru/8.1/data-composition-system/{part}}}"
       for part in ("settings", "core", "schema", "area-template")}


def properties_in(root, index, edition):
    """Yield only direct model edges, retaining the node for controlled mutations."""
    embedded = root.tag in EMBEDDED
    if root.get("version", edition if embedded else None) != edition:
        return
    if root.tag == f"{{{MD}}}MetaDataObject" and len(root) == 1 and root[0].tag.startswith(f"{{{MD}}}"):
        prefix = f"{{{MD}}}"
        owner = root[0].tag[len(prefix):]
    elif embedded or root.tag == f"{{{FORM}}}Form":
        uri, owner = root.tag.split("}")
        prefix = uri + "}"
    else:
        return
    direct = DCS if owner == "DataCompositionSchema" else {prefix}
    for node in root.iter():
        uri, _, element = node.tag.partition("}")
        ns = uri + "}"
        if ns == CORE or (ns == APP and owner == "Configuration" and element == "functionality"):
            children, allowed = node, {ns}
        elif ns in direct:
            if (owner, element) in {("ExtPicture", "Picture"), ("CommandInterface", "Visibility")}:
                children, allowed = node, {READABLE}
            elif (owner, element) in {("document", "line"), ("StyleItem", "Value")}:
                children, allowed = node, {"{http://v8.1c.ru/8.1/data/ui}"}
            elif element == "valueType" and owner == "DataCompositionSchema":
                children, allowed = node, {CORE}
            elif element in ("Type", "UsePurposes", "Source"):
                children, allowed = node, {CORE}
            elif element in ("InputByString", "RegisterRecords", "Content", "RegisteredDocuments", "Use", "Documents"):
                children, allowed = node, {READABLE}
            elif embedded or owner == "Form":
                children, allowed = node, direct
            else:
                children, allowed = node.find(prefix + "Properties"), {prefix}
        else:
            continue
        if children is None:
            continue
        for child in children:
            uri, _, field = child.tag.partition("}")
            if uri + "}" not in allowed:
                continue
            match = index.get((owner, element, field))
            if match:
                yield match[0], match[1], child


def observe(root, index, edition):
    seen = set()
    for key, literals, child in properties_in(root, index, edition):
        seen.add(key)
        if child.text in literals and len(child) == 0:
            seen.add(f"{key}={child.text}")
    return seen


def projection(build):
    return json.loads((INPUTS / "domains.json").read_text(encoding="utf-8"))[build]


def read_domains(build):
    index, probes = {}, {}
    for owner, element, prop, key, values, extras in projection(build):
        route = owner, element, prop
        if key in probes or route in index:
            raise ValueError(f"duplicate trial property: {key}")
        index[route] = key, set(values)
        probes[key] = extras
    if not index:
        raise ValueError(f"empty trial profile: {build}")
    return index, probes


def check_inputs():
    manifest = json.loads((INPUTS / "sources.json").read_text(encoding="utf-8"))
    for name, source in manifest["files"].items():
        if hashlib.sha256((INPUTS / name).read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"trial input changed: {name}")
