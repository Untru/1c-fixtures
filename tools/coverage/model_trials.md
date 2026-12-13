# Lightweight model trials

`model_trials.py` yields disposable source dictionaries from the versioned public
fixture trees. No generated tree is a platform witness.

- `controls` provides small existing sets and single-owner extracts. Referenced
  peers stay in the same edition. Child cases specialize scalar attributes,
  dimensions, resources and tabular sections using public descriptors.
- `typed_controls` varies a localized synonym, adds enum members or substitutes
  a scalar type from the versioned restructuring inputs.
- `form_controls` partitions the five large form suites into batches of at most
  ten form names. Owned and common form XML bodies remain byte-identical.
- `form_probe` builds unbound form elements. Their applicability and the
  canonical spelling of explicitly supplied defaults need separate validation.
- `extension_controls` creates independent candidate versions from the 1.2.0.0
  seed, keeping a separate main source tree. Series 1.3.0.x covers regular
  controls, 1.4.0.x typed inputs, 1.5.0.x form batches, 1.6.0.x template
  bodies and 1.7.1.x individual form probes (previously 1.7.0.x). These are independent trials,
  not upgrades of a previously published extension.
- `splice` changes a specific scalar position by preorder without reserializing
  untouched namespaces. The consumer chooses values and runs the compiler.
- `sheet_variants` consumes three public spreadsheet templates from the
  local trial inputs and yields independent probes for cell formatting, first-use
  order of column and row formats, a named drawing and a run of empty rows.
  Each replacement requires the matching structure in its input.
- `binding_controls` adds numeric, date, period and text document attributes to
  small forms. A separate variant adds only the data path. Three track bar
  marking cases share an empty control. Resource trials use series 1.8.0.x.
- `layout` keeps an empty control for each container and checks CurrentRowUse
  on pages and groups. In 8.5.1.1150 it also places ShowAsCard after
  CommandName and provides an explicit RadioButtonType for Orientation.
  New extension trials use 1.9.0.x. Other series and native inputs are unchanged.
- `buttons` retains an empty button and places CommandName before each
  ShapeRepresentation or ToolTipRepresentation value. The 2.21 profile
  also includes ShowAsCard. Each generated candidate uses one property.
  Version series 1.14.0.x is independent of the original 1.7.1.x probes.
  Compare the same case in both groups to isolate XML order.
- `profiles` generates a separate 1.16.0.x extension series from 1.2.0.0.
  It takes the spreadsheet declaration from the target profile. The same
  title fonts have numeric references in 2.20 and style names in 2.21.
  Both page break inputs retain their rows and positions. A nested role
  reverses its default together with three explicit grants. Each period
  filter is paired with the same independent register and period with its
  filter off. The original cross-version and single-edit inputs stay available.

Use `python -B -m unittest discover -s tools/coverage -p test_model_trials.py`.
See the consumer repository's `docs/extension-coverage.md` for trial commands.
No new dependencies, application data, native manifest changes or baselines.

## Standalone XML inputs

From the fixture repository root, run the following with Python 3.12 and an
unused output directory. All files are local. No platform or database is needed.

```sh
python -B tools/coverage/trial_catalog.py --platform 8.3.27.2214 --group resources --extension --list
python -B tools/coverage/trial_catalog.py --platform 8.3.27.2214 --group resources --extension --case picture-false --set ExtPicture.Picture.loadTransparent=true --output example
```

Use 8.5.1.1150 for the other profile. Omit `--extension` for a configuration.
Groups are regular, typed, forms, assets, probes, resources, layout, buttons and profiles. Repeat `--set`
for distinct scalar keys from [the model](trial_inputs/NOTICE.md).
`source` holds the selected XML tree. An edited case includes its unchanged
`control`, its owner-only `prerequisite` when applicable, and the `base`
configuration for extensions. Without edits the owner-only case is the control.
The command refuses unknown cases, invalid values and existing output directories.
Remove generated outputs after the comparison. A generated source can still
be refused or normalized by a converter. Keep such outcomes in the test report.
