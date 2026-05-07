# MEP-GANG

MEP-GANG - это pyRevit/Revit-песочница автоматизации для команды MEP. Текущий фокус проекта - ENECA MEP Assistant: WPF-ассистент для поиска по документации ENECA и просмотра контекста текущей модели Revit без изменения модели.

Английская версия документации находится в [README.md](README.md).
Инструкция для пользователей по установке расширения pyRevit находится в [PYREVIT_INSTALL_RU.md](PYREVIT_INSTALL_RU.md).

## Варианты

| Вариант | Назначение | Примечания |
| --- | --- | --- |
| `AI_MEP.tab/AI.Panel/ENECA_BIM_Chat_v1.pushbutton` | Оконный ассистент | WPF `ChatWindow`, поиск по документации, контекст модели, API-клиент, тесты. |
| `AI_MEP.tab/AI.Panel/ENECA_BIM_Chat_v2.pushbutton` | Dockable-ассистент | `ChatPanel`, обертка старого `ChatWindow`, провайдер Revit `DockablePane`, компактный dockable-интерфейс. |

## Возможности

- pyRevit-кнопки для запуска MEP Assistant v1 или v2.
- WPF-интерфейс с режимами Documentation и Model.
- Поиск по локальной документации ENECA в `docs/`.
- Чтение контекста Revit-модели: выбранные элементы и анализ активного вида.
- API-клиент, совместимый с OpenAI-style chat endpoints.
- Правила безопасного ассистента: без правок модели Revit и без транзакций.
- DockablePane-режим в `ENECA_BIM_Chat_v2.pushbutton`, чтобы закреплять ассистента в Revit рядом со Свойствами/Диспетчером проекта.

## Dockable-режим

Dockable-вариант v2 использует:

- `ui/chat_panel.py` как переиспользуемый WPF `UserControl`.
- `ui/chat_window.py` как старую обертку модального окна, поэтому `ChatWindow().ShowDialog()` продолжает работать.
- `ui/dockable_pane.py` для постоянного GUID, `DockablePaneId`, провайдера, регистрации и helper-функций показа.
- корневой `startup.py` расширения для регистрации при старте pyRevit/Revit.
- настройку в `config.json` / `config.local.json`:

```json
"ui_mode": "dockable"
```

Для классического модального окна используйте `"ui_mode": "window"`.

## Установка

1. Скопируйте или клонируйте папку расширения так, чтобы pyRevit видел такую структуру:

```text
Eneca MEP R25 public.extension/
  AI_MEP.tab/
    AI.Panel/
      ENECA_BIM_Chat_v1.pushbutton/
      ENECA_BIM_Chat_v2.pushbutton/
```

2. Для dockable-режима v2 оставьте `startup.py` в корне расширения:

```text
Eneca MEP R25 public.extension/startup.py
```

3. Перезагрузите pyRevit или перезапустите Revit. Если регистрация DockablePane зависла после reload pyRevit, полностью перезапустите Revit: Revit может держать старые значения `DockablePaneId` в памяти.

## Конфигурация

Секреты лучше хранить в пользовательском локальном конфиге:

```text
%APPDATA%/ENECA_MEP_Assistant/config.local.json
```

Пример:

```json
{
  "api_key": "",
  "model": "llama-3.3-70b-versatile",
  "base_url": "https://api.groq.com/openai/v1",
  "ui_mode": "dockable",
  "sidebar_expanded": false
}
```

Также поддерживаются переменные окружения:

- `ENECA_OPENAI_API_KEY`
- `OPENAI_API_KEY`

## Безопасность

Не коммитьте реальные API-ключи. Общие `config.json` должны содержать пустые ключи или примерные значения. Ассистент рассчитан на read-only анализ Revit и не должен создавать транзакции или менять модель.

## Разработка

Целевая совместимость:

- стиль pyRevit / IronPython;
- без f-strings;
- без dataclasses;
- без async/await;
- без pathlib;
- без внешних pip-зависимостей.

Поведение Revit API нужно проверять внутри Revit/pyRevit.
