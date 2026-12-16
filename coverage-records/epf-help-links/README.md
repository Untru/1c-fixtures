# External processor with authored HTML help

This is the clean-room `ТестСправка` case from
[gridgt's PR #1135](https://github.com/Untru/ibcmd-rs/pull/1135)
at [875ad3771](https://github.com/gridgt/ibcmd-rs/commit/875ad3771d7469cf449c3d15b55c627fea8bacf7).
The author reports a capture with 1C 8.3.27.2170. This import preserves
the existing reference bytes. It adds no new platform proof.

- `source/` contains the ten files in `_onecdec/fixture_src/ТестСправка/`.
- `input.epf.b64` is the original `tests/fixtures/external/help_links/input.epf`
  encoded as Base64. SHA-256 of the decoded bytes is
  `5779bc5c48792d93b9f5a055762d17609ab4af132caace3eacdebe02d764efcd`.
- `expected/` contains the ten files from
  `tests/fixtures/external/help_links/expected/`, including the HTML
  with the authored `DataProcessor.ТестСправка/Help` target, one existing
  attachment and one unresolved image reference.

The [capture script](https://github.com/gridgt/ibcmd-rs/blob/875ad3771d7469cf449c3d15b55c627fea8bacf7/_onecdec/make_help_fixture.py)
documents the original environment. To run the offline comparison, decode
the stored EPF and export it with `ibcmd-rs cf export input.epf out --source-version 2.20`.
Compare all relative paths and bytes in `out/` against `expected/`. Keep
converter output separate from the reference.
