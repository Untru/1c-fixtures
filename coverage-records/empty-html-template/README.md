# Native witness: empty HTML template with CDI

Measured 2026-12-03, public synthetic configuration only. The seed
`base.cf.b64` is a native 8.3.27.2214 save, before replacing the HTML body.
It contains the configuration root and Russian language from
`coverage/8.3.27.2342/commontemplates/native` and only its
`CovTemplateType_HTMLDocument` template (all other template declarations
omitted from ChildObjects). To create a real body row, the public synthetic
`CovErpParityHelpNoExt` Help.xml and Help directory from
`coverage/8.3.27.2214/corpus-erp-parity-regressions/native` were copied as
`Ext/Template.xml` and `Ext/Template/` under the template.

Import that tree, apply, and save with native ibcmd. Replace only
`e450175d-1295-5a58-ac3b-5e724ff413d2.0` using the existing public
`../empty-html.txt` body (BOM + `{5,0,0}`) through CF overlay.
The overlay container assembler was built from commit
`8aac99687e610b32e84250baab159f80560d5b4e` (binary SHA-256
`5828b2bc54bc7d60bd281701d39890eb355921cff1937e38f5cdebe0e4b2f206`);
it replaces that packed record and updates its stored version. The exact
input to both native writers is preserved as `empty-overlay.cf.b64` because
a new overlay generates a different version UUID. Native ibcmd provides the
expected XML.

On each exact build in proof.json: load into a disposable file database,
apply, export, native-save CF, load/apply in a second disposable database,
and export again. All five native commands succeeded on each build. All
three non-CDI files matched across both rounds on each build, and the
complete target CDI Metadata line (including id and configVersion) was
identical across both rounds and both builds. No template body directory
or sidecars were emitted. proof.json pins the descriptor hashes, exact CDI
line and native binary hashes. This is a stored-record witness, not a
claim that importing an empty XML tree creates that physical row.
