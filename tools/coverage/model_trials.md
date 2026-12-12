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
- `extension_controls` creates independent candidate versions in the 1.3.0.x
  series from the 1.2.0.0 seed. It preserves the separate main source tree.
- `splice` changes a specific scalar position by preorder without reserializing
  untouched namespaces. The consumer chooses values and runs the compiler.

Use `python -B -m unittest discover -s tools/coverage -p test_model_trials.py`.
See the consumer repository's `docs/extension-coverage.md` for trial commands.
No new dependencies, application data, native manifest changes or baselines.
