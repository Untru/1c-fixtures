# Absent root AutoCommandBar — 2026-12-02

The generated empty managed form `CovRootAutoCommandBarAbsent` is platform-proven
on 8.3.27.2214/XML 2.20 and 8.5.1.1529/XML 2.21. Native root formats 50/59
declare no stored root command bar, while native XML materializes
`<AutoCommandBar name="" id="-1"/>`. Both native CF rounds agree outside
`ConfigDumpInfo.xml`. Expected XML is produced only by native 1C.

## Initial proof against b914

The following first-stage hashes and counts describe commit `d9d7aa83`.
Its completed Native runs are retained; the final merge proof follows below.

The complete dependency graph is rebuilt, including legacy input coordinates:

```text
combine.py --platform 8.3.27.2214 --xml-version 2.20 --root coverage/8.3.27.2214 --include-root coverage/8.3.27.2342 --ibcmd <native27> --work <fresh27>
combine.py --platform 8.5.1.1529 --xml-version 2.21 --root coverage/8.5.1.1529 --include-root coverage/8.5.1.1150 --ibcmd <native85> --work <fresh85>
```

`native_rebuild_set.py` rebuilds the full 27 combined recipes through native
8.5.1.1150, then validates them on 8.3.27.2214. `stored_panels_set.py` rebuilds
both stored-panel derivatives with `--verify-xml-normalization`. The recipe
records the actual labelled storage assembler/extractor; its commit and SHA
are also in the accompanying JSON. The absent-root form is kept byte identical
and independently checked after native save. Present panels keep their existing
overlay rule. Unknown or malformed presence/count framing is rejected.

All old variant names/statuses, dependency paths and native file paths remain.
Every old object file has the same SHA-256 as at the pinned baseline. Each
`Configuration.xml` changes only by one added form roster line. The exact
manifests, CF hashes, producer hashes and counts are in
[the machine-readable receipt](root-auto-command-bar-20261202.json).

| Set | Variants before / after | Files before / after |
|---|---:|---:|
| `coverage/8.3.27.2214/corpus-managed-forms` | 24 / 25 | 48 / 50 |
| `coverage/8.5.1.1529/corpus-modern-forms` | 12 / 13 | 24 / 26 |
| `coverage/8.3.27.2214/combined` | 1020 / 1021 | 2514 / 2516 |
| `coverage/8.5.1.1529/combined` | 1452 / 1453 | 4296 / 4298 |
| `coverage/8.3.27.2214/combined-native85-storage` | 1020 / 1021 | 2514 / 2516 |
| `coverage/8.5.1.1529/combined-stored-command-panels` | 1452 / 1453 | 4296 / 4298 |
| `coverage/8.3.27.2214/combined-stored-command-panels` | 1020 / 1021 | 2514 / 2516 |

The panel recipes validate 930 stored profiles on 27 and 1793 on 85, plus
one unchanged absent-root form on each platform. Each native save retains
the exact stored payload; XML normalization is separately replayed and checked.

Coverage producer Python tests: 46 pass.

`python tools/verify_corpus.py --write-index`: PASS; 39,864 files and 254
native-proven sets. This command validates all native proofs and dependencies,
writes the index, then executes the complete inventory readback verification.

## Integration with newer main

The feature also includes `fe779c02` without losing its table-marks variant,
source-probe bindings or two separate nested catalog-hierarchy sets. Only the
affected 85 combined and stored-panel derivative were rebuilt. Their fresh
infobases and outputs use explicit, completed runtime workspaces of the same
8.5.1.1529 build. The default workspace selection is unchanged. No saved
expected data, reports or earlier run logs were reused as mutable runtime data.

A complete audit covers all 254 sets from b914, all 254 from d9d7, and all 256
from fe779: 39,899 paths in their union. All previous names, statuses, dependency
paths and native object bytes remain. Configuration XML changes are restricted
to the exact newly added form roster lines. The final 85 combined and panel
sets have 1454 variants and 4300 files each. Native save checks 1794 stored
profiles and one byte-identical absent-root form. Native XML normalization
retains the entire observable XML tree and separately validates the stored
profiles; the absent-root byte comparison refers to the CF-save step.

The workspace option has a failing-first forwarding regression and a preserved
default-path control. All 48 Python tests pass. The accompanying JSON preserves
both the historical initial proof and the complete final parent audit, current
manifest/CF hashes, actual runtime tool-source hashes and log hashes.

Final merged integrity validation (`verify_corpus.py --write-index`, including
complete inventory readback): PASS; 39,899 files and 256 native-proven sets.
