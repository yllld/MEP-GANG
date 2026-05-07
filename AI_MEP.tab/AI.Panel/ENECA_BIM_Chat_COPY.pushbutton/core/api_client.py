# -*- coding: utf-8 -*-

import json
import time

from core.logger import log_error, log_info, log_warning
from core.prompt_utils import to_unicode


RETRY_STATUS_CODES = set([429, 500, 502, 503, 504])


def _to_unicode(value):
    return to_unicode(value)


class ApiClient(object):
    def __init__(self, config):
        self.config = config or {}
        self.api_key = (self.config.get("api_key") or "").strip()
        self.base_url = (self.config.get("base_url") or "https://api.openai.com/v1").rstrip("/")
        self.model = self.config.get("model") or "gpt-4.1-mini"
        self.temperature = self._get_float_config("temperature", 0.3)
        self.timeout = self._get_float_config("timeout", 60)
        self.max_retries = self._get_int_config("max_retries", 0)
        if self.max_retries < 0:
            self.max_retries = 0

        self.urllib2 = None
        self.HTTPError = None
        self.URLError = None

    def _get_float_config(self, key, default_value):
        try:
            return float(self.config.get(key, default_value))
        except Exception as exc:
            log_error(u"Некорректное значение config.json для '{}'. Использую {}.".format(key, default_value), exc)
            return default_value

    def _get_int_config(self, key, default_value):
        try:
            return int(self.config.get(key, default_value))
        except Exception as exc:
            log_error(u"Некорректное значение config.json для '{}'. Использую {}.".format(key, default_value), exc)
            return default_value

    def _enable_tls12(self):
        try:
            from System.Net import ServicePointManager, SecurityProtocolType
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12
        except Exception as exc:
            log_error(u"Не удалось явно включить TLS 1.2 для API-запроса.", exc)

    def _load_http_modules(self):
        if self.urllib2 and self.HTTPError:
            return
        try:
            import urllib.request as urllib2
            from urllib.error import HTTPError, URLError
        except ImportError:
            import urllib2
            from urllib2 import HTTPError, URLError

        self.urllib2 = urllib2
        self.HTTPError = HTTPError
        self.URLError = URLError

    def _chat_url(self):
        if "/chat/completions" in self.base_url:
            return self.base_url
        return self.base_url + "/chat/completions"

    def _masked_api_key(self):
        if not self.api_key:
            return u"<empty>"
        if len(self.api_key) <= 8:
            return u"***"
        return self.api_key[:4] + u"..." + self.api_key[-4:]

    def _sanitize_for_log(self, value):
        text = _to_unicode(value)
        if self.api_key:
            text = text.replace(self.api_key, self._masked_api_key())
        return text

    def _build_payload(self, messages):
        return {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature
        }

    def _build_request(self, messages):
        payload = self._build_payload(messages)
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = self.urllib2.Request(self._chat_url(), data=data)
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        req.add_header("Authorization", "Bearer " + self.api_key)
        return req

    def _read_response_json(self, response):
        try:
            raw = response.read()
            text = _to_unicode(raw)
            return json.loads(text)
        finally:
            try:
                response.close()
            except Exception as exc:
                log_error(u"Не удалось закрыть HTTP-ответ API.", exc)

    def _read_http_error_body(self, error):
        try:
            body = error.read()
            return _to_unicode(body)
        except Exception as exc:
            log_error(u"Не удалось прочитать тело HTTP-ошибки API.", exc)
            return u""

    def _is_retryable_http_error(self, error):
        try:
            return int(error.code) in RETRY_STATUS_CODES
        except Exception:
            return False

    def _sleep_before_retry(self, attempt_index):
        delay = 1.0 + (0.5 * attempt_index)
        if delay > 3.0:
            delay = 3.0
        try:
            time.sleep(delay)
        except Exception as exc:
            log_error(u"Не удалось выполнить паузу перед повтором API-запроса.", exc)

    def _short_http_message(self, code):
        try:
            code = int(code)
        except Exception:
            code = 0

        if code == 429:
            return u"API временно ограничил количество запросов. Попробуйте повторить чуть позже."
        if code in (500, 502, 503, 504):
            return u"Сервис API временно недоступен. Попробуйте повторить чуть позже."
        if code == 401:
            return u"API отклонил ключ доступа. Проверьте ENECA_OPENAI_API_KEY или api_key в config.local.json."
        if code == 403:
            return u"Нет доступа к API или выбранной модели. Проверьте ключ, модель и настройки доступа."
        if code == 404:
            return u"API endpoint не найден. Проверьте base_url в настройках."
        return u"API вернул ошибку. Подробности записаны в журнал."

    def _log_http_error(self, error, body, attempt, total_attempts):
        code = getattr(error, "code", "")
        reason = self._sanitize_for_log(getattr(error, "reason", ""))
        safe_body = self._sanitize_for_log(body)
        message = (
            u"HTTP-ошибка API. Код: {}. Причина: {}. Попытка: {}/{}. URL: {}.\nТело ответа:\n{}"
            .format(code, reason, attempt, total_attempts, self._chat_url(), safe_body)
        )
        log_error(message, error)

    def _send_once(self, messages):
        req = self._build_request(messages)
        response = self.urllib2.urlopen(req, timeout=self.timeout)
        data = self._read_response_json(response)

        if "choices" in data and len(data["choices"]) > 0:
            choice = data["choices"][0]
            if "message" in choice and "content" in choice["message"]:
                return _to_unicode(choice["message"]["content"]), None

        log_error(u"API вернул некорректный ответ: {}".format(self._sanitize_for_log(data)))
        return None, u"API вернул некорректный ответ. Подробности записаны в журнал."

    def send_chat(self, messages):
        if not self.api_key:
            log_warning(u"API-запрос отменен: api_key пустой.")
            return None, u"Не задан API-ключ. Укажите ENECA_OPENAI_API_KEY или api_key в config.local.json."

        self._enable_tls12()
        self._load_http_modules()

        total_attempts = self.max_retries + 1
        last_error_message = None

        for attempt in range(1, total_attempts + 1):
            try:
                if attempt > 1:
                    log_info(u"Повтор API-запроса. Попытка {}/{}.".format(attempt, total_attempts))
                return self._send_once(messages)
            except self.HTTPError as error:
                body = self._read_http_error_body(error)
                self._log_http_error(error, body, attempt, total_attempts)
                last_error_message = self._short_http_message(getattr(error, "code", 0))

                if attempt < total_attempts and self._is_retryable_http_error(error):
                    self._sleep_before_retry(attempt)
                    continue
                return None, last_error_message
            except self.URLError as error:
                log_error(u"Сетевая ошибка API. Попытка {}/{}.".format(attempt, total_attempts), error)
                last_error_message = u"Не удалось подключиться к API. Проверьте интернет или base_url."
                if attempt < total_attempts:
                    self._sleep_before_retry(attempt)
                    continue
                return None, last_error_message
            except Exception as error:
                log_error(u"Ошибка при обращении к API. Попытка {}/{}.".format(attempt, total_attempts), error)
                last_error_message = u"Не удалось получить ответ от API. Подробности записаны в журнал."
                return None, last_error_message

        return None, last_error_message or u"Не удалось получить ответ от API. Подробности записаны в журнал."


def call_api(messages, config):
    client = ApiClient(config)
    return client.send_chat(messages)
