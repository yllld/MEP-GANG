# Установка MEP-GANG как расширения pyRevit

Эта инструкция для пользователей Revit, которым нужно подключить готовое расширение ENECA MEP Assistant в pyRevit.

## Что должно быть установлено

- Autodesk Revit.
- pyRevit, подключенный к вашей версии Revit.
- Доступ к репозиторию `https://github.com/yllld/MEP-GANG` или ZIP-архиву проекта.
- Для варианта с Git: Git for Windows.

## Вариант 1. Установка через ZIP

1. Откройте страницу репозитория:

```text
https://github.com/yllld/MEP-GANG
```

2. Нажмите `Code` -> `Download ZIP`.
3. Распакуйте архив.
4. Переименуйте распакованную папку так, чтобы ее имя заканчивалось на `.extension`, например:

```text
Eneca MEP R25 public.extension
```

5. Переместите эту папку в директорию, где у вас лежат пользовательские расширения pyRevit. Обычно это одна из папок, подключенных в настройках pyRevit как Extensions path.
6. Проверьте структуру папок:

```text
Eneca MEP R25 public.extension/
  startup.py
  AI_MEP.tab/
    AI.Panel/
      ENECA_BIM_Chat_v1.pushbutton/
      ENECA_BIM_Chat_v2.pushbutton/
```

7. Откройте Revit и выполните `pyRevit` -> `Reload`, либо полностью перезапустите Revit.

## Вариант 2. Установка через Git

1. Откройте PowerShell или Git Bash в папке, где у вас лежат pyRevit-расширения.
2. Выполните:

```powershell
git clone https://github.com/yllld/MEP-GANG "Eneca MEP R25 public.extension"
```

3. Проверьте структуру:

```text
Eneca MEP R25 public.extension/
  startup.py
  AI_MEP.tab/
    AI.Panel/
      ENECA_BIM_Chat_v1.pushbutton/
      ENECA_BIM_Chat_v2.pushbutton/
```

4. Откройте Revit и выполните `pyRevit` -> `Reload`, либо полностью перезапустите Revit.

## Подключение папки в pyRevit

Если кнопки не появились после копирования папки:

1. Откройте настройки pyRevit.
2. Найдите раздел с путями расширений, обычно `Extensions` или `Custom Extension Directories`.
3. Добавьте папку, в которой лежит `Eneca MEP R25 public.extension`.
4. Сохраните настройки.
5. Выполните `pyRevit` -> `Reload` или перезапустите Revit.

Важно: в настройки pyRevit обычно добавляют родительскую папку с расширениями, а не саму папку `.extension`, если в этой родительской папке лежит несколько расширений.

## Что должно появиться в Revit

После успешной загрузки появится вкладка:

```text
AI_MEP
```

На панели `AI` должны быть кнопки:

- `MEP Chat v1` - оконный вариант ассистента.
- `MEP Chat v2 Dockable` - закрепляемая DockablePane-версия.

Для повседневной работы рекомендуется начинать с `MEP Chat v2 Dockable`.

## Настройка API-ключа

Общий `config.json` в репозитории не должен содержать реальные ключи. Для личных настроек создайте файл:

```text
%APPDATA%/ENECA_MEP_Assistant/config.local.json
```

Минимальный пример:

```json
{
  "api_key": "ВАШ_КЛЮЧ",
  "model": "llama-3.3-70b-versatile",
  "base_url": "https://api.groq.com/openai/v1",
  "ui_mode": "dockable"
}
```

После изменения настроек перезапустите окно ассистента. Для DockablePane при проблемах с регистрацией лучше полностью перезапустить Revit.

## Обновление установленного расширения

Если расширение установлено через Git:

```powershell
cd "путь\к\Eneca MEP R25 public.extension"
git pull
```

После обновления выполните `pyRevit` -> `Reload` или перезапустите Revit.

Если расширение установлено через ZIP, скачайте новый ZIP, распакуйте его и замените старую папку расширения. Перед заменой закройте Revit.

## Частые проблемы

Кнопки не появились:

- Проверьте, что папка называется с окончанием `.extension`.
- Проверьте, что внутри есть `AI_MEP.tab/AI.Panel`.
- Проверьте, что путь к папке расширений добавлен в pyRevit.
- Выполните `pyRevit` -> `Reload` или перезапустите Revit.

Dockable-панель не открывается:

- Полностью перезапустите Revit.
- Проверьте, что `startup.py` лежит в корне `.extension`.
- Проверьте, что в `config.local.json` или `config.json` указано `"ui_mode": "dockable"`.

Ассистент не отвечает на запросы:

- Проверьте API-ключ.
- Проверьте интернет-соединение.
- Проверьте `base_url` и `model` в конфигурации.
- Убедитесь, что реальные ключи лежат в `config.local.json`, а не в общем `config.json`.
