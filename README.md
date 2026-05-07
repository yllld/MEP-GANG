# MEP-GANG

MEP-GANG is a pyRevit/Revit automation sandbox for the MEP team. The current focus is ENECA MEP Assistant: a WPF-based assistant for searching ENECA documentation and inspecting the current Revit model context without modifying the model.

## Variants

| Variant | Purpose | Notes |
| --- | --- | --- |
| `Eneca MEP R25.tab/AI.Panel/ENECA_BIM_Chat.pushbutton` | Early/simple prototype | Basic pyRevit button and documentation assets. |
| `Eneca MEP R25.tab/AI.Panel/ENECA_BIM_Chat_COPY.pushbutton` | Window assistant | WPF `ChatWindow`, documentation search, model context, API client, tests. |
| `Eneca MEP R25.tab/AI.Panel/ENECA_BIM_Chat_COPY2.pushbutton` | Dockable assistant | `ChatPanel`, classic `ChatWindow` wrapper, Revit `DockablePane` provider, compact dockable UI. |

## Features

- pyRevit button for launching MEP Assistant.
- WPF UI with Documentation and Model modes.
- Search through local ENECA documentation in `docs/`.
- Revit model context reader for selected elements and active view analysis.
- API client compatible with OpenAI-style chat endpoints.
- Safe assistant rules: no Revit model edits and no transactions.
- Optional DockablePane mode for docking the assistant inside Revit near Properties/Project Browser.

## Dockable Mode

The dockable variant uses:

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

1. Copy the required `.pushbutton` folder into a pyRevit extension panel, for example:

```text
Eneca MEP R25 public.extension/
  Eneca MEP R25.tab/
    AI.Panel/
      ENECA_BIM_Chat_COPY2.pushbutton/
```

2. For dockable mode, keep `startup.py` in the extension root:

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