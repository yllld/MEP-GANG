# -*- coding: utf-8 -*-

import os
import re
import io

try:
    import System
except Exception:
    System = None

from core.config import DOCS_FOLDER, _unicode_lower
from core.logger import log_debug, log_error, log_info, log_warning


HEADING_RE = re.compile(r'^\s*(#{1,3})\s+(.+?)\s*#*\s*$', re.UNICODE)
NON_WORD_RE = re.compile(r'[^\w]+', re.UNICODE)
SPACES_RE = re.compile(r'\s+', re.UNICODE)
WORD_RE = re.compile(r'\w+', re.UNICODE)
RUSSIAN_ENDINGS = (
    u"иями", u"ями", u"ами", u"иях", u"ьях",
    u"ого", u"его", u"ому", u"ему", u"ыми", u"ими",
    u"ов", u"ев", u"ей", u"ам", u"ям", u"ах", u"ях",
    u"ой", u"ый", u"ий", u"ая", u"ое", u"ые", u"ую", u"юю",
    u"ом", u"ем", u"ы", u"и", u"а", u"я", u"е", u"у", u"ю"
)

STOP_WORDS = set([
    u"почему", u"зачем", u"какой", u"какая", u"какие", u"какое",
    u"куда", u"где", u"когда", u"если", u"или", u"при", u"для",
    u"надо", u"нужно", u"можно", u"будет", u"быть", u"есть",
    u"это", u"этот", u"эта", u"эти", u"того", u"тому", u"так",
    u"как", u"что", u"чем", u"через", u"после", u"перед",
    u"меня", u"мне", u"мой", u"моя", u"мои", u"наш", u"ваш",
    u"revit", u"eneca", u"bim"
])

SYNONYM_GROUPS = (
    (u"видимость", u"виден", u"видно", u"видимый", u"скрыт", u"скрытие", u"отображается", u"отображение", u"показывается"),
    (u"вид", u"план", u"разрез", u"фасад", u"лист"),
    (u"спецификация", u"спецификации", u"ведомость", u"таблица"),
    (u"попадает", u"попадание", u"включен", u"включение", u"выводится", u"отображается"),
    (u"фильтр", u"фильтры", u"отбор", u"условие", u"правило"),
    (u"категория", u"категории", u"подкатегория", u"подкатегории"),
    (u"параметр", u"параметры", u"значение", u"значения"),
    (u"шаблон", u"шаблон вида", u"view template"),
    (u"диапазон", u"view range", u"секущий", u"глубина"),
    (u"стадия", u"стадии", u"фаза", u"фазы"),
    (u"рабочий набор", u"workset", u"рн"),
    (u"вариант", u"вариант проектирования", u"design option")
)

_LAST_DOC_STATUS = {
    "folder": DOCS_FOLDER,
    "files_count": 0,
    "chunks_count": 0,
    "errors": []
}


def _to_unicode(value):
    if value is None:
        return u""
    if isinstance(value, type(u"")):
        return value
    try:
        return value.decode("utf-8", "ignore")
    except Exception:
        try:
            return unicode(value)
        except Exception:
            return repr(value)


def _normalize_text(text):
    text = _unicode_lower(_to_unicode(text)).replace(u"ё", u"е")
    text = NON_WORD_RE.sub(u' ', text)
    return SPACES_RE.sub(u' ', text).strip()


def _tokenize(text):
    tokens = WORD_RE.findall(_normalize_text(text))
    result = []
    seen = set()
    for token in tokens:
        if len(token) <= 2:
            continue
        if token in seen:
            continue
        seen.add(token)
        result.append(token)
    return result


def _soft_stem(token):
    if len(token) <= 4:
        return token
    for ending in RUSSIAN_ENDINGS:
        if token.endswith(ending) and len(token) - len(ending) >= 4:
            return token[:-len(ending)]
    return token


def _meaningful_tokens(text):
    result = []
    seen = set()
    for token in _tokenize(text):
        if token in STOP_WORDS:
            continue
        if token in seen:
            continue
        seen.add(token)
        result.append(token)
    return result


def _token_forms(token):
    forms = set([token, _soft_stem(token)])
    for group in SYNONYM_GROUPS:
        group_forms = set()
        for word in group:
            for part in _tokenize(word):
                group_forms.add(part)
                group_forms.add(_soft_stem(part))
        if forms.intersection(group_forms):
            forms.update(group_forms)
    return forms


