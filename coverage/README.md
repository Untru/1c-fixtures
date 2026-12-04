# Наборы покрытия

Конфигурация покрытия (`openspec/changes/add-coverage-configuration`): для
каждой пары «класс метаданных и версия платформы» есть набор clean-room
объектов. Каждый объект — шаблон, у которого одно свойство изменено на одно
из своих значений. Эталоном служит нативная выгрузка платформы. Офлайн-тест
`tests/coverage_corpus.rs` выгружает каждый набор без платформы и сверяет
вариант за вариантом.

## Расширение с зависимостями от основной конфигурации

`extensions/combined-real-world` (8.3.27.2214, 8.5.1.1150 и 8.5.1.1529)
расширяет `CovCombined` версии 1.2.0.6 до 1.2.0.7; по 55 нативных файлов
в каждом эталонном CFE. Оно содержит прежние собственные и заимствованные
объекты, модули, формы, роли, HTTP-сервис и регламентные задания, а также:

- ссылки на справочник и перечисление, присутствующие только в основной
  конфигурации, и заполнение их пустыми ссылками `DesignTimeRef`;
- заимствованный тип в документе с другим префиксом XML namespace;
- две константы с `v8:TypeId`, управляемые `DefaultForm` константы и
  `DefaultListForm` регистра;
- регистр с опущенным `TypeReductionMode` и таблицу формы на `ValueTree`.

Исходная и штатно нормализованная формы XML сохранены отдельно: алиас QName
и отсутствие `TypeReductionMode` не следует считать ошибками нативной
нормализации. `tools/coverage/extension_real_world_set.py <platform-root>
<platform-root>/extensions/combined-real-world` воспроизводит входы из
существующих синтетических шаблонов. `extension_restructure_set.py --combined`
затем доказывает CFE двумя независимыми штатными циклами на точной платформе.
Исходные коммерческие конфигурации не используются.

## Порядок прав объектов

`corpus-native-right-order` на 8.3.27.2214 и 8.5.1.1529 независимо задаёт
справочник, регистр сведений и роль с переставленными правами. Нативный XML
подтверждает относительный порядок пяти присутствующих прав каждого семейства;
добавленные платформой зависимые права сохранены в эталоне. Эти логические
объекты входят в `combined` соответствующей платформы.

`corpus-stored-right-order` отдельно хранит синтетический физический профиль:
в исходном публичном теле роли переставлены только полные пары UUID/значение,
без изменения флагов, ссылок, значений или ограничений. `input/recipe.json`
содержит команду `cf overlay`, имя записи и хеши; `input/native-body.txt` и
`input/body.txt` сохраняют исходное и переставленное тело. Исходный CF берётся
из набора, указанного в `input/source.json`. Два нативных CF-круга на каждой
платформе дают то же полное дерево XML, а нативное сохранение оставляет
переставленное тело побайтно. Это синтетический профиль хранения, а не
утверждение о порядке, который выбирает исторический писатель платформы.

## Устройство набора

`coverage/<платформа>/<класс>/`:

| Путь | Что это |
|---|---|
| `input/base/` | нативная выгрузка пустой базы без `ConfigDumpInfo.xml` |
| `input/template.xml` | объект `CovTemplate`, дописанный платформой из минимальной затравки |
| `input/values.json` | пространство значений: свойство, вид, значение шаблона, значения и их источник |
| `configuration.cf.b64` | `.cf` набора после нативного round-trip |
| `native/` | нативная выгрузка второго раунда без `ConfigDumpInfo.xml` |
| `manifest.json` | происхождение, sha256 входов и `.cf`, статус и файлы каждого варианта |
| `baseline.json` | хранится в репозитории ibcmd-rs; в этом корпусе отсутствует |

Вариант называется `Cov<Свойство>_<Значение>`. Варианты, которые платформа
отвергла, записаны в манифесте как `platform_refused` с её сообщением. Чаще
всего это связанные свойства: например, длина кода 0 при вводе по строке по
коду. Такой случай закрывается парным вариантом, а не правкой нашего кода.

Источник значения:
- `boolean` — оба значения;
- `observed:<корпус>` — значение встречено в нативной выгрузке этого корпуса;
  в репозиторий попадает только само значение;
- `generated` — образец текста, сгенерированный нами;
- `declared` — значение объявлено моделью EDT (будет после импорта `mdclass`).

## Расширения и внешние файлы

Наборы этих видов лежат в `<платформа>/extensions/<набор>/` и
`<платформа>/external/<набор>/`. Каждый вариант — отдельный файл:
`variants/<вариант>.cfe.b64` или `variants/<вариант>.epf.b64` / `.erf.b64`.
Нативное дерево лежит в `native/<вариант>/` (расширение) или в
`native/<вариант>.xml` и `native/<вариант>/` (внешний файл).

