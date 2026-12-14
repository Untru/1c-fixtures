# Synthetic report probes · Untru/ibcmd-rs#1123

These are small inputs, outside the native corpus. They are neither platform
evidence nor expected outputs. Do not add them to combined native configurations
until independently proven. Labels identify the report and the isolated feature,
not proof that a particular input is valid on 1C. Run the generator tests from
the repository root with Python 3.12 or later.

    python -B -m unittest discover -s tools/coverage -p test_report_trials.py

The consumer supplies the executable and the assertions. Import report_trials
from tools/coverage to enumerate the following inputs.

| Function or file | Source and scope |
| --- | --- |
| plain_cases | #1111, #1112, #1118. Five reduced public 8.3.27.2342 CovTemplate trees projected to EDT by ibcmd-rs v0.0.5-alpha. Only metadata and project scaffolding retained. |
| extension_cases, register_base | #1113, #1114, #1116, #1120, #1121. Adapted public bound-language and extension-adoption examples in ibcmd-edt/tests/fixtures at d29e82ecc. Synthetic extension version 1.0.0.2. The base register matches both adopted UUIDs and Key length. |
| implicit_adoption_cases | #1121. Catalog, Document and Report each have two variants. Only the owner loses its base UUID and matching Checked flag. Nested bindings stay intact. The report follows the public InheritedBareReport fixture in ibcmd-edt/tests/fixtures/extension-adoption at 48ac1c58c. |
| form_cases, reference_cases | #1110, #1117. Generated common forms for 8.3.27.2214 and 8.5.1.1150. Typed columns and section fields cover reference paths and saved field ownership. Dotted paths isolate resolution, without claiming a full application object model. OnChange is bound to a string. The spreadsheet contains a text cell and a line with a v8ui:style child. Sheet layout derived from ibcmd-form-writer embedded_spreadsheet.rs at d29e82ecc. |
| movement_form | #1117. The document CovRsRecorder in corpus-recordset-references records movements in CovRsBeta. The form binds Active or LineNumber through RegisterRecords and the table's current row. |
| sources | #1110, #1117. One source and one or four record tables. Public CovNestedEDS_TableRecord pair from Untru/1c-fixtures@bb31bffce5a7c9f1cf3f296b529f96ebf640c6bf, coverage/8.3.27.2214/corpus-nested-external-data-source/native. Additional names and UUIDs generated. |
| context_cases | #1119, #1122. Repeated sibling UUIDs across owners, omitted extension purpose with adopted membership, and ordinary input in extension context. |
| containers | #1108, #1109. Single page header substitutions on the public basic extension, not historical CFE payloads. The 217 headers have one feature and storage codes 80314 and 80317. The 216 variant has 80317 and no features. |
| 1066-adjacent.xml | Two adjacent CommonModule references in one line. |
| 1106-gantt.csv | Four version-17 input combinations from #1106. Apply to the first 27 fields of the consumer's existing multiple-levels Gantt example. |
| 1115-template.txt | System property identifier visible in all six diagnostics. |

The second pass uses the structural observations from the sanitized Linux
0.0.2-alpha report set (14 issues, 73 file digests verified). The inputs were
reconstructed independently. The line width and style literal, labels and
payload data are examples. The layout and standard namespace are observed.
The extension flags are tested individually and as reduced pairs. Only the
Extended state was observed for commandInterface, mainSectionCommandInterface,
logo and splash. The source without a purpose retains its adopted membership.

No private application XML, source trees, binary templates or converted
expectations are included. The main profile is 8.3.27. Form trials also run on 8.5.1.