def _target_terms(normalized_text):
    words = set(normalized_text.split())
    terms = set(words)
    for word in words:
        terms.add(_soft_stem(word))
    return terms


def _phrase_words(query):
    words = []
    for word in _normalize_text(query).split():
        if word == u"не":
            words.append(word)
        elif len(word) > 2 and word not in STOP_WORDS:
            words.append(word)
    return words


def _add_phrase_candidate(candidates, seen, words):
    if not words:
        return
    if len(words) <= 2 and u"не" in words:
        return
    phrase = u" ".join(words).strip()
    if len(phrase) <= 2:
        return
    if phrase in seen:
        return
    seen.add(phrase)
    candidates.append(phrase)


def _phrase_candidates(query):
    words = _phrase_words(query)
    candidates = []
    seen = set()

    _add_phrase_candidate(candidates, seen, words)

    max_size = min(6, len(words))
    for size in range(max_size, 1, -1):
        for index in range(0, len(words) - size + 1):
            _add_phrase_candidate(candidates, seen, words[index:index + size])

    return candidates[:10]


def _ordered_words_match(phrase_words, target_words):
    if not phrase_words or not target_words:
        return False

    index = 0
    for word in target_words:
        wanted = phrase_words[index]
        if word == wanted or _soft_stem(word) == _soft_stem(wanted):
            index += 1
            if index >= len(phrase_words):
                return True
    return False


def _safe_relpath(path, root):
    try:
        return os.path.relpath(path, root)
    except Exception:
        root_norm = os.path.abspath(root)
        path_norm = os.path.abspath(path)
        if path_norm.lower().startswith(root_norm.lower()):
            rel = path_norm[len(root_norm):].lstrip("\\/")
            if rel:
                return rel
        return os.path.basename(path)


def _set_last_doc_status(files_count, chunks_count, errors):
    global _LAST_DOC_STATUS
    _LAST_DOC_STATUS = {
        "folder": DOCS_FOLDER,
        "files_count": files_count,
        "chunks_count": chunks_count,
        "errors": list(errors or [])
    }


def get_docs_status():
    return {
        "folder": _LAST_DOC_STATUS.get("folder", DOCS_FOLDER),
        "files_count": _LAST_DOC_STATUS.get("files_count", 0),
        "chunks_count": _LAST_DOC_STATUS.get("chunks_count", 0),
        "errors": list(_LAST_DOC_STATUS.get("errors", []))
    }


def _read_text_file(path, errors=None):
    first_exc = None
    if System is not None:
        try:
            from System.IO import File
            return File.ReadAllText(path, System.Text.Encoding.UTF8)
        except Exception as exc:
            first_exc = exc

    try:
        with io.open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as exc:
        log_error(u"Не удалось прочитать md-файл: {}".format(path), exc)
        if first_exc is not None:
            log_error(u"Первичная ошибка чтения md-файла через System.IO: {}".format(path), first_exc)
        if errors is not None:
            errors.append(u"Не удалось прочитать файл: {}".format(os.path.basename(path)))
        return u""


def _find_markdown_files():
    files = []
    if not os.path.exists(DOCS_FOLDER):
        log_warning(u"Папка документации не найдена: {}".format(DOCS_FOLDER))
        return files

    if System is not None:
        try:
            from System.IO import Directory, SearchOption
            found = Directory.GetFiles(DOCS_FOLDER, "*.md", SearchOption.AllDirectories)
            for fpath in found:
                files.append(_to_unicode(fpath))
            return files
        except Exception as exc:
            log_error(u"Не удалось получить список md-файлов через System.IO. Пробую os.walk.", exc)

    try:
        for root, dirs, names in os.walk(DOCS_FOLDER):
            for name in names:
                if name.lower().endswith(".md"):
                    files.append(os.path.join(root, name))
    except Exception as exc:
        log_error(u"Не удалось получить список md-файлов через os.walk.", exc)

    return files


def _make_chunk(file_path, relative_path, heading, lines, chunk_number):
    text = u"\n".join(lines).strip()
    if not text:
        return None
    file_name = os.path.basename(file_path)
    heading_text = heading or file_name
    return {
        "file_name": file_name,
        "relative_path": relative_path,
        "heading": heading_text,
        "text": text,
        "chunk_number": chunk_number
    }


