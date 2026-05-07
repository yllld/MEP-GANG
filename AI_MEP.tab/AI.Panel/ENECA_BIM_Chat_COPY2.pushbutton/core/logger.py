# -*- coding: utf-8 -*-

import os
import sys
import io
import traceback
import datetime

try:
    import System
except Exception:
    System = None

try:
    text_type = unicode
except NameError:
    text_type = str


APP_FOLDER = "ENECA_MEP_Assistant"
LOG_FILE_NAME = "assistant.log"


def _to_unicode(value):
    if value is None:
        return u""
    if isinstance(value, text_type):
        return value
    try:
        if sys.version_info[0] < 3:
            return value.decode("utf-8", "ignore")
    except Exception:
        return repr(value)
    try:
        return text_type(value)
    except Exception:
        return repr(value)


def _get_appdata_dir():
    appdata = os.environ.get("APPDATA")
    if appdata:
        return appdata

    if System is not None:
        try:
            appdata = System.Environment.GetFolderPath(System.Environment.SpecialFolder.ApplicationData)
            if appdata:
                return appdata
        except Exception:
            return os.path.expanduser("~")

    return os.path.expanduser("~")


LOG_DIR = os.path.join(_get_appdata_dir(), APP_FOLDER, "logs")
LOG_FILE = os.path.join(LOG_DIR, LOG_FILE_NAME)


def get_log_file_path():
    return LOG_FILE


def _ensure_log_dir():
    if os.path.exists(LOG_DIR):
        return
    try:
        os.makedirs(LOG_DIR)
    except OSError:
        if not os.path.exists(LOG_DIR):
            raise


def _format_exception(exc):
    if exc is None:
        return u""

    details = u""
    try:
        details = _to_unicode(traceback.format_exc())
    except Exception:
        details = u""

    if details and details.strip() and details.strip() != u"None":
        return details

    return _to_unicode(repr(exc))


def _write(level, message, exc=None):
    try:
        _ensure_log_dir()
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = u"[{}] [{}] {}".format(timestamp, level, _to_unicode(message))
        exc_text = _format_exception(exc)
        if exc_text:
            line += u"\n" + exc_text
        line += u"\n"

        with io.open(LOG_FILE, "a", encoding="utf-8") as log_file:
            log_file.write(line)
        return True
    except Exception:
        return False


def log_debug(message):
    return _write("DEBUG", message)


def log_info(message):
    return _write("INFO", message)


def log_warning(message):
    return _write("WARNING", message)


def log_error(message, exc=None):
    return _write("ERROR", message, exc)
