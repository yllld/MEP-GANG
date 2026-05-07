# -*- coding: utf-8 -*-

import io
import json
import os
import shutil
import sys


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

TEST_ROOT = os.path.join(ROOT_DIR, "tests", "_tmp_run_{}".format(os.getpid()))
if not os.path.isdir(TEST_ROOT):
    os.makedirs(TEST_ROOT)
OLD_APPDATA = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(TEST_ROOT, "appdata")
TEMP_COUNTER = [0]

try:
    text_type = unicode
except NameError:
    text_type = str

from core import config as config_module
from core import doc_search
from core import web_search
from core.prompt_utils import build_doc_context_and_sources, safe_truncate, to_unicode


def to_text(value):
    if value is None:
        return u""
    if isinstance(value, text_type):
        return value
    try:
        return value.decode("utf-8", "ignore")
    except Exception:
        return text_type(value)


def assert_true(condition, message):
    if not condition:
        raise AssertionError(message)


def assert_equal(actual, expected, message):
    if actual != expected:
        raise AssertionError(u"{} Expected {!r}, got {!r}".format(message, expected, actual))


def assert_in(needle, haystack, message):
    if needle not in haystack:
        raise AssertionError(u"{} {!r} not found in {!r}".format(message, needle, haystack))


def make_dir(path):
    if not os.path.isdir(path):
        os.makedirs(path)


def make_temp_dir(prefix):
    TEMP_COUNTER[0] += 1
    path = os.path.join(TEST_ROOT, "{}{}".format(prefix, TEMP_COUNTER[0]))
    make_dir(path)
    return path


def write_text(path, text, encoding="utf-8"):
    with io.open(path, "w", encoding=encoding) as f:
        f.write(to_text(text))


def write_bytes(path, data):
    with open(path, "wb") as f:
        f.write(data)


def write_json(path, data):
    content = json.dumps(data, ensure_ascii=False, indent=2)
    write_text(path, content, "utf-8")


def patch_module_path(module, name, value):
    old_value = getattr(module, name)
    setattr(module, name, value)
    return old_value


def test_load_config_priority():
    temp_dir = make_temp_dir("config_")
    shared_config = os.path.join(temp_dir, "config.json")
    local_config = os.path.join(temp_dir, "config.local.json")

    write_json(shared_config, {
        "api_key": "shared-key",
        "openai_api_key": "shared-openai-key",
        "model": "shared-model",
        "temperature": 0.1,
        "max_context_chars": 100
    })
    write_json(local_config, {
        "api_key": "local-key",
        "openai_api_key": "local-openai-key",
        "model": "local-model",
        "max_context_chars": 200
    })

    old_config_file = patch_module_path(config_module, "CONFIG_FILE", shared_config)
    old_local_config_file = patch_module_path(config_module, "LOCAL_CONFIG_FILE", local_config)
    old_env_key = os.environ.get(config_module.ENV_API_KEY)
    old_openai_env_key = os.environ.get(config_module.ENV_OPENAI_API_KEY)

    try:
        if config_module.ENV_API_KEY in os.environ:
            del os.environ[config_module.ENV_API_KEY]

        cfg = config_module.load_config()
        assert_equal(cfg.get("api_key"), "local-key", "config.local.json must override shared api_key.")
        assert_equal(cfg.get("openai_api_key"), "local-openai-key", "config.local.json must override shared openai_api_key.")
        assert_equal(cfg.get("model"), "local-model", "config.local.json must override shared model.")
        assert_equal(cfg.get("temperature"), 0.1, "shared config value must be preserved if local does not override it.")
        assert_equal(cfg.get("max_context_chars"), 200, "local config must override shared max_context_chars.")
        assert_equal(cfg.get("offer_fix_recommendations"), True, "offer_fix_recommendations must be enabled by default.")
        assert_equal(cfg.get("sidebar_expanded"), True, "sidebar_expanded must be enabled by default.")
        assert_equal(cfg.get("remember_sidebar_state"), True, "remember_sidebar_state must be enabled by default.")

        os.environ[config_module.ENV_API_KEY] = "env-key"
        os.environ[config_module.ENV_OPENAI_API_KEY] = "env-openai-key"
        cfg = config_module.load_config()
        assert_equal(cfg.get("api_key"), "env-key", "environment api key must have highest priority.")
        assert_equal(cfg.get("openai_api_key"), "env-openai-key", "OPENAI_API_KEY must have highest priority for web search.")
    finally:
        setattr(config_module, "CONFIG_FILE", old_config_file)
        setattr(config_module, "LOCAL_CONFIG_FILE", old_local_config_file)
        if old_env_key is None:
            if config_module.ENV_API_KEY in os.environ:
                del os.environ[config_module.ENV_API_KEY]
        else:
            os.environ[config_module.ENV_API_KEY] = old_env_key
        if old_openai_env_key is None:
            if config_module.ENV_OPENAI_API_KEY in os.environ:
                del os.environ[config_module.ENV_OPENAI_API_KEY]
        else:
            os.environ[config_module.ENV_OPENAI_API_KEY] = old_openai_env_key


