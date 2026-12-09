# Пять инструментов на учебных данных

Откройте терминал в корне репозитория и выберите одну задачу. Для неё достаточно инструмента из заголовка. Все данные уже лежат в `practice/`.

<a id="jq"></a>

## jq · найти доставку после отказа

Какой запрос шлюз отклонил, хотя журнал доставки отметил его выполненным? В Bash или Zsh:

```sh
jq -r 'select(.gate == "deny" and .delivery == "delivered") | .event_id' practice/detection/train.jsonl
```

**Результат — `D05`.** Откройте [строку исходного журнала](../detection/train.jsonl) и [сверку по событию](../detection/audit.csv). [Скачать jq](https://jqlang.org/download/)

<a id="sqlite"></a>

## SQLite · сравнить одну заявку до и после обновления

```sh
sqlite3 -csv -cmd ".import practice/data/evidence.csv evidence" :memory: "SELECT release, outcome FROM evidence WHERE case_id = 'Q02' ORDER BY release;"
```

**Результат — `r1,returned` и `r2,not_returned`.** После обновления поиск перестал выдавать документ по этой заявке. Для самостоятельной проверки замените `Q02` на `Q06`. [Командная строка SQLite](https://sqlite.org/cli.html) · [Скачать sqlite3](https://sqlite.org/download.html)

<a id="opa"></a>

## Open Policy Agent · разрешить чтение владельцу

В приложении `actor_id` берут из проверенной сессии, `owner_id` — из записи документа. Откройте [правило на Rego](opa/read.rego) и предскажите решение для чужого владельца. В OPA 1.x запустите:

```sh
opa test --fail-on-empty -v practice/toolbox/opa
```

**Результат — `PASS: 5/5`.** Чтение своего документа разрешено. Чужой или отсутствующий владелец, пустая учётная запись и запись в документ получают отказ. [Пять тестов](opa/read_test.rego) · [Установка OPA](https://www.openpolicyagent.org/docs) · [Тестирование правил](https://www.openpolicyagent.org/docs/policy-testing)

<a id="sha256"></a>

## SHA-256 · сверить файл перед выпуском

| Система | Команда |
| --- | --- |
| macOS | `shasum -a 256 practice/artifact-review/fixtures/standard.json` |
| Linux | `sha256sum practice/artifact-review/fixtures/standard.json` |
| Windows PowerShell | `Get-FileHash practice/artifact-review/fixtures/standard.json -Algorithm SHA256` |

**Результат — `303e0e2dc0a98b7ac02fb5bb1ac3899f42b038e46442069c12b6417012d9537d`.** Это значение для `r1` в [реестре одобрений](../artifact-review/fixtures/approvals.json). Проверьте тем же способом `repacked.json` и сравните байты по хешу. Регистр букв в выводе значения не меняет. [Справка PowerShell](https://learn.microsoft.com/ru-ru/powershell/module/microsoft.powershell.utility/get-filehash)

<a id="calc"></a>

## LibreOffice Calc · найти дела с неизвестным исходом

Откройте [audit.csv](../detection/audit.csv) в Calc. При импорте выберите UTF-8 и запятую. Включите **Данные → Автофильтр**, в столбце `actual` оставьте `unknown`.

**Результат — три строки: D06, H06 и H09.** В `audit_note` указано, какой записи не хватает для решения. [Инструкция по импорту CSV](https://help.libreoffice.org/latest/ru/text/scalc/guide/csv_files.html)

[← Вернуться к карте](../../README.md)
