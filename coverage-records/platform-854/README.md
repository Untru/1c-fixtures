# File publication on 8.5.4.2072

These synthetic witnesses originate in
[ShapaPro's file profile work](https://github.com/Untru/ibcmd-rs/tree/20617e8e8d3a26eaf8822c1c70298949956936a3/tests/fixtures/native-evidence/platform-854)
and [the original measurement](https://github.com/Untru/ibcmd-rs/blob/20617e8e8d3a26eaf8822c1c70298949956936a3/openspec/changes/add-platform-854/evidence/file.md).
The input was the public
[CovLegacyCompat81 corpus](https://github.com/Untru/1c-fixtures/tree/2c8a80fc58001fbbf826038251bdbda28554f3d3/coverage/8.3.27.2214/corpus-legacy-compat81-configuration/native).
The compatibility mode was changed from Version8_1 to Version8_3_27 before
publication on Windows x64 using the 8.5.4.2072 file database, ru_RU.

The reference run imported and applied the tree, exported XML and saved a CF.
The saved CF was loaded and applied to another empty database. Both routes
produced the same service payloads. No application data is included.

- `modern.cf.b64` encodes the measured CF. Its decoded length is 83,935 bytes
  and its SHA-256 is `e6bf822516d3465fcad9485fd748533784c56924e73880ff1b87b05b13347924`.
- `xml/` holds all 14 exported files in XML dialect 2.22, including the
  version inventory and the synthetic module.
- `DBSchema.txt`, `DBNames.txt` and 16 `.si` files are the serialized schema
  and inflated service values after the first publication.

Hashes of the stored files are in the root corpus index. The XML and service
files preserve the original bytes. No expected output was regenerated.
