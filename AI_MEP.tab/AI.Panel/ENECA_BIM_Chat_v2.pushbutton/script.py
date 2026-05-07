# -*- coding: utf-8 -*-

from core.config import load_config, _unicode_lower
from core.logger import LOG_FILE, log_error, log_info
from core.prompt_utils import to_unicode

try:
    import clr
    clr.AddReference("RevitAPIUI")
except Exception:
    pass

try:
    from Autodesk.Revit.UI import TaskDialog
except Exception:
    TaskDialog = None


def _show_message(title, message):
    try:
        if TaskDialog is not None:
            TaskDialog.Show(title, message)
            return
    except Exception as exc:
        log_error(u"Не удалось показать TaskDialog.", exc)
    log_info(u"{}: {}".format(title, message))


def _get_ui_application():
    try:
        return __revit__
    except NameError:
        return None


def _show_window():
    from ui.chat_window import ChatWindow

    window = ChatWindow()
    window.ShowDialog()


def _show_dockable():
    ui_application = _get_ui_application()
    if ui_application is None:
        _show_message(
            u"MEP Assistant",
            u"Revit API недоступен, поэтому dockable-панель нельзя показать.\n"
            u"Переключите config.local.json или config.json на \"ui_mode\": \"window\".\n"
            u"Журнал: {}".format(LOG_FILE)
        )
        return

    try:
        from ui.dockable_pane import show_dockable_pane
        ok, error = show_dockable_pane(ui_application)
    except Exception as exc:
        log_error(u"Ошибка при обращении к DockablePane MEP Assistant.", exc)
        ok = False
        error = to_unicode(exc)

    if ok:
        return

    _show_message(
        u"MEP Assistant",
        u"Dockable-панель MEP Assistant не зарегистрирована или недоступна.\n\n"
        u"Что можно сделать:\n"
        u"1. Полностью перезапустить Revit, чтобы Revit заново зарегистрировал DockablePane.\n"
        u"2. Временно переключить настройку на \"ui_mode\": \"window\" и открыть обычное окно.\n\n"
        u"Подробности записаны в журнал:\n{}\n\n{}"
        .format(LOG_FILE, error or u"Нет дополнительных данных.")
    )


def main():
    config = load_config()
    ui_mode = _unicode_lower(to_unicode(config.get("ui_mode", "window"))).strip()

    if ui_mode == u"dockable":
        _show_dockable()
    else:
        _show_window()

if __name__ == "__main__":
    main()
