# RoLink для Arch Linux и Vinegar

RoLink соединяет Codex с Roblox Studio через официальный Python SDK MCP и локальный Luau-плагин. Чат остаётся в Codex. Сервер принимает запросы только на 127.0.0.1:38741. Плагин обращается к localhost, поскольку Studio в этой конфигурации отклоняет числовой IP. Нужен один активный клиент stdio. Для обычной работы окно RoLink необязательно.

## Запуск на этом компьютере

Запусти **RoLink-x86_64.AppImage** двойным щелчком в файловом менеджере или командой `./RoLink-x86_64.AppImage`. Распаковка включена в самом образе. Отдельный скрипт и FUSE не нужны. Если после копирования пропало право запуска, выполни `chmod +x RoLink-x86_64.AppImage`.

Плагин и глобальная запись rolink в Codex на этом компьютере уже установлены. MCP доступен из разных рабочих папок. Инструкции для доработки исходников находятся в [AGENTS.md](AGENTS.md). Чтобы сохранить текущие ключи, оставь образ рядом с исходниками и .local. Для GTK нужны системные python, python-gobject, gtk4 и libadwaita. Python 3.12 и MCP для сервера входят в AppImage.

В тестовой карте подключение автоматическое. Для обычной карты включи кнопку RoLink на панели Studio. Это даёт текущему клиенту доступ к проекту. На запрос плагина разрешай только localhost:38741. Перед записью Codex должен показать план. Подтверждение передаётся клиентом MCP, сервер сам не проверяет личность человека. Используй только доверенный клиент. Код, дерево и ошибки, которые запросит Codex, попадут в его контекст. Для обычных игр проверь резервную копию и ограничения ниже.

Пример запроса в Codex

> Покажи подключённые места и координаты спавна. В RoLinkCheck предложи дом из пяти этажей справа от спавна. Дождись моего подтверждения, затем проверь результат чтением.

Для отмены выбери нужное окно и нажми Ctrl+Z, если последняя операция — RoLinkBatch или RoLinkRedProof. RoLink не сохраняет и не публикует карту. Перезапуск Studio сбрасывает несохранённые изменения. Если нужен результат на диске, используй Save As в самой Studio.

## Повторная установка из исходников

Из папки проекта выполни

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
.venv/bin/python setup_local.py --install
codex mcp add rolink -- "$PWD/.venv/bin/python" "$PWD/server.py"
vinegar 'Z:\home\ruslan\LRSCT\RoLink\.local\RoLinkTest.rbxlx'
```

Последняя команда содержит путь на этом компьютере. Установщик создаёт тестовый файл один раз, другие карты не открывает. Путь плагина в нативном Vinegar — `~/.local/share/vinegar/prefixes/studio/drive_c/users/$USER/AppData/Local/Roblox/Plugins/RoLink.rbxmx`. Обновление подхватят заново открытые окна Studio. Не распространяй .local и установленный rbxmx, они содержат секреты. Исходники plugin.lua и actions.lua содержат лишь шаблоны.

Для установки из AppImage оставь файл в постоянном каталоге, запусти окно и нажми «Установить плагин» и «Подключить Codex». Последняя кнопка меняет запись rolink. Рядом с исходниками и готовым .local/token образ использует .local, отдельно — каталог данных XDG rolink. При переносе образа между этими режимами меняется пара ключей, требуется согласованная переустановка. Для удаления отключи сервер, выполни `codex mcp remove rolink` и убери только RoLink.rbxmx из Plugins.

## Проверка и диагностика

- «Подключить» запускает локальный слушатель, который уступает порт процессу stdio при подключении Codex. «Остановить» отключает HTTP и сбрасывает планы. Запущенный Codex может сохранять процесс stdio. Точка рядом с проектом обозначает последнюю цель запроса. Список доступных инструментов сам по себе не подтверждает связь со Studio.
- Если нет сеансов, проверь режим Edit, кнопку RoLink, доступ localhost и Output с префиксом [RoLink]. Перезапусти окно после установки. После потери связи плагин подключается заново. Старые идентификаторы и планы не переноси. Сеанс пропадает через 4 секунды без опроса, команда ждёт 5 секунд, план действует 5 минут. При неизвестном результате выполни новое чтение без повтора изменения.
- Клиенты probe.py и check_live.py сами запускают процесс MCP. На время диагностики освободи порт, заверши другой клиент rolink и сними остановку в приложении. В probe.py доступны projects, inspect_place с ID, preview_red, apply_red YES, verify_red, quit. Запись требует отдельного разрешения. check_live.py использует собранный образ и одно тестовое окно, только читает и строит планы.
- Автотесты запускаются через `.venv/bin/python -m pytest -q`. Нужны loopback-сокеты. Они имитируют Studio. `luac -p plugin.lua` и `luac -p actions.lua` проверяют синтаксис общего подмножества Lua. Сборка `./build.sh` использует локальную .venv Python 3.12 и загружает appimagetool и [uruntime 0.8.5](https://github.com/VHSgunzo/uruntime/releases/tag/v0.8.5) с проверкой SHA-256 для uruntime. После сборки проверь MCP через `.venv/bin/python test_appimage.py` и окно через `./RoLink-x86_64.AppImage --smoke`. Скрипт создаёт локальный x86_64 AppImage. Ничего не публикуется.

## Границы первой версии

- browse возвращает по 100 детей семи корневых сервисов и поддерживаемые свойства. Скрипты читаются по ID с source=true, предел 24 КБ. inspect_place предназначен для небольшого тестового Workspace до 250 объектов и одного спавна.
- preview_batch принимает до 400 действий и 40 различных целей. Поддерживаются Part, Folder, Model, Script, LocalScript и ModuleScript. Новые исполняемые скрипты выключены. Редактирование кода и play выполняются отдельными планами. play запрашивает StudioTestService, ответ scheduled не доказывает успешный тест. errors читает до 30 предупреждений и ошибок. Доступ к исходникам зависит от разрешений Studio.
- preview_build создаёт прямые секции дороги, рельсы, столы и оболочку дома без лестниц. Начало задаётся в мировых координатах, проверки пересечений нет. Слой scene.py можно использовать для будущего импортёра Blender. Импортёр пока отсутствует.
- История .local/history содержит сводку и первые четыре действия без текста скриптов. Полный план и diff видны в Codex. Необработанные сообщения сервера идут в stderr. Сервер не предоставляет shell или run_code.

## Источники

Изучена архитектура [Roblox/studio-rust-mcp-server](https://github.com/Roblox/studio-rust-mcp-server) под [MIT](https://github.com/Roblox/studio-rust-mcp-server/blob/main/LICENSE). Реализация написана самостоятельно. Используются [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk), [HttpService](https://create.roblox.com/docs/reference/engine/classes/HttpService), [ChangeHistoryService](https://create.roblox.com/docs/reference/engine/classes/ChangeHistoryService), [ScriptEditorService](https://create.roblox.com/docs/reference/engine/classes/ScriptEditorService) и [StudioTestService](https://create.roblox.com/docs/reference/engine/classes/StudioTestService).
