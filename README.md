# MEP-GANG

MEP-GANG is a pyRevit/Revit automation sandbox for the MEP team. The current focus is ENECA MEP Assistant: a WPF-based assistant for searching ENECA documentation and inspecting the current Revit model context without modifying the model.

Russian documentation is available in [README_RU.md](README_RU.md).
User installation guide for pyRevit is available in [PYREVIT_INSTALL_RU.md](PYREVIT_INSTALL_RU.md).

## Variants

| Variant | Purpose | Notes |
| --- | --- | --- |
| `AI_MEP.tab/AI.Panel/ENECA_BIM_Chat_v1.pushbutton` | Window assistant | WPF `ChatWindow`, documentation search, model context, API client, tests. |
| `AI_MEP.tab/AI.Panel/ENECA_BIM_Chat_v2.pushbutton` | Dockable assistant | `ChatPanel`, classic `ChatWindow` wrapper, Revit `DockablePane` provider, compact dockable UI. |

## Features

- pyRevit buttons for launching MEP Assistant v1 or v2.
- WPF UI with Documentation and Model modes.
- Search through local ENECA documentation in `docs/`.
- Revit model context reader for selected elements and active view analysis.
- API client compatible with OpenAI-style chat endpoints.
- Safe assistant rules: no Revit model edits and no transactions.
- DockablePane mode in `ENECA_BIM_Chat_v2.pushbutton` for docking the assistant inside Revit near Properties/Project Browser.

## Dockable Mode

The dockable v2 variant uses:

- `ui/chat_panel.py` as reusable WPF `UserControl` content.
- `ui/chat_window.py` as the old modal window wrapper, so `ChatWindow().ShowDialog()` still works.
- `ui/dockable_pane.py` for permanent GUID, `DockablePaneId`, provider, registration, and show helpers.
- extension-level `startup.py` for registration during pyRevit/Revit startup.
- `config.json` / `config.local.json` setting:

```json
"ui_mode": "dockable"
```

Use `"ui_mode": "window"` for the classic modal window.

## Installation

1. Copy or clone the extension folder so pyRevit can load this structure:

```text
Eneca MEP R25 public.extension/
  AI_MEP.tab/
    AI.Panel/
      ENECA_BIM_Chat_v1.pushbutton/
      ENECA_BIM_Chat_v2.pushbutton/
```

2. For dockable v2 mode, keep `startup.py` in the extension root:

```text
Eneca MEP R25 public.extension/startup.py
```

3. Reload pyRevit or restart Revit. If DockablePane registration gets stuck after pyRevit reload, fully restart Revit because Revit can keep old `DockablePaneId` values in memory.

## Configuration

Prefer user-local configuration for secrets:

```text
%APPDATA%/ENECA_MEP_Assistant/config.local.json
```

Example:

```json
{
  "api_key": "",
  "model": "llama-3.3-70b-versatile",
  "base_url": "https://api.groq.com/openai/v1",
  "ui_mode": "dockable",
  "sidebar_expanded": false
}
```

Environment variables are also supported:

- `ENECA_OPENAI_API_KEY`
- `OPENAI_API_KEY`

## Security Notes

Do not commit real API keys. Shared `config.json` files should contain empty keys or example values only. The assistant is designed for read-only Revit analysis and must not create transactions or modify the Revit model.

## Development Notes

Compatibility target:

- pyRevit / IronPython style code.
- No f-strings.
- No dataclasses.
- No async/await.
- No pathlib.
- No external pip dependencies.

Revit API behavior must be verified inside Revit/pyRevit.
