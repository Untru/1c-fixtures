"""Offline source probe using only the public managed-table CF."""

import argparse
import base64
import difflib
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile


PLATFORM = "8.5.1.1150"
RECORD = pathlib.Path(__file__).resolve().parent
CORPUS = RECORD.parents[1]
DONOR = CORPUS / "coverage" / PLATFORM / "corpus-compatible-form-layouts"
FORM = pathlib.Path("CommonForms/CovCompatibleTable/Ext/Form.xml")
COMBINED_SOURCE = RECORD / "combined-source"
CASES = {
    "control": "CovManagedFormControl",
    "sparse-close": "CovSparseTableClose",
    "close-with-tooltip": "CovTableCloseWithTooltip",
    "implicit-title": "CovImplicitTitleFormatting",
    "implicit-string": "CovImplicitStringQualifiers",
    "implicit-defaults": "CovImplicitFormDefaults",
    "explicit-defaults": "CovExplicitFormDefaults",
    "input-order": "CovInputPropertyOrder",
    "order-control": "CovInputPropertyOrderControl",
}

SPARSE_BAR = """\
	<AutoCommandBar name="FormCommandBar" id="-1">
		<ChildItems>
			<Button name="Dismiss" id="201">
				<Type>CommandBarButton</Type>
				<CommandName>Form.StandardCommand.Close</CommandName>
				<ExtendedTooltip name="DismissTooltip" id="202"/>
			</Button>
		</ChildItems>
	</AutoCommandBar>"""

TITLE_WITH_IMPLICIT_FORMAT = """\
		<LabelDecoration name="Explanation" id="203">
			<Title>
				<v8:item>
					<v8:lang>ru</v8:lang>
					<v8:content>Образец</v8:content>
				</v8:item>
			</Title>
			<ContextMenu name="ExplanationContextMenu" id="204"/>
			<ExtendedTooltip name="ExplanationTooltip" id="205"/>
		</LabelDecoration>"""

UNQUALIFIED_PARAMETER = """\
	<Parameters>
		<Parameter name="FilterText">
			<Type>
				<v8:Type>xs:string</v8:Type>
			</Type>
		</Parameter>
	</Parameters>"""

TABLE_COLUMN = """\
			<ChildItems>
				<InputField name="ProbeValue" id="206">
					<DataPath>Rows.Value</DataPath>
{properties}
					<ContextMenu name="ProbeValueContextMenu" id="207"/>
					<ExtendedTooltip name="ProbeValueTooltip" id="208"/>
				</InputField>
			</ChildItems>"""

COLUMN_TITLE = """\
					<Title>
						<v8:item>
							<v8:lang>ru</v8:lang>
							<v8:content>Строка</v8:content>
						</v8:item>
					</Title>"""


def replace_one(text, needle, replacement):
    if text.count(needle) != 1:
        raise ValueError(f"Expected one occurrence of {needle!r} in the public donor")
    return text.replace(needle, replacement, 1)


def mutate(text, case, *, canonical=False):
    if case in ("sparse-close", "close-with-tooltip"):
        text = replace_one(text, '\t<AutoCommandBar name="FormCommandBar" id="-1"/>', SPARSE_BAR)
        if case == "sparse-close" and not canonical:
            text = replace_one(
                text, '\n\t\t\t<ExtendedTooltip name="ProbeРасширеннаяПодсказка" id="4"/>', ""
            )
    if case in ("implicit-title", "implicit-defaults", "explicit-defaults"):
        title = TITLE_WITH_IMPLICIT_FORMAT
        if case == "explicit-defaults" or canonical:
            title = title.replace("<Title>", '<Title formatted="false">')
        text = replace_one(text, "\t</ChildItems>", title + "\n\t</ChildItems>")
    if case in ("implicit-string", "implicit-defaults", "explicit-defaults"):
        param = UNQUALIFIED_PARAMETER
        if case == "explicit-defaults" or canonical:
            param = param.replace(
                "</v8:Type>",
                "</v8:Type>\n"
                "\t\t\t\t<v8:StringQualifiers>\n"
                "\t\t\t\t\t<v8:Length>0</v8:Length>\n"
                "\t\t\t\t\t<v8:AllowedLength>Variable</v8:AllowedLength>\n"
                "\t\t\t\t</v8:StringQualifiers>",
            )
        text = replace_one(text, "</Form>", param + "\n</Form>")
    if case in ("input-order", "order-control"):
        readonly = "\t\t\t\t\t<ReadOnly>true</ReadOnly>"
        properties = [COLUMN_TITLE, readonly]
        if case == "order-control" or canonical:
            properties.reverse()
        column = TABLE_COLUMN.format(properties="\n".join(properties))
        text = replace_one(text, "\t\t</Table>", column + "\n\t\t</Table>")
    return text