def test_load_ban_words_utf8_and_windows1251():
    temp_dir = make_temp_dir("ban_words_")
    ban_file = os.path.join(temp_dir, "ban_words.txt")
    old_ban_words_file = patch_module_path(config_module, "BAN_WORDS_FILE", ban_file)

    try:
        write_text(ban_file, u"# comment\nЗапрет\nопасная команда\n", "utf-8")
        words = config_module.load_ban_words()
        assert_in(u"запрет", words, "utf-8 ban_words must be read.")
        assert_in(u"опасная команда", words, "utf-8 ban_words phrase must be read.")

        write_bytes(ban_file, u"Секрет\nКоманда\n".encode("windows-1251"))
        words = config_module.load_ban_words()
        assert_in(u"секрет", words, "windows-1251 ban_words must be read.")
        assert_in(u"команда", words, "windows-1251 ban_words must be lower-cased.")
    finally:
        setattr(config_module, "BAN_WORDS_FILE", old_ban_words_file)


def test_markdown_loading_and_search():
    temp_dir = make_temp_dir("docs_")
    docs_dir = os.path.join(temp_dir, "docs")
    nested_dir = os.path.join(docs_dir, "nested")
    make_dir(nested_dir)

    write_text(
        os.path.join(docs_dir, "visibility.md"),
        u"# Общие сведения\n"
        u"Вводный текст.\n\n"
        u"## Видимость элементов\n"
        u"Если элемент не виден на виде, проверьте локальное скрытие, категорию, фильтры и шаблон вида.\n\n"
        u"### View Range\n"
        u"Для планов проверьте диапазон видимости.\n",
        "utf-8"
    )
    write_text(
        os.path.join(nested_dir, "schedule.md"),
        u"# Спецификации\n"
        u"## Попадание в спецификацию\n"
        u"Элемент должен совпадать с категорией спецификации и проходить фильтры.\n",
        "utf-8"
    )

    old_docs_folder = patch_module_path(doc_search, "DOCS_FOLDER", docs_dir)
    try:
        docs = doc_search.get_docs_content()
        status = doc_search.get_docs_status()
        assert_equal(status.get("files_count"), 2, "Markdown loader must read .md files recursively.")
        assert_true(len(docs) >= 3, "Markdown loader must split files into heading chunks.")

        rel_paths = [to_text(item.get("relative_path")).replace("\\", "/") for item in docs]
        assert_true(any(path.endswith("nested/schedule.md") for path in rel_paths), "Nested markdown file must be included.")

        results = doc_search.search_docs(
            u"почему элемент не виден на виде",
            docs,
            {"search_top_k": 3, "min_relevance": 2}
        )
        assert_true(results, "Search must find relevant chunks.")
        assert_in(u"Видимость элементов", results[0].get("heading"), "Search must find the relevant heading.")

        schedule_results = doc_search.search_docs(
            u"почему элемент не попадает в спецификацию",
            docs,
            {"search_top_k": 3, "min_relevance": 2}
        )
        assert_true(schedule_results, "Search must find schedule-related chunks.")
        assert_in(u"Попадание в спецификацию", schedule_results[0].get("heading"), "Search must understand related schedule wording.")

        weak_results = doc_search.search_docs(
            u"почему как что",
            docs,
            {"search_top_k": 3, "min_relevance": 2}
        )
        assert_equal(weak_results, [], "Stop-word-only query must not match random chunks.")
    finally:
        setattr(doc_search, "DOCS_FOLDER", old_docs_folder)


def test_empty_docs_folder_does_not_crash():
    temp_dir = make_temp_dir("empty_docs_")
    docs_dir = os.path.join(temp_dir, "docs")
    make_dir(docs_dir)

    old_docs_folder = patch_module_path(doc_search, "DOCS_FOLDER", docs_dir)
    try:
        docs = doc_search.get_docs_content()
        status = doc_search.get_docs_status()
        assert_equal(docs, [], "Empty docs folder must return an empty list.")
        assert_equal(status.get("files_count"), 0, "Empty docs folder must report zero files.")
        results = doc_search.search_docs(u"любой вопрос", docs, {"search_top_k": 3, "min_relevance": 2})
        assert_equal(results, [], "Search over empty docs must return an empty list.")
    finally:
        setattr(doc_search, "DOCS_FOLDER", old_docs_folder)


def test_truncate_and_sources():
    text = u"абвгдежзийклмнопрстуфхцчшщ" * 4
    truncated = safe_truncate(text, 40)
    assert_true(len(truncated) <= 40, "Truncated text must respect max_chars.")
    assert_in(u"обрезан", truncated, "Truncated text must contain a marker.")

    tail_text = u"начало-" + (u"середина" * 20) + u"-конец"
    truncated_tail = safe_truncate(tail_text, 45, keep_tail=True)
    assert_true(truncated_tail.endswith(u"-конец"), "Tail truncation must preserve the end of text.")

    hits = [
        {
            "file_name": "visibility.md",
            "relative_path": "visibility.md",
            "heading": u"Видимость элементов",
            "text": u"Если элемент не виден на виде, проверьте фильтры."
        },
        {
            "file_name": "visibility.md",
            "relative_path": "visibility.md",
            "heading": u"Видимость элементов",
            "text": u"Повторный фрагмент того же раздела."
        }
    ]
    context, sources = build_doc_context_and_sources(hits)
    assert_equal(len(sources), 1, "Duplicate sources must be collapsed.")
    assert_equal(sources[0], u"Файл: visibility.md, раздел: Видимость элементов", "Source format must match UI contract.")
    assert_in(u"Источник: visibility.md", context, "Context must include relative path.")
    assert_in(u"Раздел: Видимость элементов", context, "Context must include heading.")


