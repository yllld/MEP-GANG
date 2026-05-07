# Миниинструкция по подключению репозитория и внесению изменений

## Подключить репозиторий

1. Установите Git for Windows.
2. Откройте PowerShell или Git Bash в папке, где должны лежать pyRevit-расширения.
3. Клонируйте репозиторий:

```powershell
git clone <URL_РЕПОЗИТОРИЯ> "Eneca MEP R25 public.extension"
```

4. В pyRevit подключите папку `Eneca MEP R25 public.extension` как extension или положите ее в уже подключенную директорию расширений.
5. Перезапустите Revit или выполните reload pyRevit.

## Внести изменения

1. Перед началом обновите локальную копию:

```powershell
git pull
```

2. Внесите изменения в файлы проекта.
3. Проверьте статус:

```powershell
git status
```

4. Добавьте нужные файлы в commit:

```powershell
git add README.md README_RU.md GIT_WORKFLOW_RU.md startup.py AI_MEP.tab
```

5. Создайте commit с коротким понятным сообщением:

```powershell
git commit -m "Update assistant bundle names and docs"
```

6. Отправьте изменения в удаленный репозиторий:

```powershell
git push
```

## Полезные команды

```powershell
git status
git diff
git log --oneline -5
```

Не коммитьте `config.local.json`, `.env`, реальные API-ключи, логи и временные файлы. Они уже должны игнорироваться через `.gitignore`.
