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
  consumer and yields independent probes for cell formatting, first-use
  order of column and row formats, a named drawing and a run of empty rows.
  Each replacement requires the matching structure in its input.
- `binding_controls` adds numeric, date, period and text document attributes to
  small forms. A separate variant adds only the data path. Three track bar
  marking cases share an empty control. Resource trials use series 1.8.0.x.

Use `python -B -m unittest discover -s tools/coverage -p test_model_trials.py`.
See the consumer repository's `docs/extension-coverage.md` for trial commands.
No new dependencies, application data, native manifest changes or baselines.