def run(tool, *args):
    result = subprocess.run(
        [tool, "cf", *map(str, args)],
        capture_output=True, encoding="utf-8", errors="replace", timeout=60, check=False,
    )
    print(f"ibcmd-rs cf {args[0]}: exit {result.returncode}")
    if result.stderr.strip():
        print(result.stderr.strip())
    if result.returncode and result.stdout.strip():
        print(result.stdout.strip())
    return result.returncode


def checked_archive(directory, metadata):
    encoded = directory / metadata["path"]
    data = base64.b64decode(encoded.read_bytes())
    if len(data) != metadata["decoded_size"] or hashlib.sha256(data).hexdigest() != metadata["decoded_sha256"]:
        raise ValueError("Fixture CF does not match its manifest")
    return data


def archive(combined):
    if combined:
        manifest = json.loads((RECORD / "offline-control.json").read_text(encoding="utf-8"))
        return checked_archive(RECORD, manifest["archive"])
    manifest = json.loads((DONOR / "manifest.json").read_text(encoding="utf-8"))
    return checked_archive(DONOR, manifest["configuration_cf"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ibcmd-rs", default="ibcmd-rs")
    parser.add_argument("--combined", action="store_true", help="use the assembled nine-form offline control CF")
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    parent = pathlib.Path(tempfile.gettempdir()).resolve(strict=True)
    before = shutil.disk_usage(parent).free
    if before < 64 * 1024 * 1024:
        parser.error("The temporary drive needs at least 64 MiB of free space for this probe")
    with tempfile.TemporaryDirectory(prefix="ibcmd-managed-form-normalization-", dir=parent) as temp:
        scratch = pathlib.Path(temp).resolve(strict=True)
        if scratch.parent != parent:
            raise ValueError("Temporary directory escaped the chosen directory")
        print(f"scratch: {scratch}; free before: {before} bytes", flush=True)
        try:
            base, source, output, check = (
                scratch / name for name in ("base.cf", "source", "edited.cf", "readback")
            )
            variant = pathlib.Path("CommonForms") / CASES[args.case] / "Ext" / "Form.xml"
            target = variant if args.combined else FORM
            expected_layout = COMBINED_SOURCE / variant
            base.write_bytes(archive(args.combined))
            status = run(args.ibcmd_rs, "export", base, source, "--platform", PLATFORM)
            if status == 0 and args.case == "control":
                expected = expected_layout if args.combined else DONOR / "native" / FORM
                same = expected.read_text(encoding="utf-8-sig") == (source / target).read_text(encoding="utf-8-sig")
                print(f"Expected control vs. ibcmd-rs export: {'equal' if same else 'different'}")
                status = int(not same)
            elif status == 0:
                form_path = source / target
                edited = expected_layout.read_text(encoding="utf-8-sig")
                if edited == form_path.read_text(encoding="utf-8-sig"):
                    print("Source case already matches the exported control; no load needed.")
                else:
                    shutil.copyfile(expected_layout, form_path)
                    status = run(args.ibcmd_rs, "load", "--base", base, source, output, "--platform", PLATFORM)
                    if status:
                        print(f"edited output exists after refusal: {output.exists()}")
                    else:
                        status = run(args.ibcmd_rs, "export", output, check, "--platform", PLATFORM)
                        if status == 0:
                            back = (check / target).read_text(encoding="utf-8-sig")
                            for line in difflib.unified_diff(
                                edited.splitlines(), back.splitlines(), "source", "readback", lineterm=""
                            ):
                                print(line)
        finally:
            size = sum(p.stat().st_size for p in scratch.rglob("*") if p.is_file())
            print(f"scratch before cleanup: {size} bytes")
    print(f"scratch absent: {not scratch.exists()}; free after: {shutil.disk_usage(parent).free} bytes")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
