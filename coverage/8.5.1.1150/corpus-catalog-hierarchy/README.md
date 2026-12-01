# Тип иерархии справочника

Два независимых набора для платформы 8.5.1.1150 и XML 2.21. В обоих `Hierarchical` имеет значение `true`.

| Набор | `HierarchyType` |
| --- | --- |
| `folders-and-items` | `HierarchyFoldersAndItems` |
| `items-only` | `HierarchyOfItems` |

Оба набора используют `CovIndexedCatalog` из [фикстуры дополнительных индексов](../corpus-catalog-additional-index/). В Unica 0.17.0 включили иерархию, затем в копии сменили только `HierarchyType`. Штатный `ibcmd` 8.5.1.1150 подтвердил оба варианта двумя совпадающими выгрузками через CF.

Между деревьями `native/` отличается одно значение в `Catalogs/CovIndexedCatalog.xml`. Имя, UUID и остальные файлы совпадают побайтно. Наборы лежат отдельно от входов `combined`, поскольку оба определяют один справочник с тем же UUID.

Из корня репозитория можно подготовить исходники с помощью `python tools/coverage/generate.py coverage/8.5.1.1150/corpus-catalog-hierarchy/<набор> <рабочий-каталог>`.