def _split_markdown_into_chunks(file_path, content):
    chunks = []
    relative_path = _safe_relpath(file_path, DOCS_FOLDER)
    lines = _to_unicode(content).splitlines()

    current_heading = os.path.basename(file_path)
    current_lines = []
    chunk_number = 1

    for line in lines:
        match = HEADING_RE.match(line)
        if match:
            chunk = _make_chunk(file_path, relative_path, current_heading, current_lines, chunk_number)
            if chunk:
                chunks.append(chunk)
                chunk_number += 1
            current_heading = match.group(2).strip()
            current_lines = [line]
        else:
            current_lines.append(line)

    chunk = _make_chunk(file_path, relative_path, current_heading, current_lines, chunk_number)
    if chunk:
        chunks.append(chunk)

    return chunks


def get_docs_content():
    chunks = []
    errors = []
    files = _find_markdown_files()
    for file_path in files:
        content = _read_text_file(file_path, errors)
        if not content:
            continue
        try:
            chunks.extend(_split_markdown_into_chunks(file_path, content))
        except Exception as exc:
            log_error(u"Не удалось разбить md-файл на чанки: {}".format(file_path), exc)
            errors.append(u"Не удалось обработать файл: {}".format(_safe_relpath(file_path, DOCS_FOLDER)))

    _set_last_doc_status(len(files), len(chunks), errors)
    log_info(u"Документация загружена. Файлов: {}, чанков: {}".format(len(files), len(chunks)))
    return chunks


def _phrase_score(phrases, title_norm, text_norm):
    score = 0
    title_words = title_norm.split()
    text_words = text_norm.split()

    for phrase in phrases:
        phrase_words = phrase.split()
        if not phrase_words:
            continue

        weight = 18 + min(len(phrase_words), 6) * 6
        allow_ordered_match = len(phrase_words) >= 3
        if phrase in title_norm:
            score += weight * 3
        elif allow_ordered_match and _ordered_words_match(phrase_words, title_words):
            score += weight * 2

        if phrase in text_norm:
            score += weight * 2
        elif allow_ordered_match and _ordered_words_match(phrase_words, text_words):
            score += weight
    return score


def _word_score(tokens, title_norm, text_norm):
    score = 0
    title_terms = _target_terms(title_norm)
    text_terms = _target_terms(text_norm)
    matched_tokens = 0

    for token in tokens:
        forms = _token_forms(token)
        matched = False
        if forms.intersection(title_terms):
            score += 12
            matched = True
        if forms.intersection(text_terms):
            score += 4
            matched = True
        if matched:
            matched_tokens += 1

    if tokens:
        coverage = float(matched_tokens) / float(len(tokens))
        if matched_tokens >= 2 and coverage >= 0.5:
            score += int(coverage * 12)
    return score


def _score_chunk(query, chunk):
    phrases = _phrase_candidates(query)
    tokens = _meaningful_tokens(query)
    if not tokens and not phrases:
        return 0

    title_norm = _normalize_text(chunk.get("heading") or u"")
    text_norm = _normalize_text(chunk.get("text") or u"")

    score = _phrase_score(phrases, title_norm, text_norm)
    score += _word_score(tokens, title_norm, text_norm)

    return score


def search_docs(query, docs_chunks, config):
    if not docs_chunks:
        return []

    try:
        min_rel = int(config.get("min_relevance", 2))
    except Exception:
        min_rel = 2

    try:
        top_k = int(config.get("search_top_k", 5))
    except Exception:
        top_k = 5

    results = []
    for chunk in docs_chunks:
        try:
            score = _score_chunk(query, chunk)
            if score >= min_rel:
                item = dict(chunk)
                item["score"] = score
                results.append(item)
        except Exception as exc:
            log_error(u"Не удалось оценить релевантность чанка документации.", exc)

    results.sort(key=lambda x: (x.get("score", 0), -int(x.get("chunk_number", 0))), reverse=True)
    log_debug(u"Поиск по документации: найдено чанков {}, возвращено {}.".format(len(results), min(len(results), top_k)))
    return results[:top_k]
