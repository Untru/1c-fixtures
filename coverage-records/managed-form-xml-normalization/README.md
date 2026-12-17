# Managed form XML normalization and a standard command in layout fallback

This is a clean-room **source probe with an assembled control configuration**,
not a native-proven new corpus variant. The independent donor is the public, native-proven
[`CovCompatibleTable`](../../coverage/8.5.1.1150/corpus-compatible-form-layouts)
on 1C 8.5.1.1150 / XML 2.21. No application XML, database, or customer data is
needed. Each individual probe replaces only one form layout in the temporary
export of either CF.

- [`combined-source/`](combined-source/) is the complete input tree:
  [`Configuration.xml`](combined-source/Configuration.xml), a language, nine
  common-form descriptors, and nine ready-to-open
  [`Form.xml` layouts](combined-source/CommonForms/), including the failing
  variants exactly as used by the runner.
- [`offline-control.cf.b64`](offline-control.cf.b64) is one assembled CF
  containing **all nine named forms** with their explicit control values.
  [Its manifest](offline-control.json) records the build, size and checksum.
  Two independent builds each exported all nine matching control layouts.
  Binary hashes can differ across builds; the recorded checksum pins the
  checked-in CF, and the comparison is against the control XML.

The combined input tree intentionally retains the sparse-table refusal:
`cf bootstrap --base-free` on that exact tree reports
`CovSparseTableClose` and does not write a CF. The assembled control keeps
the same names and uses the working counterpart for each failure. It is
not the established platform corpus's `combined`, and must not be used
as native expected bytes.

Run from the fixture repository:

```text
python -X utf8 coverage-records/managed-form-xml-normalization/repro.py control
python -X utf8 coverage-records/managed-form-xml-normalization/repro.py sparse-close
python -X utf8 coverage-records/managed-form-xml-normalization/repro.py implicit-title
python -X utf8 coverage-records/managed-form-xml-normalization/repro.py implicit-string
python -X utf8 coverage-records/managed-form-xml-normalization/repro.py input-order
python -X utf8 coverage-records/managed-form-xml-normalization/repro.py --combined sparse-close
python -X utf8 coverage-records/managed-form-xml-normalization/repro.py --combined implicit-defaults
```

Use `--ibcmd-rs <binary>` to compare builds. The script uses only
`ibcmd-rs cf export` and `cf load`; no 1C installation, SQL connection or native
`ibcmd` is needed. It verifies the selected archive and removes the
temporary files even if a command is refused. It passes through the converter's
exit status. When a load succeeds, it re-exports the changed CF and shows a
form diff, if any.

## Check or rebuild

Run these commands from the fixture repository. Use a new directory for each
of the output paths:

```text
python -B coverage-records/managed-form-xml-normalization/bundle.py check
python -B coverage-records/managed-form-xml-normalization/bundle.py materialize --canonical --output control-source
ibcmd-rs cf bootstrap --base-free --platform 8.5.1.1150 control-source control.cf
ibcmd-rs cf export --platform 8.5.1.1150 control.cf control-readback
```

The tracked archive can also be opened after Base64 decoding it into a new
`control.cf`. To compare, inspect the nine layouts under
`control-source/CommonForms/*/Ext/Form.xml` against the exported files.

## Observations

Observed with `ibcmd-rs 0.9.0`, executable SHA-256
`99d292200f2578b6737d0c03fcd3aa78ab63821ae78bb37b6f9859bc0c6b85c3`.

| Case | Input difference | Observed result |
| --- | --- | --- |
| `control` | No edits. Compare the public native form with `cf export`. | Equal. |
| `sparse-close` | Add a command-bar button for `Form.StandardCommand.Close` and omit the table's `ExtendedTooltip`. | Native form writer refuses the table; the fallback fails to resolve `Form.StandardCommand.Close`. |
| `close-with-tooltip` | Same button, with the public donor's table tooltip left in place. | Load and re-export agree. |
| `implicit-title` | Add a label decoration whose `Title` omits the `formatted` attribute. | Back-export comparison refuses the form. |
| `implicit-string` | Add a form parameter of type `xs:string` without `StringQualifiers`. | Back-export comparison refuses the form. |
| `implicit-defaults` | Combine the two omitted defaults. | Back-export comparison refuses the form. |
| `explicit-defaults` | Same label and parameter, with `formatted="false"`, `Length=0` and `AllowedLength=Variable` explicit. | Load and re-export agree. |
| `input-order` | Add a table input with `Title` before `ReadOnly`. | Back-export comparison refuses the form. |
| `order-control` | Same input, with `ReadOnly` before `Title`. | Load and re-export agree. |

The failing cases separate two paths: incomplete form layout triggers an
unsupported fallback command reference; omitted defaults and property order
trigger the comparison after compiling. These offline probes reproduce the
symptoms but do not assert the native platform's acceptance of the edited
trees or certify MSSQL extension staging/activation. Keep that check separate,
and put converter regression assertions in the consumer repository.