```text
# расширения поверх базы с справочником CovBase из набора справочников
python3 tools/coverage/extension_set.py --ibcmd <ibcmd> \
  --catalogs-set coverage/<платформа>/catalogs \
  --set coverage/<платформа>/extensions/basic --work <scratch> \
  --platform <сборка> --xml-version <версия>

# внешние обработки и отчёты; донор реквизитов — clean-room фикстура с реквизитом каждого типа
python3 tools/coverage/external_set.py --ibcmd <ibcmd> --context-db <пустая файловая база> \
  --kind epf --set coverage/<платформа>/external/epf-attributes --work <scratch> \
  --attributes-donor tests/fixtures/external/all_types/inputIBCMD.epf \
  --platform <сборка> --xml-version <версия>
```

Для `config import --out` и `config export --file` нативному `ibcmd` нужна
база-контекст: годится любая пустая файловая база.

Контроль свойств заимствованного объекта платформа принимает при загрузке, но
сохраняет только у части свойств. У справочника на 8.5.1.1150 из 30 остаётся
6, остальные (например `Autonumbering`) исчезают уже в нативной выгрузке.
Варианты `CovExtControl_*` поэтому доказывают и то, какие свойства
контролируются, и то, какие нет.

## Рецепты классов

Минимальная затравка (имя и сгенерированные типы) подходит не каждому классу:
регистру нужны измерения и регистратор, подписке — обработчик, плану обмена —
`ThisNode`. Что платформа потребовала, записано в `tools/coverage/recipes.json`:

- `properties` и `children` — XML, который вставляется в затравку;
- `internal_head` — начало её `InternalInfo`; `{uuid:N}` — детерминированный идентификатор;
- `requires` — вспомогательные объекты (`aux`): общий модуль `CovHandlers` с
  обработчиками, константа `CovFlag`, документы `CovRecorder` и регистраторы
  регистров, план счетов, план видов расчёта, задача. Они собираются вместе с
  затравкой и остаются в `input/base/` набора;
- `recorder` — документ, в движения которого `generate.py` вписывает все
  регистры набора;
- `tag` и `generated` — для классов, которых нет в корпусе.

Рецепт пишется в ответ на конкретный отказ платформы: её сообщение называет,
чего не хватает. Если платформа принимает объект, но не выгружает его,
`new_set.py` останавливается: класса нет в этой версии (у 8.3.27.2342 так с
`PaletteColors`, набор есть только у 8.5). Если вариант исключён (отвергнут платформой), ссылки на него
из вспомогательных объектов убираются автоматически, при поиске отвергнутых и
в сводной конфигурации.

## Сочетания свойств

Если платформа отвергает значение одного свойства, её сообщение называет
свойство, с которым оно связано. Например, при `CodeLength=0` ввод по строке
не может ссылаться на код. Такой случай закрывает вариант-сочетание в
`values.json`:

```json
"combinations": [
  {"name": "CovCodeLength_0__InputByStringDescription",
   "set": {"CodeLength": "0", "InputByString": "<xr:Field>Catalog.CovTemplate.StandardAttribute.Description</xr:Field>"},
   "kinds": {"InputByString": "xml"},
   "source": "platform refusal of CodeLength_0"}
]
```

Вид `xml` заменяет вложенное содержимое элемента целиком.

## Сводная конфигурация

`<платформа>/combined/` — все подтверждённые варианты всех наборов
конфигурации этой платформы в одной конфигурации, тоже доказанной
платформой:

```text
python3 tools/coverage/combine.py --ibcmd <ibcmd> --platform <сборка> \
  --xml-version <версия> --root coverage/<платформа> --work <scratch>
```

Имена регистров всех видов — одно пространство имён (движения документа
перечисляют их вместе), параметры сеанса и функциональные опции — другое.
Поэтому в сводной у регистров накопления, бухгалтерии и расчёта суффиксы
`_Acc`, `_Bk`, `_Calc`, у функциональных опций — `_FO`; переименования
записаны в `renamed` манифеста. Пересборка сохраняет `baseline.json`.

Сводные есть у всех трёх видов:
- `combined/` — все объекты наборов конфигурации;
- `external/combined-epf/` и `external/combined-erf/` — один файл `CovCombined`
  со всеми реквизитами всех подтверждённых вариантов
  (`external_set.py --combined-of <набор>`);
- `extensions/combined/` — одно расширение `CovCombined` с собственным
  справочником и заимствованным справочником, у которого контролируются все
  свойства сразу (`extension_set.py --combined-of <набор>`). Варианты свойств
  самого расширения (назначение, флаги) в одно расширение не сводятся и
  остаются отдельными расширениями.

