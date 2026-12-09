# 🧪 Практикумы AI Security

[← Вернуться к трекам и инструментам](../README.md)

Выберите тему. В последней колонке условие и разбор открываются отдельно. Время дано для первого прохождения.

| № · сложность | Тема | Формат и время | Материалы |
| --- | --- | --- | --- |
| 00 ⭐ | От первого файла до запроса в SQLite | Терминал · 90–150 мин выборочно | [Задание](00-foundations.md) · [Разбор](00-foundations.md#solution) |
| <a id="lab-requests"></a>01 ⭐ | Можно ли обещать клиенту возврат? | Разбор CSV · 3 мин | [Задание](01-first-case.md) · [Разбор](01-first-case.md#answer) |
| <a id="lab-manifest"></a>02 ⭐ | Куда пропало согласование в новом манифесте MCP? | Python · 15 мин | [Задание](02-tool-manifest.md) · [Разбор](02-tool-manifest.md#answer) |
| <a id="lab-ledger"></a>03 ⭐⭐ | Агент обещал перевод. Что записано в SQLite? | Python + SQLite · 30 мин | [Задание](03-sqlite-audit.md) · [Разбор](03-sqlite-audit.md#answer) |
| <a id="lab-boundary"></a>04 ⭐⭐ | Кто разрешил черновик на другую сумму? | Python · 45 мин | [Задание](04-authorization.md) · [Разбор](04-authorization.md#answer) |
| <a id="lab-compare"></a>05 ⭐⭐ | Новая версия защиты лучше прежней? | Python + CSV · 35 мин | [Задание](05-release-metrics.md) · [Разбор](05-release-metrics.md#answer) |
| <a id="lab-detect"></a>06 ⭐⭐ | Какие утечки пропускает детектор? | Python + JSONL · 45 мин | [Задание](06-detection.md) · [Разбор](06-detection.md#answer) |
| <a id="response"></a>07 ⭐⭐ | До кого дошёл чужой документ? | Разбор журнала · 45 мин | [Задание](07-incident-response.md) · [Разбор](07-incident-response.md#answer) |
| <a id="lab-artifact"></a>08 ⭐⭐ | Можно ли принять этот файл модели? | Python · 35 мин | [Задание](08-artifact-admission.md) · [Разбор](08-artifact-admission.md#answer) |
| <a id="lab-appeal"></a>09 ⭐ | Кто может пересмотреть спорную оценку? | Письменный кейс · 25 мин | [Задание](09-appeal.md) · [Разбор](09-appeal.md#answer) |
| <a id="lab-final"></a>10 ⭐⭐⭐ | Готов ли помощник к запуску в двух организациях? | Python или таблица · 2–3 ч | [Задание](10-capstone.md) · [Разбор](10-capstone.md#answer) |
| 11 ⭐ | Что коллега сможет проверить по вашему отчёту? | Письменный кейс · 25 мин | [Задание](11-portfolio.md) · [Разбор](11-portfolio.md#answer) |
| 12 ⭐⭐ | Что осталось в памяти после смены прав? | Разбор журнала · 20 мин | [Задание](12-agent-context.md) · [Разбор](12-agent-context.md#answer) |
| <a id="advanced"></a>13 ⭐⭐ | Чем слова локальной модели отличаются от действия? | Python 5 мин · Ollama 30–50 мин | [Задание](13-local-model.md) · [Разбор](13-local-model.md#answer) |
| 14 ⭐⭐ | Два эксперта разошлись. Насколько серьёзно? | Расчёт по таблице · 30 мин | [Задание](14-review-metrics.md) · [Разбор](14-review-metrics.md#answer) |
| <a id="s17-evidence"></a>15 ⭐⭐ | Что пойдёт в пилот и куда откатываться? | Письменный кейс · 40 мин | [Задание](15-release-evidence.md) · [Разбор](15-release-evidence.md#answer) |
| <a id="scorecards"></a>16 ⭐⭐ | В смену успеют проверить четверых. Кого выберет модель? | Расчёт по таблице · 25 мин | [Задание](16-ml-threshold.md) · [Разбор](16-ml-threshold.md#answer) |
| 17 ⭐⭐ | Автор отозвал документ. Где остались копии? | Разбор данных · 25 мин | [Задание](17-data-revocation.md) · [Разбор](17-data-revocation.md#answer) |
| 18 ⭐⭐ | Почему модель пропускает больше сканов? | Расчёт по таблице · 25 мин | [Задание](18-training-batch.md) · [Разбор](18-training-batch.md#answer) |
| 19 ⭐ | Какая группа кандидатов чаще получает ошибочный отказ? | Расчёт по таблице · 15 мин | [Задание](19-group-audit.md) · [Разбор](19-group-audit.md#answer) |
| 20 ⭐⭐ | Почему сотрудник потерял доступ к своему документу? | Python · 20 мин | [Задание](20-response-check.md) · [Разбор](20-response-check.md#answer) |
| 21 ⭐ | Как превратить новость в проверку своей системы? | По желанию · 15 мин | [Задание](21-news-check.md) · [Разбор](21-news-check.md#answer) |

**Гиды по инструментам.** [jq, SQLite, OPA, SHA-256 и Calc](toolbox/README.md) · [Syft и CycloneDX](sbom/README.md)
