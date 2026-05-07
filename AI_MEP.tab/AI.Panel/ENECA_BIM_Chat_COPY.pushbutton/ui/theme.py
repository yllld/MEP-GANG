# -*- coding: utf-8 -*-

from core.logger import log_error

try:
    import clr
    clr.AddReference("PresentationCore")
except Exception as exc:
    log_error(u"Не удалось подключить PresentationCore для темы интерфейса.", exc)

from System.Windows.Media import Color

def hex_to_rgb(hex_str):
    hex_str = hex_str.lstrip('#')
    return Color.FromRgb(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))

def is_revit_dark_theme():
    try:
        revit_app = __revit__
    except NameError:
        return False

    try:
        if int(revit_app.Application.VersionNumber) >= 2024:
            try:
                import clr
                clr.AddReference("RevitAPIUI")
            except Exception as exc:
                log_error(u"Не удалось подключить RevitAPIUI для определения темы Revit.", exc)
            from Autodesk.Revit.UI import UIThemeManager, UITheme
            if UIThemeManager.CurrentTheme == UITheme.Dark:
                return True
    except Exception as exc:
        log_error(u"Не удалось определить тему Revit.", exc)
    return False

is_dark_theme = is_revit_dark_theme()
if is_dark_theme:
    COLOR_BG = hex_to_rgb("#222933")
    COLOR_PANEL = hex_to_rgb("#1A2028")
    COLOR_ACCENT = hex_to_rgb("#86C3B7")
    COLOR_ACCENT2 = hex_to_rgb("#86C3B7")
    COLOR_USER_BG = hex_to_rgb("#2C3E50")
    COLOR_BOT_BG = hex_to_rgb("#2A323D")
    COLOR_WARNING_BG = hex_to_rgb("#8B0000")
    COLOR_THINK_BG = hex_to_rgb("#303845")
    COLOR_TEXT = hex_to_rgb("#EEEEEE")
    COLOR_SUBTEXT = hex_to_rgb("#AAAAAA")
    COLOR_INPUT_BG = hex_to_rgb("#151A20")
    COLOR_BORDER = hex_to_rgb("#3B4453")
    COLOR_SEND_BTN = hex_to_rgb("#86C3B7")
    COLOR_BTN_TEXT = hex_to_rgb("#222933")
    COLOR_CARD = hex_to_rgb("#26313D")
    COLOR_CARD_ALT = hex_to_rgb("#1F2731")
else:
    COLOR_BG = hex_to_rgb("#FFFFFF")
    COLOR_PANEL = hex_to_rgb("#F0F0F0")
    COLOR_ACCENT = hex_to_rgb("#075E4B")
    COLOR_ACCENT2 = hex_to_rgb("#075E4B")
    COLOR_USER_BG = hex_to_rgb("#E0F2F1")
    COLOR_BOT_BG = hex_to_rgb("#F5F5F5")
    COLOR_WARNING_BG = hex_to_rgb("#FFCDD2")
    COLOR_THINK_BG = hex_to_rgb("#FFF9C4")
    COLOR_TEXT = hex_to_rgb("#111111")
    COLOR_SUBTEXT = hex_to_rgb("#555555")
    COLOR_INPUT_BG = hex_to_rgb("#FFFFFF")
    COLOR_BORDER = hex_to_rgb("#CCCCCC")
    COLOR_SEND_BTN = hex_to_rgb("#075E4B")
    COLOR_BTN_TEXT = hex_to_rgb("#FFFFFF")
    COLOR_CARD = hex_to_rgb("#FFFFFF")
    COLOR_CARD_ALT = hex_to_rgb("#FAFAFA")
