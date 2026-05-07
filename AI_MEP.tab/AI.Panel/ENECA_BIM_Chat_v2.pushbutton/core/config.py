# -*- coding: utf-8 -*-

import os
import sys
import json
import io

from core.logger import APP_FOLDER, log_error, log_info, log_warning

try:
    text_type = unicode
except NameError:
    text_type = str

_CYR_UPPER = u"АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯІЇЎ"
_CYR_LOWER = u"абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїў"
_CYR_LOWER_MAP = dict(zip(_CYR_UPPER, _CYR_LOWER))

def get_script_dir():
    try:
        if sys.version_info[0] < 3 and hasattr(__file__, 'decode'):
            cur_file = __file__.decode(sys.getfilesystemencoding())
        else:
            cur_file = __file__
        module_dir = os.path.dirname(os.path.abspath(cur_file))
    except Exception as exc:
        log_error(u"Не удалось определить папку скрипта через __file__.", exc)
        import inspect
        module_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))

    if os.path.basename(module_dir).lower() == "core":
        return os.path.dirname(module_dir)
    return module_dir

SCRIPT_DIR = get_script_dir()
DOCS_FOLDER = os.path.join(SCRIPT_DIR, "docs")
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
BAN_WORDS_FILE = os.path.join(SCRIPT_DIR, "ban_words.txt")
ENV_API_KEY = "ENECA_OPENAI_API_KEY"
ENV_OPENAI_API_KEY = "OPENAI_API_KEY"


def get_user_config_file():
    appdata = os.environ.get("APPDATA")
    if not appdata:
        try:
            import System
            appdata = System.Environment.GetFolderPath(System.Environment.SpecialFolder.ApplicationData)
        except Exception as exc:
            log_error(u"Не удалось определить APPDATA для config.local.json.", exc)
            appdata = os.path.expanduser("~")
    return os.path.join(appdata, APP_FOLDER, "config.local.json")


LOCAL_CONFIG_FILE = get_user_config_file()


def _unicode_lower(value):
    if value is None:
        value = u""
    elif not isinstance(value, text_type):
        try:
            value = value.decode("utf-8", "ignore")
        except Exception:
            try:
                value = text_type(value)
            except Exception:
                value = repr(value)
    lowered = value.lower()
    return u"".join([_CYR_LOWER_MAP.get(ch, ch) for ch in lowered])


def _load_json_file(path, label):
    if not os.path.exists(path):
        return {}
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            content = f.read()
            data = json.loads(content)
        if isinstance(data, dict):
            log_info(u"Конфигурация загружена: {}".format(path))
            return data
        log_warning(u"Файл {} не является JSON-объектом: {}".format(label, path))
    except Exception as exc:
        log_error(u"Не удалось загрузить {}: {}".format(label, path), exc)
    return {}

def save_user_api_key(api_key):
    local_config = _load_json_file(LOCAL_CONFIG_FILE, "config.local.json")
    if not isinstance(local_config, dict):
        local_config = {}

    directory = os.path.dirname(LOCAL_CONFIG_FILE)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)

    local_config["api_key"] = (api_key or "").strip()
    with io.open(LOCAL_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(local_config, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write(u"\n")
    log_info(u"API-key saved to user config: {}".format(LOCAL_CONFIG_FILE))
    return LOCAL_CONFIG_FILE

def load_config():
    defaults = {
        "api_key": "",
        "model": "gpt-4.1-mini",
        "base_url": "https://api.openai.com/v1",
        "system_prompt": u"Ты — BIM-ассистент ENECA. Отвечай на русском. Ссылайся на файлы. ЖЕСТКОЕ ПРАВИЛО: Запрещено изменять модель Revit, файлы на диске и выходить за пределы папок скрипта.",
        "search_top_k": 5,
        "min_relevance": 2,
        "temperature": 0.3,
        "timeout": 60,
        "max_retries": 2,
        "max_history_messages": 8,
        "max_context_chars": 24000,
        "max_doc_context_chars": 12000,
        "max_revit_context_chars": 12000,
        "offer_fix_recommendations": True,
        "ui_mode": "window",
        "sidebar_expanded": True,
        "remember_sidebar_state": True,
        "strict_docs_mode": True,
        "fallback_web_search": False,
        "web_search_provider": "openai_responses",
        "web_search_top_k": 5,
        "web_search_timeout": 30,
        "web_summary_max_chars": 12000,
        "web_prefer_official_sources": True,
        "web_allowed_domains": [],
        "web_blocked_domains": [],
        "openai_api_key": ""
    }

    shared_config = _load_json_file(CONFIG_FILE, "config.json")
    local_config = _load_json_file(LOCAL_CONFIG_FILE, "config.local.json")
    defaults.update(shared_config)
    defaults.update(local_config)

    env_api_key = (os.environ.get(ENV_API_KEY) or "").strip()
    local_api_key = (local_config.get("api_key") or "").strip()
    shared_api_key = (shared_config.get("api_key") or "").strip()
    if env_api_key:
        defaults["api_key"] = env_api_key
        log_info(u"API-ключ взят из переменной окружения {}.".format(ENV_API_KEY))
    elif local_api_key:
        defaults["api_key"] = local_api_key
        log_info(u"API-ключ взят из config.local.json.")
    elif shared_api_key:
        defaults["api_key"] = shared_api_key
        log_warning(u"API-ключ используется из общего config.json. Рекомендуется перенести его в config.local.json или переменную окружения {}.".format(ENV_API_KEY))
    else:
        defaults["api_key"] = ""

    env_openai_api_key = (os.environ.get(ENV_OPENAI_API_KEY) or "").strip()
    local_openai_api_key = (local_config.get("openai_api_key") or "").strip()
    shared_openai_api_key = (shared_config.get("openai_api_key") or "").strip()
    if env_openai_api_key:
        defaults["openai_api_key"] = env_openai_api_key
        log_info(u"OpenAI API-ключ для web search взят из переменной окружения {}.".format(ENV_OPENAI_API_KEY))
    elif local_openai_api_key:
        defaults["openai_api_key"] = local_openai_api_key
        log_info(u"OpenAI API-ключ для web search взят из config.local.json.")
    elif shared_openai_api_key:
        defaults["openai_api_key"] = shared_openai_api_key
        log_warning(u"OpenAI API-ключ для web search используется из общего config.json. Рекомендуется перенести его в config.local.json или переменную окружения {}.".format(ENV_OPENAI_API_KEY))
    else:
        defaults["openai_api_key"] = ""

    return defaults

def load_ban_words():
    words = []
    if os.path.exists(BAN_WORDS_FILE):
        content = None
        try:
            with io.open(BAN_WORDS_FILE, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as exc:
            log_error(u"Не удалось прочитать ban_words.txt в UTF-8. Пробую windows-1251.", exc)
            try:
                with io.open(BAN_WORDS_FILE, "r", encoding="windows-1251") as f:
                    content = f.read()
            except Exception as exc:
                log_error(u"Не удалось прочитать ban_words.txt: {}".format(BAN_WORDS_FILE), exc)
        if content:
            for line in content.splitlines():
                w = _unicode_lower(line.strip())
                if w and not w.startswith(u"#"):
                    words.append(w)
    else:
        log_warning(u"Файл ban_words.txt не найден: {}".format(BAN_WORDS_FILE))
    return words
