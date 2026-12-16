"""Prepare disposable CovCombined updates. Only the starting CFE is platform-proven."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil

from extension_transitions import (
    ROOT, add_member, add_report_assets, add_report_members, read, replace, rights, write,
)
from generate import rename

PLATFORMS = ("8.3.27.2214", "8.5.1.1150", "8.5.1.1529")


def baseline(source, platform):
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    variant, = manifest["variants"]
    if manifest["evidence"]["platform_version"] != platform or variant["status"] != "platform_proven":
        raise ValueError("expected a proven CovCombined baseline on the selected build")
    archive = base64.b64decode((source / variant["file"]["path"]).read_bytes())
    if hashlib.sha256(archive).hexdigest() != variant["file"]["decoded_sha256"]:
        raise ValueError("baseline CFE hash mismatch")
    native = source / "native"
    expected = {entry["path"]: entry["sha256"] for entry in variant["files"]}
    actual = {path.relative_to(native).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in (native / "CovCombined").rglob("*") if path.is_file()}
    if actual != expected:
        raise ValueError("baseline source inventory or hash mismatch")
    return archive, manifest["evidence"]["source_version"]


def note_attribute(document):
    attrs = re.findall(r'\t\t\t<Attribute uuid=".*?</Attribute>', read(document), re.S)
    note, = (attr for attr in attrs if "<Name>Note</Name>" in attr)
    return note


def structural_update(tree, donor):
    # Preserve the seeds and roster order of the original 1.2.0.7 -> 1.2.0.8 update.
    for kind, folder, old, new, last in (
        ("Catalog", "Catalogs", "Cov_Routes", "Cov_VerifiedAddition", "CovBase"),
        ("InformationRegister", "InformationRegisters", "Cov_Existing", "Cov_VerifiedRegister",
         "Cov_ReductionMissing"),
    ):
        descriptor = rename(read(donor / folder / f"{old}.xml"), old, new,
                            seed="sql-restructure/" + new)
        if kind == "InformationRegister":
            # rename also rewrites the name prefix of the referenced document.
            descriptor = replace(descriptor, "cfg:DocumentRef.Cov_VerifiedRegisterDoc",
                                 "cfg:DocumentRef.Cov_ExistingDoc")
        write(tree / folder / f"{new}.xml", descriptor.rstrip("\n"))
        add_member(tree, f"<{kind}>{last}</{kind}>", kind, new)
    doc = tree / "Documents/Cov_ExistingDoc.xml"
    extra = rename(note_attribute(doc), "Note", "RegressionTag",
                   seed="sql-restructure/Cov_ExistingDoc/RegressionTag")
    write(doc, replace(read(doc), "\t\t</ChildObjects>", extra + "\n\t\t</ChildObjects>"))


def owner_case(combined_base, target, *, different_names):
    """Vary only the second name of two catalog attributes sharing one UUID."""
    field = rename(note_attribute(combined_base / "Documents/Probe01.xml"), "Note", "SharedTag",
                   seed="combined-update/shared-tag")
    shutil.copytree(combined_base, target)
    for owner in ("CovExternalCatalog", "CovAdoptedType"):
        path = target / f"Catalogs/{owner}.xml"
        if different_names and owner == "CovAdoptedType":
            field = field.replace(">SharedTag<", ">OtherTag<")
        write(path, replace(read(path), "<ChildObjects/>", f"<ChildObjects>\n{field}\n\t\t</ChildObjects>"))


def generate(platform, root):
    if platform not in PLATFORMS:
        raise ValueError(f"unsupported build: {platform}")
    if root.resolve().is_relative_to(ROOT):
        raise ValueError("choose a disposable directory outside the corpus")
    source = ROOT / "coverage" / platform / "extensions/combined-real-world"
    archive, edition = baseline(source, platform)
    root.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source / "input/base", root / "base")
    shutil.copytree(source / "native/CovCombined", root / "before")
    (root / "before.cfe").write_bytes(archive)

    update = root / "update"
    shutil.copytree(root / "before", update)
    config = update / "Configuration.xml"
    write(config, replace(read(config), "<Version>1.2.0.7</Version>", "<Version>1.2.0.8</Version>"))
    donor_build = "8.5.1.1150" if platform == "8.5.1.1529" else platform
    structural_update(update, ROOT / "coverage" / donor_build / "extensions/restructuring/input/update")

    combined, base = root / "combined", root / "combined-base"
    shutil.copytree(update, combined)
    shutil.copytree(root / "base", base)
    config = combined / "Configuration.xml"
    write(config, replace(read(config), "<Version>1.2.0.8</Version>", "<Version>1.2.0.9</Version>"))
    add_report_members(base, combined, edition, "CovBase", 2)
    rights(combined, 2, edition)
    add_report_assets(combined, edition)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=PLATFORMS)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    generate(args.platform, args.destination)
