# Writer regression witnesses

Native measurements use installed 8.3.27.2214 / XML 2.20 and
8.5.1.1529 / XML 2.21. Each manifest records tool/input/CF/oracle hashes;
the second native export equals the first outside ConfigDumpInfo.xml.

- `corpus-erp-parity-regressions` now also has an 8.5.1.1529 set. Its
  report form contains an automatic-color button and an explicit red sibling:
  the native 2.21 writer omits the former's BackColor and retains the latter.
  Catalog unresolved bilingual paths and standard-style ordering reuse the
  independently generated ERP regression inputs, rather than application XML.
- `corpus-release-list-rules` measures a nil list parameter with both
  `useRestriction` and `valueListAllowed` enabled. The native result retains
  the parameter without its nil value. Separate command probes preserve
  platform refusals: 8.3.27 rejects DeselectAll and ClearTableMarksAppearance;
  8.5.1.1529 accepts DeselectAll but rejects ClearTableMarksAppearance.
- `corpus-release-sheet-colors` measures palette Gray and an explicit red
  control. 8.5.1.1529 accepts both. 8.3.27 rejects palette Gray and accepts
  red. A rejected input is not an equal-output witness; its refusal remains
  in the manifest.
- `8.3.27.2214/corpus-release-list-rules-from85` and
  `corpus-release-sheet-colors-from85` keep the unchanged native 8.5 CF.
  Two independent 8.3.27 loads/exports prove omission of the stored
  DeselectAll command and Gray-to-auto conversion, with red retained.
  Their V76 configuration root remains outside the converter's admitted
  2.20 root profile. These are body-writer witnesses; they do not claim a
  complete CF-to-2.20 conversion. The consumer keeps that refusal visible.

The stored ClearTableMarksAppearance experiment is not included as an export
regression. Both native writers canonicalized away the swapped command on
the tested DynamicList owner, so saving its CF made that probe inert.
Ownership needs a separate positive witness; it cannot justify a broad
profile-only filter.

Both combined configurations are rebuilt with all previous sibling sets:
8.3.27.2214 includes 8.3.27.2342 inputs, and 8.5.1.1529 includes 8.5.1.1150
inputs. New accepted variants are included as well. Individual manifests,
not this note, are the authoritative counts and hashes.

Reproduction from this repository root (use a new scratch directory):

```text
python tools/coverage/generate.py coverage/<build>/<set> <scratch>/tree
python tools/coverage/native_round_trip.py --ibcmd <native-ibcmd> --platform <build> --xml-version <version> --set coverage/<build>/<set> --tree <scratch>/tree --work <scratch>/proof
python tools/coverage/combine.py --ibcmd <native-ibcmd> --platform <build> --xml-version <version> --root coverage/<build> --include-root coverage/<sibling-build> --work <scratch>/combined
python tools/verify_corpus.py
```
