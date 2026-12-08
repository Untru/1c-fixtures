"""Materialize the documented probes as one XML configuration (not a native oracle)."""

import argparse
import pathlib
import uuid
import xml.etree.ElementTree as ET

from repro import CASES, DONOR, FORM, RECORD, mutate, replace_one


CONTROLS = {"control", "close-with-tooltip", "explicit-defaults", "order-control"}
DONOR_NAME = FORM.parts[1]
SCOPE = uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/Untru/1c-fixtures/managed-form-xml-normalization")
DEFAULT_OUTPUT = RECORD / "combined-source"


def encoded(text):
    return text.encode("utf-8-sig")


def source_files(controls_only, canonical):
    native = DONOR / "native"
    base = DONOR / "input" / "base"
    cases = {case: name for case, name in CASES.items() if not controls_only or case in CONTROLS}

    configuration = (base / "Configuration.xml").read_text(encoding="utf-8-sig")
    root = ET.fromstring(configuration)
    original_uuid = root[0].attrib["uuid"]
    configuration = replace_one(
        configuration, f'<Configuration uuid="{original_uuid}">', f'<Configuration uuid="{SCOPE}">'
    )
    configuration = replace_one(
        configuration, "<Name>Конфигурация</Name>", "<Name>CovManagedFormNormalization</Name>"
    )
    entries = "".join(f"\t\t\t<CommonForm>{name}</CommonForm>\n" for name in cases.values())
    configuration = replace_one(configuration, "\t\t</ChildObjects>", entries + "\t\t</ChildObjects>")
    files = {
        pathlib.Path("Configuration.xml"): encoded(configuration),
        pathlib.Path("Languages/Русский.xml"): (base / "Languages" / "Русский.xml").read_bytes(),
    }

    donor_descriptor = (native / "CommonForms" / f"{DONOR_NAME}.xml").read_text(encoding="utf-8-sig")
    donor_uuid = ET.fromstring(donor_descriptor)[0].attrib["uuid"]
    donor_layout = (native / FORM).read_text(encoding="utf-8-sig")
    for case, name in cases.items():
        descriptor = replace_one(donor_descriptor, f"<Name>{DONOR_NAME}</Name>", f"<Name>{name}</Name>")
        form_uuid = uuid.uuid5(SCOPE, name)
        descriptor = replace_one(
            descriptor, f'<CommonForm uuid="{donor_uuid}">', f'<CommonForm uuid="{form_uuid}">'
        )
        files[pathlib.Path("CommonForms") / f"{name}.xml"] = encoded(descriptor)
        layout = mutate(donor_layout, case, canonical=canonical)
        files[pathlib.Path("CommonForms") / name / "Ext" / "Form.xml"] = encoded(layout)

    for data in files.values():
        ET.fromstring(data)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("materialize", "check"))
    parser.add_argument("--output", type=pathlib.Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--controls-only", action="store_true")
    parser.add_argument("--canonical", action="store_true", help="use explicit control XML for all selected forms")
    args = parser.parse_args()
    files = source_files(args.controls_only, args.canonical)
    if args.action == "materialize":
        args.output.mkdir(parents=True, exist_ok=False)
        for path, data in files.items():
            dest = args.output / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    else:
        disk_files = {path.relative_to(args.output) for path in args.output.rglob("*") if path.is_file()}
        if disk_files != files.keys():
            raise SystemExit(f"Missing or unexpected files: {disk_files ^ files.keys()}")
        for path, data in files.items():
            if (args.output / path).read_bytes() != data:
                raise SystemExit(f"Content differs: {path}")
    print(f"{len(files)} XML files; {len(CONTROLS) if args.controls_only else len(CASES)} common forms.")


if __name__ == "__main__":
    main()
