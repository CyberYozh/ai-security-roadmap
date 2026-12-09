# Syft · какие библиотеки попали в ML-сборку?

**5 минут · дополнение к MLSecOps.** Соберите SBOM — перечень программных компонентов с версиями — в формате CycloneDX JSON. В папке [bundle](bundle/) лежат метаданные двух вымышленных Python-пакетов. Устанавливать их не нужно.

Понадобится [Syft CLI](https://github.com/anchore/syft/releases). Версию покажет `syft version`. Пример проверен на Syft 1.57.2. После установки работа идёт офлайн.

**Из корня репозитория запустите одну команду:**

```sh
syft scan -c practice/sbom/offline.yaml dir:practice/sbom/bundle -o cyclonedx-json=roadmap.cdx.json
```

Откройте созданный `roadmap.cdx.json` и найдите массив `components`. Если установлен jq, обе пары выведет команда:

```sh
jq -r '.components[] | [.name, .version] | @tsv' roadmap.cdx.json
```

| Компонент | Версия |
| --- | --- |
| roadmap-demo-encoder | 2.1.0 |
| roadmap-demo-loader | 1.4.0 |

**Проверьте себя.** В своей копии обновите `Version` у загрузчика до `1.5.0` и переименуйте его каталог в `roadmap_demo_loader-1.5.0.dist-info`. Повторите команду. У загрузчика появится версия `1.5.0`, у энкодера останется `2.1.0`.

**Что подтверждает результат.** Syft прочитал объявленные версии. Для допуска модели отдельно сверьте хеш файла и запись об одобрении. [Практикум по допуску](../08-artifact-admission.md) · [Руководство Syft](https://oss.anchore.com/docs/guides/sbom/getting-started/)