Тест проверяет её как обычный набор (варианты — `<класс>/<объект>`) и падает,
если какой-нибудь исходный набор изменился, а сводную не пересобрали. Сводная
ловит то, чего не видно в наборах по отдельности: соседство классов и общий
`Configuration.xml`. Её же удобно гонять на лабораторном runner-е через базу по
всем направлениям: загрузка, выгрузка, применение.

## Новый набор

Нужны нативный `ibcmd` и нативная выгрузка корпуса с объектами этого класса:

```text
python3 tools/coverage/new_set.py --ibcmd <ibcmd> --collection Documents \
  --corpus <нативное дерево> --corpus-name <имя корпуса> \
  --set coverage/<платформа>/documents --work <scratch>
python3 tools/coverage/generate.py coverage/<платформа>/documents <scratch>/tree
python3 tools/coverage/native_round_trip.py --ibcmd <ibcmd> --platform <сборка> \
  --xml-version <2.20|2.21> --set coverage/<платформа>/documents \
  --tree <scratch>/tree --work <scratch>/rt
cargo test --locked -p ibcmd-rs --test coverage_corpus --no-default-features -- --nocapture \
  | python3 tools/coverage/update_baseline.py
```

Скрипты работают на Linux и Windows. Нативный `ibcmd` запускается с
собственным каталогом `--data`, поэтому параллельные сессии ему не мешают.

## Проверка

```text
cargo test --locked -p ibcmd-rs --test coverage_corpus --no-default-features -- --nocapture
```

По каждому набору тест печатает строку: сколько вариантов сгенерировано,
подтверждено и отвергнуто платформой, совпало, отличается, отвергнуто
ibcmd-rs. Дальше идут отличающиеся варианты с первым расходящимся файлом.
Тест падает, если вариант из `baseline.json` перестал совпадать или если
фикстура расходится со своим манифестом.

## Правила

- Вариант удаляют из `baseline.json` только руками, с причиной в PR.
  `update_baseline.py` умеет только добавлять.
- Отличающийся вариант — это ошибка нашего кода с готовым минимальным
  воспроизведением. Чиним декодер или писатель, а не набор.
- Входы набора не правят вручную: после любой правки `input/` набор заново
  проходит `native_round_trip.py`, иначе тест не совпадёт по sha256 входов.
- Объекты корпусов в набор не копируются, только значения свойств.

## Corpus regression inputs

