# Embedded English sheets without cells

The three generated CommonForms exercise an empty sheet, a merged formatted sheet, and a named rectangle. They use an English language descriptor inside the spreadsheet. No application forms were copied.

## Native sources

Generate `corpus-empty-embedded-sheets` on 8.3.27.2342 (XML 2.20) and 8.5.1.1529 (XML 2.21) using generate.py and native_round_trip.py. Rebuild combined on 2342, on 1529 including 1150, and on 2214 including 2342. Keep the 2214 native85 storage rebuild from 8.5.1.1150 as the source for 2214 stored panels. On 1529 use its own combined as the panel source. Use stored_panels_set.py with XML normalization enabled. Native saves must preserve each modified body. The XML reconstruction must lose the generated internal bars without changing exported XML.

## Windows Designer on 8.3.27.2214

The 2214 installation had Designer only. The manifests identify its executable with `designer_sha256`. Use the same generated tree, dependency order and file comparisons as combine.py. Substitute these native batch commands for standalone server operations on that build, using a fresh file database per round.

1. Run `1cv8.exe CREATEINFOBASE File=<dir>;` with Russian locale.
2. Run `1cv8.exe DESIGNER /F <dir>` with `/LoadConfigFromFiles <tree>` for XML or `/LoadCfg <file>` for CF. Run `/UpdateDBCfg` separately.
3. Export with `/DumpConfigToFiles <output> -Format Hierarchical` and save with `/DumpCfg <file>`. Load the saved CF into another new database and repeat the export.
4. Compare paths and bytes except ConfigDumpInfo.xml. For stored panels also compare the normalized third XML round and check the extracted bodies.

Designer reported legacy input warnings about CovOwnedDefinedCatalog and UseInInterfaceCompatibilityMode. The two exports matched. Against the previous combined tree, the only changed existing file was Configuration.xml. The four added forms consist of the template and three variants.
