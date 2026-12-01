# ClearTableMarksAppearance in stored form bodies

Both inputs use clean-room coverage configurations. Each raw fragment replaces
one standard command UUID in a form saved by the native platform. The platform
rejects equivalent XML in these two cases, so the fragments must bypass native
XML import. Independent native File-infobase loads, applies and exports produced
the same complete Form.xml for each profile.

| Windows writer | Seed CF | Storage row | Native output |
|---|---|---|---|
| 8.3.27.2214 | `coverage/8.3.27.2214/corpus-erp-parity-regressions/configuration.cf.b64` | `cb4b3b5c-78a3-52c0-bb1c-431e1ff020f5.0` | `Catalogs/CovErpParityUseAlways/Forms/ListForm/Ext/Form.xml` |
| 8.5.1.1529 | `coverage/8.5.1.1529/corpus-navigation-commands/configuration.cf.b64` | `a09a3b31-b8f7-5291-8ac1-5ad446f44a59.0` | `CommonForms/CovTableOnlyDeselectAll/Ext/Form.xml` |

On 8.3 the native-generated table has a DynamicList with MainTable. The input
changes its excluded Refresh UUID to ClearTableMarksAppearance. On 8.5 the
native-generated table binds directly to a DynamicList without MainTable. The
input changes its excluded DeselectAll UUID to ClearTableMarksAppearance. Both
native exports omit the inapplicable command while retaining the owning table
and every other form property. On 8.5 a subsequent native save also retains
the raw query-only body, including the physically stored excluded command.

The 8.5 class and combined corpora include the native-built positive variant
`CovTableClearMarksWithMainTable` with an excluded ClearTableMarksAppearance on
its keyed DynamicList. Both configuration proofs load the saved CF and export
the same complete native files again.
