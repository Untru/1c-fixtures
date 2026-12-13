# Public inputs for the model trials

The manifest in [sources.json](sources.json) gives the originating revision,
relative paths and SHA-256 sums of the files in this directory. The eleven
XML bodies are public test inputs from [Untru/ibcmd-rs](https://github.com/Untru/ibcmd-rs)
under its MIT licence. Original bytes, including their line endings, are preserved.

The domains file is a modified projection of the version registry in the
ibcmd-rs snapshot of [Segate-ekb/morph1c](https://github.com/Segate-ekb/morph1c),
revision `962eedddd14493a914bae11f11667951de0f23a7`. Original contributors retain
their rights. The upstream project declares MIT OR Apache-2.0. This projection
uses the [Apache-2.0 alternative](LICENSE-APACHE).

Each row contains owner, element, property, canonical key, applicable literal
domain and selected scalar probe tokens. The projection filters by build,
retains enum literals available on that build, infers boolean candidates and
restricts extra form tokens to an explicit allowlist. It excludes raw samples,
object names and expressions. Reproduce it with `tools/coverage/edt_matrix.py
--export-domains <path>` in ibcmd-rs. Verify it against the pinned registry
before updating the manifest.
