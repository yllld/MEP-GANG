# -*- coding: utf-8 -*-

from core.logger import log_error, log_info, log_warning

PANE_GUID_STRING = "9d9f4a19-1c6b-4db6-9c4a-5e5d0f19b526"
PANE_TITLE = "MEP Assistant"

try:
    text_type = unicode
except NameError:
    text_type = str


def _to_unicode(value):
    if value is None:
        return u""
    if isinstance(value, text_type):
        return value
    try:
        return text_type(value)
    except Exception:
        return repr(value)


try:
    import clr
    clr.AddReference("RevitAPI")
    clr.AddReference("RevitAPIUI")
    clr.AddReference("PresentationFramework")
    clr.AddReference("PresentationCore")
    clr.AddReference("WindowsBase")
except Exception as exc:
    log_error(u"Не удалось подключить сборки Revit/WPF для DockablePane.", exc)

try:
    import System
    from Autodesk.Revit.UI import DockablePaneId, DockablePaneState, DockPosition, IDockablePaneProvider
except Exception as exc:
    System = None
    DockablePaneId = None
    DockablePaneState = None
    DockPosition = None
    IDockablePaneProvider = object
    log_error(u"Не удалось импортировать Revit API для DockablePane.", exc)


def get_pane_guid():
    if System is None:
        raise Exception(u"Revit API недоступен: System.Guid не загружен.")
    return System.Guid(PANE_GUID_STRING)


def get_pane_id():
    if DockablePaneId is None:
        raise Exception(u"Revit API недоступен: DockablePaneId не загружен.")
    return DockablePaneId(get_pane_guid())


class MEPAssistantDockablePaneProvider(IDockablePaneProvider):
    __namespace__ = "ENECA.MEPAssistant"

    def SetupDockablePane(self, data):
        try:
            from ui.chat_panel import ChatPanel

            panel = ChatPanel()
            try:
                panel.MinWidth = 300
                panel.MinHeight = 420
            except Exception as size_exc:
                log_warning(u"Не удалось задать минимальный размер DockablePane: {}".format(_to_unicode(size_exc)))

            data.FrameworkElement = panel
            data.InitialState = DockablePaneState()
            data.InitialState.DockPosition = DockPosition.Right

            try:
                from Autodesk.Revit.DB import Rectangle
                data.InitialState.FloatingRectangle = Rectangle(120, 120, 480, 780)
            except Exception as rect_exc:
                log_warning(u"Не удалось задать FloatingRectangle для DockablePane: {}".format(_to_unicode(rect_exc)))

            try:
                data.VisibleByDefault = False
            except Exception as visible_exc:
                log_warning(u"Не удалось задать VisibleByDefault для DockablePane: {}".format(_to_unicode(visible_exc)))

            log_info(u"DockablePane MEP Assistant подготовлена.")
        except Exception as exc:
            log_error(u"Не удалось подготовить содержимое DockablePane MEP Assistant.", exc)
            raise


def _looks_like_already_registered_error(exc):
    text = _to_unicode(exc).lower()
    markers = (
        u"already",
        u"more than once",
        u"same dockable pane id",
        u"cannot register the same",
        u"registered",
        u"register the same",
        u"same guid",
        u"зарегистр",
        u"уже"
    )
    for marker in markers:
        if marker in text:
            return True
    return False


def _looks_like_not_created_error(error):
    text = _to_unicode(error).lower()
    markers = (
        u"not been created",
        u"not created",
        u"has not been created yet",
        u"requested dockable pane",
        u"не создан"
    )
    for marker in markers:
        if marker in text:
            return True
    return False


def register_dockable_pane(ui_application):
    if ui_application is None:
        message = u"UIApplication/UIControlledApplication недоступен."
        log_error(u"DockablePane MEP Assistant не зарегистрирована: " + message)
        return False, message

    if not hasattr(ui_application, "RegisterDockablePane"):
        message = u"Переданный объект Revit API не поддерживает RegisterDockablePane."
        log_error(u"DockablePane MEP Assistant не зарегистрирована: " + message)
        return False, message

    try:
        ui_application.RegisterDockablePane(
            get_pane_id(),
            PANE_TITLE,
            MEPAssistantDockablePaneProvider()
        )
        log_info(u"DockablePane MEP Assistant зарегистрирована.")
        return True, None
    except Exception as exc:
        if _looks_like_already_registered_error(exc):
            log_info(u"DockablePane MEP Assistant уже зарегистрирована в текущей сессии Revit.")
            return True, None
        log_error(u"Revit API не дал зарегистрировать DockablePane MEP Assistant.", exc)
        return False, _to_unicode(exc)


def get_dockable_pane(ui_application):
    if ui_application is None:
        message = u"UIApplication недоступен."
        log_error(u"Невозможно получить DockablePane MEP Assistant: " + message)
        return None, message

    try:
        pane = ui_application.GetDockablePane(get_pane_id())
        return pane, None
    except Exception as exc:
        log_error(u"DockablePane MEP Assistant не зарегистрирована или недоступна.", exc)
        return None, _to_unicode(exc)


def show_dockable_pane(ui_application):
    pane, error = get_dockable_pane(ui_application)
    if error:
        if _looks_like_not_created_error(error):
            log_warning(u"DockablePane MEP Assistant зарегистрирована, но Revit еще не создал панель. Пробую повторную регистрацию/создание.")
            register_ok, register_error = register_dockable_pane(ui_application)
            if register_ok:
                pane, error = get_dockable_pane(ui_application)
            else:
                return False, register_error or error

        if error:
            if _looks_like_not_created_error(error):
                return False, (
                    u"Revit знает ID DockablePane MEP Assistant, но панель не создана. "
                    u"Обычно это происходит после Reload pyRevit: старый DockablePaneId остается в памяти Revit, "
                    u"а provider уже перезагружен. Полностью перезапустите Revit, затем откройте кнопку снова.\n\n"
                    u"Исходная ошибка Revit:\n{}"
                    .format(error)
                )
            return False, error

    try:
        pane.Show()
        log_info(u"DockablePane MEP Assistant показана.")
        return True, None
    except Exception as exc:
        log_error(u"Не удалось показать DockablePane MEP Assistant.", exc)
        return False, _to_unicode(exc)
