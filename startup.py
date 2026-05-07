# -*- coding: utf-8 -*-

import os
import sys


def _safe_print(message):
    try:
        print(message)
    except Exception:
        pass


def _find_assistant_folder(extension_root):
    known_folder = os.path.join(
        extension_root,
        "Eneca MEP R25.tab",
        "AI.Panel",
        "ENECA_BIM_Chat_COPY2.pushbutton"
    )
    if os.path.exists(os.path.join(known_folder, "ui", "dockable_pane.py")):
        return known_folder

    try:
        for dirpath, dirnames, filenames in os.walk(extension_root):
            if os.path.exists(os.path.join(dirpath, "ui", "dockable_pane.py")):
                if os.path.exists(os.path.join(dirpath, "core", "config.py")):
                    return dirpath
    except Exception as exc:
        _safe_print(u"MEP Assistant startup: не удалось найти папку ассистента: {}".format(exc))
    return None


def _get_revit_application():
    try:
        return __uiControlledApplication__
    except NameError:
        pass

    try:
        return __revit__
    except NameError:
        pass

    try:
        from pyrevit import revit
        if revit.uidoc is not None:
            return revit.uidoc.Application
    except Exception:
        pass

    return None


def _startup():
    extension_root = os.path.dirname(os.path.abspath(__file__))
    assistant_folder = _find_assistant_folder(extension_root)
    if not assistant_folder:
        _safe_print(u"MEP Assistant startup: папка ассистента не найдена.")
        return

    if assistant_folder not in sys.path:
        sys.path.insert(0, assistant_folder)

    try:
        from core.logger import log_error, log_info
    except Exception as exc:
        _safe_print(u"MEP Assistant startup: журнал недоступен: {}".format(exc))
        log_error = None
        log_info = None

    try:
        from ui.dockable_pane import register_dockable_pane
        revit_app = _get_revit_application()
        ok, error = register_dockable_pane(revit_app)
        if ok:
            if log_info:
                log_info(u"startup.py зарегистрировал DockablePane MEP Assistant.")
        else:
            if log_error:
                log_error(u"startup.py не смог зарегистрировать DockablePane MEP Assistant: {}".format(error))
            else:
                _safe_print(u"MEP Assistant startup: DockablePane не зарегистрирована: {}".format(error))
    except Exception as exc:
        if log_error:
            log_error(u"Критическая ошибка startup.py при регистрации DockablePane MEP Assistant.", exc)
        else:
            _safe_print(u"MEP Assistant startup: критическая ошибка: {}".format(exc))


_startup()