The `corpus-*` sets add clean-room reproductions and mixed reference controls.
See [build instructions](https://github.com/Untru/ibcmd-rs/blob/c33fb1a5aeceec55f665aa0fbfbb412a6809da30/docs/evidence/coverage-corpus-build.md) and
[the diagnostic matrix](https://github.com/Untru/ibcmd-rs/blob/c33fb1a5aeceec55f665aa0fbfbb412a6809da30/docs/evidence/coverage-corpus-regressions.md).
Special source-only/legacy probes are documented in [coverage-records](../coverage-records/README.md).


## Обновление схемы расширения

`extensions/restructuring` хранит независимо сгенерированную пару версий
`1.2.0.0` → `1.2.0.1`: два новых справочника, четыре независимых регистра
сведений, новый реквизит существующего документа и значение перечисления.
Дополнительно проверяются общий модуль, HTTP-сервис, отключённое регламентное
задание и подсистема. Версии `1.2.0.2` и `1.2.0.3` содержат по два задания:
первая демонстрирует создание предопределённого экземпляра, вторая — два
непредопределённых задания. Это отдельные проверочные состояния, а не
утверждение о поддержке всех вариантов любым конвертером.

Отдельная пара `1.2.0.4` → `1.2.0.5` добавляет управляемый диалог
в существующую собственную обработку и общий модуль, сохраняя прежнюю
форму обработки. Входной корневой XML использует другое форматирование
без изменения смысла: пробелы вместо табов, LF без BOM и раскрытые пустые
элементы. Изменены только версия и состав общих модулей. Обе новые CFE
проверены штатной платформой на обеих сборках; это пример изменения
метаданных без новых SQL-таблиц.

Вариант `1.2.0.6` получен от штатного дерева и проверяет узкие значения
по умолчанию: кнопку в обычной группе без `Type`, расположение командной
панели `None` без `ShowCommandBar`, а на XML 2.21 — отсутствие
`UseInInterfaceCompatibilityMode` в описании новой формы. Штатная кнопка
получает `UsualButton` на обеих сборках; 8.5 добавляет `ShowCommandBar=false`
и режим `Any`, а 8.3.27 эти два свойства не выводит. Кнопка внутри панели
сохраняет явно измеренный тип `UsualButton`; предыдущие варианты неизменны.
Есть ссылки на новые и существующие объекты, строки ограниченной и
неограниченной длины, числа, даты, булевы и двоичные данные. Файлы
`native-plan*.json` содержат минимальные измерения SQL-схемы и DBNames
до и после штатного применения, включая сохранённые контрольные строки.
Для предопределённого задания сохранены стабильные поля созданной записи;
случайный идентификатор и переменные байты контейнера расписания исключены.
Они являются входами потребительского теста планирования, без результатов
или ограничений конкретного конвертера.

Варианты проходят сборку CFE из XML, загрузку/применение/выгрузку,
сохранение CFE, затем загрузку
и применение CFE в другую свежую базу с повторной выгрузкой. Оба раунда
побайтно равны вне `ConfigDumpInfo.xml`. Сам SQL-переход и сохранность
данных отдельно измерены на одноразовых SQL-копиях.

```text
python tools/coverage/extension_restructure_set.py --ibcmd <ibcmd> \
  --platform <build> --xml-version <version> \
  --set coverage/<build>/extensions/restructuring --work <new-scratch>
```

Новый вариант можно измерить отдельно: `--variant dialog-baseline` или
`--variant dialog-update`; `--append` дописывает доказанную пару, сохраняя
прежние CFE и штатные деревья. Дополнение допускается только той же
точной сборкой платформы и отказывается заменять существующий вариант.
Отпечатки `proven_inputs_sha256` связывают каждую проверенную исходную
ветку и общую основу с измерением: изменение любого прежнего входа
останавливает дополнение до запуска платформы. Для старого доказательства
без этих отпечатков требуется повторное измерение всего набора.

Эти объекты входят и в `extensions/combined`: прежние собственные объекты
и заимствованный справочник сохраняются, добавляется целевая версия пары.
Для пересборки используется тот же инструмент с `--combined`,
`--set coverage/<build>/extensions/combined` и новым рабочим каталогом.
У расширения одновременно может быть одна версия, поэтому в сводный
набор входит последнее целевое состояние `1.2.0.6` с двумя обычными заданиями
и новым диалогом, а семь состояний
проверяются отдельными вариантами.


`native-plan-main-separation.json` повторяет ту же публичную пару расширения
поверх независимо сгенерированной основной конфигурации с общими реквизитами:
два разделителя данных (`AutoUse=Use`, `DataSeparation=Separate`), из них один
с `ConfigurationExtensionsSeparation=Separate`, и обычный общий реквизит с
`AutoUse=Use`. Измерен охват расширения «Информационная база» (`Scope=1`).
Имена и идентификаторы объектов расширения не меняются; происхождение фактов
ссылается на CFE основной пары и хэши побайтно совпавших нативных исходников.

Все матрицы сохраняют настоящий `SchemaStorage(0)` в `schema_main_before`
и `schema_main_after`. В разделённой базе поля контекста появляются в основных
служебных таблицах, включая реестр расширений и его реструктуризацию.
Собственные таблицы справочников и регистров расширения в этом охвате
не наследуют поля общих реквизитов. Дополнительные значения нативной строки
реестра задания совпадают с контекстом выбранной строки расширения, включая
признак неиспользования разделителя и пустую строку. Поля нельзя получать
только из `NULL`-допустимости. Основная схема при обновлении расширения
остаётся неизменной; факты держат обе схемы и фактический контекст строки.
Коммерческие конфигурации, пользовательские базы и их код не входят в набор.

## Stored command-panel profiles and input-preserving rebuilds

`kind: stored_layout` records independently synthesized storage states which
native XML does not preserve. `tools/coverage/stored_panels_set.py` clones an
empty command bar from the public native input and adds generated upper,
lower and floating command panels. Native load/export/save/load/export must
agree; native save must retain every altered form body byte for byte. With
`--verify-xml-normalization`, native XML export/import/export must also agree
while the internal panels disappear. The manifest explicitly identifies this
as a synthetic stored profile; all expected XML comes from the native oracle.

`kind: native_rebuild` regenerates the original public input recipes on a
native 8.5 producer, then proves the CF on the target platform. Using the
original recipes matters: a native XML dump can suppress explicitly supplied
defaults such as `UserVisible=true`, losing the very condition under test.
Only the root XML format attribute is promoted; configuration/extension
release versions and literal XML/BSL contents are preserved. Source manifest,
input tree, producer and oracle hashes are recorded. These derived storage
profiles stay separate from the ordinary XML combined set.

A native-proven case is not automatically a reproduction of a converter
problem. Consumer repositories own the exact symptom assertions and may
report a gap as covered only when the original condition survives the native
round trip and the same specific symptom is observed. Whole-widget loss does
not prove a missing-property case. These additions do not claim complete
coverage of every typical-configuration mismatch.
