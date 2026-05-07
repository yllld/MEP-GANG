# -*- coding: utf-8 -*-

try:
    text_type = unicode
except NameError:
    text_type = str


MOJIBAKE_FRAGMENTS = (
    u"Ð", u"Ñ", u"Â",
    u"Рђ", u"Р‘", u"Р’", u"Р“", u"Р”", u"Р•", u"Р–", u"Р—", u"Р", u"Р™",
    u"Рљ", u"Р›", u"Рњ", u"Рќ", u"Рћ", u"Рџ", u"Р ", u"РЎ", u"Рў", u"РЈ",
    u"Р¤", u"РҐ", u"Р¦", u"Р§", u"РЁ", u"Р©", u"РЄ", u"Р«", u"Р¬", u"Р­",
    u"Р®", u"РЇ", u"Р°", u"Р±", u"Р²", u"Рі", u"Рґ", u"Рµ", u"Р¶", u"Р·",
    u"Рё", u"Р№", u"Рє", u"Р»", u"Рј", u"РЅ", u"Рѕ", u"Рї", u"СЂ", u"СЃ",
    u"С‚", u"Сѓ", u"С„", u"С…", u"С†", u"С‡", u"С€", u"С‰", u"СЊ", u"С‹",
    u"СЌ", u"СЋ", u"СЏ"
)


def _count_cyrillic(text):
    count = 0
    for ch in text:
        code = ord(ch)
        if 0x0400 <= code <= 0x04FF:
            count += 1
    return count


def _mojibake_score(text):
    if not text:
        return 0
    score = 0
    for fragment in MOJIBAKE_FRAGMENTS:
        score += text.count(fragment) * 4
    score += text.count(u"\ufffd") * 20
    score -= _count_cyrillic(text)
    return score


def repair_mojibake(text):
    if not isinstance(text, text_type):
        return text

    original_score = _mojibake_score(text)
    if original_score <= 0:
        return text

    best_text = text
    best_score = original_score

    for encoding in ("cp1252", "latin-1", "windows-1251"):
        try:
            candidate = text.encode(encoding).decode("utf-8")
        except Exception:
            continue

        candidate_score = _mojibake_score(candidate)
        if candidate_score < best_score and _count_cyrillic(candidate) > 0:
            best_text = candidate
            best_score = candidate_score

    return best_text


def to_unicode(value):
    if value is None:
        return u""
    if isinstance(value, text_type):
        return repair_mojibake(value)
    try:
        return repair_mojibake(value.decode("utf-8", "ignore"))
    except Exception:
        try:
            return repair_mojibake(text_type(value))
        except Exception:
            return repr(value)


def safe_truncate(text, max_chars, keep_tail=False):
    text = to_unicode(text)
    try:
        max_chars = int(max_chars)
    except Exception:
        max_chars = 0

    if max_chars <= 0 or len(text) <= max_chars:
        return text

    marker = u"\n...[текст обрезан]"
    if max_chars <= len(marker):
        return text[:max_chars]

    cut_len = max_chars - len(marker)
    if keep_tail:
        return marker + text[-cut_len:]
    return text[:cut_len] + marker


def format_doc_source(hit):
    hit = hit or {}
    file_name = hit.get("file_name") or hit.get("relative_path") or u""
    heading = hit.get("heading") or u"Без раздела"
    return u"Файл: {}, раздел: {}".format(to_unicode(file_name), to_unicode(heading))


def build_doc_context_and_sources(hits):
    context_parts = []
    sources = []
    seen_sources = set()

    for hit in hits or []:
        file_name = hit.get("file_name") or hit.get("relative_path") or u""
        relative_path = hit.get("relative_path") or file_name
        heading = hit.get("heading") or u"Без раздела"
        source = format_doc_source(hit)

        if source not in seen_sources:
            sources.append(source)
            seen_sources.add(source)

        context_parts.append(
            u"Источник: {}\nРаздел: {}\n{}".format(
                to_unicode(relative_path),
                to_unicode(heading),
                to_unicode(hit.get("text") or u"")
            )
        )

    return u"\n\n".join(context_parts), sources
