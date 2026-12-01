# Noncanonical help HTML record

This clean-room raw record isolates the HTML export behavior in
[ibcmd-rs #780](https://github.com/Untru/ibcmd-rs/issues/780). The source is
independently authored HTML in storage layout `{5,1,...,1,...}`, with one
Russian page and one attachment. It is injected at the physical boundary
because a native XML writer can canonicalize the HTML before storing it.
This directory does not claim that a normal native authoring route emits
the unnormalized record.

Use the public 8.3.27.2214 `corpus-erp-parity-regressions` configuration from
`b22f6a1ab15990bf20323e2fd2d20e4395ff0744`. Its decoded CF SHA-256 is
`98654b5fa957609e6d8cc6ffce79eed5f187b1e499181ce6bded729d7fea8487`.
The physical Help payload is
`e5acf715-95b5-5c00-9278-a4a1aeab3a58.1` for `CovErpParityHelpNoExt`.

```text
ibcmd-rs cf overlay base.cf witness.cf --platform 8.3.27 --raw-asset e5acf715-95b5-5c00-9278-a4a1aeab3a58.1=input.record
ibcmd infobase create --db-path=DB --create-database --locale=ru_RU --load=witness.cf --apply --force --data=CREATE-DATA
ibcmd infobase config export --db-path=DB --data=EXPORT-DATA OUTPUT
```

The raw record SHA-256 is
`41d44d28bba31699eb8cd134e857a1b6e8769955990579fb267b07f1067680bc`.
The overlay from the 39eb9cc4-based candidate produced a CF with SHA-256
`701aaf1f15a468980bf7470290b0fc6e722b517c82be759e8fbb238485b74b24`.

Native Windows ibcmd 8.3.27.2214 and 8.5.1.1529 each loaded the overlaid
CF and exported the same infobase twice with separate work and output
directories. All commands returned 0. Both rounds agreed, independently
on each build, on the full contents of the three Help paths:

| Path relative to `Catalogs/CovErpParityHelpNoExt/Ext` | Oracle bytes |
|---|---|
| `Help.xml` | `help-2.20.xml` or `help-2.21.xml` |
| `Help/ru.html` | `native-ru.html` |
| `Help/_files/Pic1` | `native-Pic1` |

The exact 388-byte page includes the BOM, doctype, closing img tags,
local attachment folder rewrites, and unchanged link suffixes, text,
comments, script, and external URL. The two Windows builds shorten the
attachment's filename to `Pic1` while the HTML still uses `Pic1.`.
On macOS 8.3.27.2214 and 8.5.1.1522 the HTML bytes match the Windows oracle,
and the native physical filename retains the dot.
