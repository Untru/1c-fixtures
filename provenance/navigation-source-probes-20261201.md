# Navigation source-probe context re-proof (2026-12-01)

Three existing generated XML probes were re-executed against the native
navigation corpus in fixture commit `44cba18e0acd7d27011da27ca1db9de2ba2c27bd`.
The original context was `c867cbe9eff03a001968f615324a11e0986375c0`.
The corpus manifest SHA256 changed from
`69db631fa4a8dfdb62f410ab0c1302b8ee7079aa6e063113918cf7c243454f3b` to
`79b5ee7969d94611583d23374821721044b5f834b393f82fc0f69c861d44f561`.
The published CF SHA256 changed from
`5b1e7d4bb694c531bc362530c37b7822da847146a07308d747be63fa24dddbc5` (114144 bytes)
to `7d770dc13752ae3c10c392ccb217a1471770a8d276e92911cb11c20801633203` (117594 bytes).
Both declared native trees, 36 and 38 content files respectively, were
checked by path, length and SHA256. Only the new CommonForm and its
descriptor, plus `Configuration.xml`, differ.

The selected journal ListForm and catalog EditListForm bodies and descriptors
are byte-identical between contexts. Extracting the two stored form bodies
from both published CFs gives exact old/new equality:

| Form | Stored bytes | SHA256 |
| --- | ---: | --- |
| Journal ListForm | 10517 | `6514ba071ba063458741eeb8dc5aa9108fe2666eae2d8bd1c56346aaa2f4ff49` |
| Catalog EditListForm | 10094 | `02389009226be459e5ae05e519cb4a3ec6514ff5c99785febbe332a429512531` |

The native binary is Windows `ibcmd` 8.5.1.1529, SHA256
`4dde71c1d061cc14c619255ec524b4ca8aca1f9bc38a92d1d766eb7d57721d20`,
matching the corpus manifest. Each case started from the complete published
38-file native XML tree. Its operation in `coverage-records/source-probes.json`
changed exactly one anchor occurrence in exactly one file. Each import used
a new isolated file infobase, locale `ru_RU`, and a separate work directory.

- `generated-user-settings-group`: native import with apply succeeded (exit 0).
  Native export, CF save, load into a second isolated file infobase, apply and
  second export succeeded (all exit 0). Both export trees contain all 38
  published content files byte-identically, with the inserted UserSettingsGroup
  normalized away, plus native-generated root `ConfigDumpInfo.xml` (6721 bytes,
  SHA256 `5e61bfc4b588ed9fac4fb461a05f6c7cc146e6d3cddfc950795369ff87daed7b`),
  identical in both rounds. The saved native CF SHA256 is
  `4623b279dcd32887d0f1abd5b77e8b75f36064ba1d734c1994d763234bee9d1d`.
- `legacy-create-by-parameter`: replacing the one existing CommandName
  with `Form.StandardCommand.CreateByParameter` resulted in a successful
  database creation followed by native XML import refusal (Windows exit
  `4294967295`, invalid form element command name `Form.StandardCommand.CreateByParameter`).
- `legacy-edit-list`: inserting the one form-level excluded `EditList`
  resulted in a successful database creation followed by native XML import
  refusal (Windows exit `4294967295`, invalid form element command name `EditList`).

Only the three manifest bindings change. Existing native fixture bodies,
stored rows, probe operations and native behaviors are unchanged. The
comparison is a re-proof of these minimal generated XML contracts, not a
claim of broader CF, SQL, or application parity.
