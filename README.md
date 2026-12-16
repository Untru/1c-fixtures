# 1c-fixtures

Открытая конфигурация Coverage и фикстуры для проверки инструментов 1С.
Корпус включает исходные шаблоны, отдельные варианты, общие конфигурации,
штатные XML/CF/CFE/EPF/ERF и минимальные обезличенные legacy-примеры.

- `coverage/` — наборы по точным версиям платформы, включая `combined`.
- `coverage-records/` — минимальные записи, XML-пробы и признаки сохранности.
- `tools/coverage/` — генерация вариантов и доказательство штатного round-trip.
- `corpus-index.json` — полный перечень файлов корпуса с SHA-256.
- `provenance/ibcmd-rs-export.json` — исходный коммит и учёт каждого перенесённого файла.

```text
python tools/verify_corpus.py
python -m unittest discover -s tools/coverage -p test_*.py
python tools/coverage/generate.py coverage/<platform>/<set> <scratch/tree>
python tools/coverage/native_round_trip.py --help
python tools/coverage/combine.py --help
```

Для проверки готового корпуса 1С не нужна. Для изменения штатных эталонов нужна
соответствующая установленная платформа и два совпадающих штатных круга.
После такого изменения обновите индекс `python tools/verify_corpus.py --write-index`.
Эта команда не исправляет и не перезаписывает штатные манифесты.

Потребитель подключает конкретный коммит корпуса. Baseline и ожидания ошибок
конкретного конвертера хранятся у потребителя, в частности в ibcmd-rs.
Обновление корпуса само по себе не отменяет ни одного обещания равенства.

Прикладные конфигурации и их данные в корпус не включены. Исходные материалы
извлечены из ibcmd-rs, происхождение и сохранность отражены в `provenance/`.
Лицензия собственного кода и самостоятельно созданных примеров — MIT.

[Standalone lightweight XML trials](tools/coverage/model_trials.md#standalone-xml-inputs) cover configuration and extension inputs for 8.3.27.2214 and 8.5.1.1150.

## Последовательные обновления CovCombined

Для 8.3.27.2214, 8.5.1.1150 и 8.5.1.1529 генератор создаёт новый одноразовый
каталог вне репозитория. После проверки удалите его целиком.

```sh
python -B tools/coverage/combined_update.py 8.3.27.2214 <new-directory>
```

| Версия | Исходники | Основная конфигурация | Состав |
|---|---|---|---|
| 1.2.0.7 | `before` и `before.cfe` | `base` | 55 файлов из штатного `extensions/combined-real-world` |
| 1.2.0.8 | `update` | `base` | 57 файлов, добавлены справочник `Cov_VerifiedAddition`, регистр `Cov_VerifiedRegister` и реквизит `Cov_ExistingDoc.RegressionTag` |
| 1.2.0.9 | `combined` | `combined-base` | 63 файла, добавлены заимствованная форма `Cov_Report`, роль `Cov_Access` с правами чтения двух документов основной конфигурации и СКД `Cov_Schema` с типом `CatalogRef.Cov_Own` |

Первая пара воспроизводит [исходное изменение структуры](https://github.com/Untru/ibcmd-rs/commit/56c02f570).
При сборке каждой следующей версии используйте CFE предыдущей версии и
указанный в таблице контекст. Версии 1.2.0.8 и 1.2.0.9 остаются синтетическими
входами без штатного доказательства. Отдельные варианты индексации регистра
из [extension_transitions](tools/coverage/extension_transitions.md) используют
собственную последовательность версий.

Для проверки повторяющихся UUID вызовите `owner_case(combined_base, target,
different_names=False)` из `combined_update` с путём к `combined-base` и новым
путём назначения. Справочники `CovExternalCatalog` и `CovAdoptedType`
получат по реквизиту `SharedTag` с одним UUID. При `different_names=True`
второй реквизит называется `OtherTag`. Оба варианта используют одну
и ту же версию расширения `combined`.