def test_mojibake_repair():
    text = u"Привет, общие координаты"
    broken_cp1252 = text.encode("utf-8").decode("cp1252")
    broken_cp1251 = text.encode("utf-8").decode("windows-1251")

    assert_equal(to_unicode(broken_cp1252), text, "cp1252 mojibake must be repaired.")
    assert_equal(to_unicode(broken_cp1251), text, "windows-1251 mojibake must be repaired.")
    assert_equal(to_unicode(text), text, "Normal Cyrillic text must not be changed.")


def test_web_fallback_decision():
    called = []

    def fake_web_search():
        called.append(True)

    cfg = {"strict_docs_mode": True, "fallback_web_search": True}
    if web_search.should_use_web_fallback([], cfg):
        fake_web_search()
    assert_equal(called, [], "strict_docs_mode=true must not call web fallback.")

    cfg = {"strict_docs_mode": False, "fallback_web_search": True}
    if web_search.should_use_web_fallback([], cfg):
        fake_web_search()
    assert_equal(len(called), 1, "strict_docs_mode=false and fallback_web_search=true must call web fallback.")

    assert_equal(
        web_search.should_use_web_fallback([{"text": "hit"}], cfg),
        False,
        "Existing docs hits must disable web fallback."
    )


def test_build_web_context_and_sources():
    hits = [
        {
            "title": "Autodesk Help",
            "url": "https://help.autodesk.com/view/RVT/2025/ENU/",
            "snippet": "Official Revit documentation snippet."
        },
        {
            "title": "Autodesk Help",
            "url": "https://help.autodesk.com/view/RVT/2025/ENU/",
            "snippet": "Duplicate source snippet."
        }
    ]
    context, sources = web_search.build_web_context_and_sources(hits)
    assert_equal(len(sources), 1, "Duplicate web sources must be collapsed.")
    assert_in(u"Источник: Autodesk Help", context, "WEB_CONTEXT must include source title.")
    assert_in(u"URL: https://help.autodesk.com/view/RVT/2025/ENU/", context, "WEB_CONTEXT must include URL.")
    assert_in(u"Фрагмент:", context, "WEB_CONTEXT must include snippet label.")


def test_web_domain_filters():
    results = [
        {"title": "Autodesk", "url": "https://help.autodesk.com/view/RVT/2025/ENU/", "snippet": "ok"},
        {"title": "Forum", "url": "https://forum.example.com/thread", "snippet": "blocked"},
        {"title": "Other", "url": "https://other.example.org/page", "snippet": "other"}
    ]

    filtered = web_search.apply_domain_filters(results, ["autodesk.com"], [])
    assert_equal(len(filtered), 1, "allowed_domains must keep only matching domains.")
    assert_equal(filtered[0].get("domain"), "help.autodesk.com", "allowed_domains must allow subdomains.")

    filtered = web_search.apply_domain_filters(results, [], ["example.com"])
    domains = [item.get("domain") for item in filtered]
    assert_true("forum.example.com" not in domains, "blocked_domains must remove matching subdomains.")
    assert_true("help.autodesk.com" in domains, "blocked_domains must keep unrelated domains.")


def test_web_key_masking_and_provider_error():
    key = "sk-test-secret-value"
    text = "Authorization: Bearer sk-test-secret-value"
    sanitized = web_search.sanitize_log_text(text, key)
    assert_true(key not in sanitized, "Full OpenAI key must be masked in log text.")
    assert_in("sk-t", sanitized, "Masked key should keep a short prefix for diagnostics.")

    hits, err = web_search.search_web("query", {"web_search_provider": "unknown"})
    assert_equal(hits, [], "Unsupported provider must return no hits.")
    assert_equal(err, u"Провайдер web search не настроен.", "Unsupported provider must return configured error.")


def run_all():
    test_load_config_priority()
    test_load_ban_words_utf8_and_windows1251()
    test_markdown_loading_and_search()
    test_empty_docs_folder_does_not_crash()
    test_truncate_and_sources()
    test_mojibake_repair()
    test_web_fallback_decision()
    test_build_web_context_and_sources()
    test_web_domain_filters()
    test_web_key_masking_and_provider_error()


if __name__ == "__main__":
    try:
        run_all()
        print("ALL TESTS PASSED")
    finally:
        if OLD_APPDATA is None:
            if "APPDATA" in os.environ:
                del os.environ["APPDATA"]
        else:
            os.environ["APPDATA"] = OLD_APPDATA
        shutil.rmtree(TEST_ROOT, ignore_errors=True)
