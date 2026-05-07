# -*- coding: utf-8 -*-
"""
ENECA MEP Assistant — PyRevit Chat Bot (Final User-Optimized Version)
Интегрированы правки пользователя для совместимости с IronPython и сетевыми путями.
"""

import os
import re
import sys
import json
import io
import threading
import clr

# --- Revit / PyRevit imports ---
clr.AddReference("RevitAPI")
clr.AddReference("RevitAPIUI")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")
clr.AddReference("System.Windows.Forms")

import System
from System.Windows import Window, Application, Thickness, TextWrapping, HorizontalAlignment, VerticalAlignment, FontStyles
from System.Windows.Controls import (
    Grid, StackPanel, ScrollViewer, TextBox, Button, Label,
    Border, TextBlock, RowDefinition, ColumnDefinition, Orientation,
    ScrollBarVisibility
)
from System.Windows.Media import SolidColorBrush, Color, Geometry, Stretch
from System.Windows.Shapes import Path as WpfPath
from System.Windows import GridLength, GridUnitType, FontWeights
from System.Windows.Input import Key

# ─────────────────────────────────────────────
#  ОПРЕДЕЛЕНИЕ ПУТЕЙ (UNICODE + NETWORK)
# ─────────────────────────────────────────────

def get_script_dir():
    try:
        if sys.version_info[0] < 3 and hasattr(__file__, 'decode'):
            cur_file = __file__.decode(sys.getfilesystemencoding())
        else:
            cur_file = __file__
        return os.path.dirname(os.path.abspath(cur_file))
    except:
        import inspect
        return os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))

SCRIPT_DIR = get_script_dir()
DOCS_FOLDER = os.path.join(SCRIPT_DIR, "docs")
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
BAN_WORDS_FILE = os.path.join(SCRIPT_DIR, "ban_words.txt")

# ─────────────────────────────────────────────
#  ОПРЕДЕЛЕНИЕ ТЕМЫ И ЦВЕТОВ
# ─────────────────────────────────────────────
def hex_to_rgb(hex_str):
    hex_str = hex_str.lstrip('#')
    return Color.FromRgb(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))

is_dark_theme = False
try:
    if int(__revit__.Application.VersionNumber) >= 2024:
        from Autodesk.Revit.UI import UIThemeManager, UITheme
        if UIThemeManager.CurrentTheme == UITheme.Dark:
            is_dark_theme = True
except:
    pass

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

# ─────────────────────────────────────────────
#  ЗАГРУЗКА ДАННЫХ
# ─────────────────────────────────────────────

def load_config():
    defaults = {
        "api_key": "",
        "model": "gpt-4.1-mini",
        "base_url": "https://api.openai.com/v1",
        "system_prompt": u"Ты — BIM-ассистент ENECA. Отвечай на русском. Ссылайся на файлы. ЖЕСТКОЕ ПРАВИЛО: Запрещено изменять модель Revit, файлы на диске и выходить за пределы папок скрипта.",
        "search_top_k": 5,
        "min_relevance": 2
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with io.open(CONFIG_FILE, "r", encoding="utf-8") as f:
                content = f.read()
                defaults.update(json.loads(content))
        except: pass
    return defaults

def load_ban_words():
    words = []
    if os.path.exists(BAN_WORDS_FILE):
        content = None
        try:
            with io.open(BAN_WORDS_FILE, "r", encoding="utf-8") as f:
                content = f.read()
        except:
            try:
                with io.open(BAN_WORDS_FILE, "r", encoding="windows-1251") as f:
                    content = f.read()
            except: pass
        if content:
            for line in content.splitlines():
                w = line.strip().lower()
                if w and not w.startswith(u"#"):
                    words.append(w)
    return words

def get_docs_content():
    docs = {}
    if not os.path.exists(DOCS_FOLDER): return docs
    try:
        from System.IO import Directory, File, Path
        files = Directory.GetFiles(DOCS_FOLDER, "*.md")
        for fpath in files:
            try:
                fname = Path.GetFileName(fpath)
                content = File.ReadAllText(fpath, System.Text.Encoding.UTF8)
                docs[fname] = content
            except: pass
    except:
        for fname in os.listdir(DOCS_FOLDER):
            if fname.lower().endswith(".md"):
                try:
                    with io.open(os.path.join(DOCS_FOLDER, fname), "r", encoding="utf-8") as f:
                        docs[fname] = f.read()
                except: pass
    return docs

# ─────────────────────────────────────────────
#  API И ПОИСК
# ─────────────────────────────────────────────

def search_docs(query, docs_dict, config):
    tokens = re.findall(r'\w+', query.lower(), flags=re.UNICODE)
    if not tokens: return []
    results = []
    min_rel = int(config.get("min_relevance", 2))
    top_k = int(config.get("search_top_k", 5))
    for fname, content in docs_dict.items():
        chunks = re.split(r'\n(?=#)', content)
        for chunk in chunks:
            if not chunk.strip(): continue
            score = sum(chunk.lower().count(t) for t in tokens if len(t) > 2)
            if score >= min_rel:
                results.append((fname, chunk, score))
    results.sort(key=lambda x: x[2], reverse=True)
    return results[:top_k]

def call_api(messages, config):
    try:
        from System.Net import ServicePointManager, SecurityProtocolType
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12
    except:
        pass

    try:
        import urllib.request as urllib2
        from urllib.error import HTTPError
    except ImportError:
        import urllib2  # Fallback для IronPython
        from urllib2 import HTTPError
    
    api_key = (config.get("api_key") or "").strip()
    base_url = (config.get("base_url") or "https://api.openai.com/v1").rstrip("/")
    model = config.get("model") or "gpt-4.1-mini"
    
    # Исправление: если пользователь уже указал /chat/completions в base_url, не дублируем его
    if "/chat/completions" in base_url:
        url = base_url
    else:
        url = base_url + "/chat/completions"
        
    try:
        payload = {"model": model, "messages": messages, "temperature": 0.3}
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        
        req = urllib2.Request(url, data=data)
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        if api_key: req.add_header("Authorization", "Bearer " + api_key)
        
        response = urllib2.urlopen(req, timeout=60)
        res = json.loads(response.read().decode("utf-8"))
        response.close()
        
        if "choices" in res and len(res["choices"]) > 0:
            return res["choices"][0]["message"]["content"], None
        else:
            return None, u"Некорректный ответ от API"
    except HTTPError as e:
        err_msg = u"HTTP Error {}: {}".format(e.code, getattr(e, 'reason', ''))
        try:
            err_body = e.read().decode("utf-8")
            if err_body:
                err_msg += u"\nПодробности: " + err_body
        except:
            pass
        return None, err_msg
    except Exception as e:
        return None, repr(e)

# ─────────────────────────────────────────────
#  ПОЛУЧЕНИЕ КОНТЕКСТА ИЗ МОДЕЛИ REVIT
# ─────────────────────────────────────────────
def get_revit_context(query=u""):
    try:
        try:
            revit_app = __revit__
        except NameError:
            return u""
            
        uidoc = revit_app.ActiveUIDocument
        if not uidoc: return u""
        doc = uidoc.Document
        if not doc: return u""
        
        active_view = doc.ActiveView
        
        ctx = u"=== ТЕКУЩЕЕ СОСТОЯНИЕ МОДЕЛИ REVIT ===\n"
        ctx += u"Имя файла: {}\n".format(doc.Title)
        ctx += u"Активный вид: {} (ID: {})\n".format(active_view.Name, active_view.Id)
        ctx += u"Тип вида: {}\n".format(active_view.ViewType)
        
        from Autodesk.Revit.DB import ViewSchedule, StorageType, ElementId, BuiltInParameter, PlanViewPlane, ViewType, Category, FilteredWorksetCollector, WorksetKind, WorksetId, RevitLinkInstance
        from Autodesk.Revit.DB import ViewSchedule, StorageType, ElementId, BuiltInParameter, PlanViewPlane, ViewType, Category, FilteredWorksetCollector, WorksetKind
        
        # Стадии вида
        try:
            phase_param = active_view.get_Parameter(BuiltInParameter.VIEW_PHASE)
            if phase_param and phase_param.AsElementId() != ElementId.InvalidElementId:
                phase = doc.GetElement(phase_param.AsElementId())
                if phase: ctx += u"Стадия: {}\n".format(phase.Name)
            phase_filter_param = active_view.get_Parameter(BuiltInParameter.VIEW_PHASE_FILTER)
            if phase_filter_param and phase_filter_param.AsElementId() != ElementId.InvalidElementId:
                pf = doc.GetElement(phase_filter_param.AsElementId())
                if pf: ctx += u"Фильтр по стадиям: {}\n".format(pf.Name)
        except:
            pass
        
        # Настройки вида или спецификации
        sched_filters_info = []
        is_schedule = False
        try:
            if isinstance(active_view, ViewSchedule):
                is_schedule = True
                definition = active_view.Definition
                ctx += u"\n=== АНАЛИЗ АКТИВНОЙ СПЕЦИФИКАЦИИ ===\n"
                try:
                    sched_cat = Category.GetCategory(doc, definition.CategoryId)
                    if sched_cat:
                        ctx += u"Категория спецификации: {}\n".format(sched_cat.Name)
                except: pass
                
                ctx += u"\n-- Правила фильтрации (Фильтры) --\n"
                filters = []
                for i in range(definition.GetFilterCount()):
                    f = definition.GetFilter(i)
                    field_id = f.FieldId
                    for j in range(definition.GetFieldCount()):
                        if definition.GetField(j).FieldId == field_id:
                            field = definition.GetField(j)
                            f_val = u""
                            try:
                                if hasattr(f, 'IsStringValue') and f.IsStringValue: f_val = f.GetStringValue()
                                elif hasattr(f, 'IsIntegerValue') and f.IsIntegerValue: f_val = str(f.GetIntegerValue())
                                elif hasattr(f, 'IsDoubleValue') and f.IsDoubleValue: f_val = str(f.GetDoubleValue())
                                elif hasattr(f, 'IsElementIdValue') and f.IsElementIdValue:
                                    f_val_el = doc.GetElement(f.GetElementIdValue())
                                    f_val = f_val_el.Name if f_val_el else str(f.GetElementIdValue())
                            except: pass
                            f_type_str = str(f.FilterType)
                            f_type_ru = f_type_str
                            if "NotEqual" in f_type_str: f_type_ru = u"Не равно"
                            elif "Equal" in f_type_str: f_type_ru = u"Равно"
                            elif "GreaterThanOrEqual" in f_type_str: f_type_ru = u"Больше или равно"
                            elif "GreaterThan" in f_type_str: f_type_ru = u"Больше"
                            elif "LessThanOrEqual" in f_type_str: f_type_ru = u"Меньше или равно"
                            elif "LessThan" in f_type_str: f_type_ru = u"Меньше"
                            elif "NotContains" in f_type_str: f_type_ru = u"Не содержит"
                            elif "Contains" in f_type_str: f_type_ru = u"Содержит"
                            elif "NotBeginsWith" in f_type_str: f_type_ru = u"Не начинается с"
                            elif "BeginsWith" in f_type_str: f_type_ru = u"Начинается с"
                            elif "NotEndsWith" in f_type_str: f_type_ru = u"Не заканчивается на"
                            elif "EndsWith" in f_type_str: f_type_ru = u"Заканчивается на"
                            elif "IsBlank" in f_type_str or "HasNoValue" in f_type_str: f_type_ru = u"Пусто (Нет значения)"
                            elif "IsNotBlank" in f_type_str or "HasValue" in f_type_str: f_type_ru = u"Не пусто (Имеет значение)"
                            
                            filter_rule = u"{} '{}'".format(f_type_ru, f_val) if f_val else f_type_ru
                            filters.append(u"Поле '{}' -> {}".format(field.GetName(), filter_rule))
                            sched_filters_info.append({"name": field.GetName(), "param_id": field.ParameterId, "type": f_type_ru, "value": f_val})
                            break
                if filters:
                    ctx += u"\n".join(filters) + u"\n"
                else:
                    ctx += u"Нет активных фильтров.\n"
                    
                ctx += u"\n-- Дополнительные настройки --\n"
                fields = []
                for i in range(definition.GetFieldCount()):
                    fields.append(definition.GetField(i).GetName())
                ctx += u"Поля: {}\n".format(u", ".join(fields))
                    
                sortings = []
                for i in range(definition.GetSortGroupFieldCount()):
                    sg = definition.GetSortGroupField(i)
                    field_id = sg.FieldId
                    for j in range(definition.GetFieldCount()):
                        if definition.GetField(j).FieldId == field_id:
                            sortings.append(u"{} (По возрастанию: {})".format(definition.GetField(j).GetName(), sg.Ascending))
                if sortings:
                    ctx += u"Сортировка/Группирование: {}\n".format(u"; ".join(sortings))
                    
                if hasattr(definition, 'IsItemized'):
                    ctx += u"Для каждого экземпляра: {}\n".format(u"Да" if definition.IsItemized else u"Нет")
            else:
                ctx += u"\n-- Настройки вида --\n"
                if hasattr(active_view, 'Scale'):
                    ctx += u"Масштаб: 1:{}\n".format(active_view.Scale)
                if hasattr(active_view, 'DetailLevel'):
                    ctx += u"Уровень детализации: {}\n".format(active_view.DetailLevel)
                if hasattr(active_view, 'Discipline'):
                    ctx += u"Дисциплина: {}\n".format(active_view.Discipline)
                    
                if hasattr(active_view, 'ViewTemplateId') and active_view.ViewTemplateId != ElementId.InvalidElementId:
                    vt = doc.GetElement(active_view.ViewTemplateId)
                    if vt: ctx += u"Шаблон вида: {}\n".format(vt.Name)
                else:
                    ctx += u"Шаблон вида: <Нет>\n"
                    
                try:
                    if hasattr(active_view, 'GetViewRange'):
                        vr = active_view.GetViewRange()
                        top = vr.GetOffset(PlanViewPlane.TopClipPlane) * 304.8
                        cut = vr.GetOffset(PlanViewPlane.CutPlane) * 304.8
                        bot = vr.GetOffset(PlanViewPlane.BottomClipPlane) * 304.8
                        depth = vr.GetOffset(PlanViewPlane.ViewDepthPlane) * 304.8
                        ctx += u"Секущий диапазон (смещения): Верх={:.0f}мм, Секущая={:.0f}мм, Низ={:.0f}мм, Глубина={:.0f}мм\n".format(top, cut, bot, depth)
                except: pass
                    
                if hasattr(active_view, 'GetFilters'):
                    view_filters = active_view.GetFilters()
                    if view_filters and len(view_filters) > 0:
                        f_names = []
                        for f_id in view_filters:
                            f_el = doc.GetElement(f_id)
                            if f_el:
                                vis = u"Вкл"
                                try:
                                    if not active_view.GetFilterVisibility(f_id):
                                        vis = u"Выкл"
                                except: pass
                                f_names.append(u"{} ({})".format(f_el.Name, vis))
                        if f_names:
                            ctx += u"Примененные фильтры: {}\n".format(u"; ".join(f_names))
        except Exception as view_e:
            ctx += u"[Ошибка чтения свойств вида: {}]\n".format(view_e)
            
        # Поиск ID элементов в тексте запроса (выбор без выделения)
        mentioned_ids = []
        if query:
            num_str = re.sub(r'[^\d]', u' ', query)
            matches = set(w for w in num_str.split() if 5 <= len(w) <= 12)
            for match in matches:
                try:
                    try:
                        eid = ElementId(System.Int64.Parse(str(match)))
                    except Exception:
                        eid = ElementId(System.Int32.Parse(str(match)))
                    if doc.GetElement(eid):
                        mentioned_ids.append(eid)
                except Exception:
                    pass
                    
        # Объединяем выделенные элементы и найденные в тексте запроса
        combined_ids = []
        seen_ids = set()
        
        for eid in (mentioned_ids + list(uidoc.Selection.GetElementIds())):
            val = eid.ToString()
            if val not in seen_ids:
                seen_ids.add(val)
                combined_ids.append(eid)
                
        if combined_ids:
            ctx += u"\n-- Анализируемые элементы ({} шт.) --\n".format(len(combined_ids))
            for eid in combined_ids[:5]:
                el = doc.GetElement(eid)
                if not el: continue
                cat_name = el.Category.Name if getattr(el, 'Category', None) else u"Без категории"
                
                is_mentioned = any(m_id.ToString() == eid.ToString() for m_id in mentioned_ids)
                if is_mentioned:
                    ctx += u"ID: {} [ЗАПРОШЕН ПОЛЬЗОВАТЕЛЕМ], Имя: {}, Категория: {}\n".format(el.Id, el.Name, cat_name)
                else:
                    ctx += u"ID: {}, Имя: {}, Категория: {}\n".format(el.Id, el.Name, cat_name)
                
                # --- ДИАГНОСТИКА ВИДИМОСТИ ---
                try:
                    if not is_schedule:
                        ctx += u"   [Анализ видимости на текущем виде]:\n"
                        
                        hidden_reasons = []
                        
                        # 1. Локальное скрытие
                        if el.IsHidden(active_view):
                            hidden_reasons.append(u"Элемент скрыт локально для данного вида (индивидуальное скрытие или др.).")
                            
                        # 2. Категории
                        if el.Category:
                            try:
                                if active_view.GetCategoryHidden(el.Category.Id):
                                    hidden_reasons.append(u"Категория элемента '{}' выключена на данном виде.".format(el.Category.Name))
                            except: pass
                            
                        # 3. Фильтры вида
                        if hasattr(active_view, 'GetFilters'):
                            view_filters = active_view.GetFilters()
                            for f_id in view_filters:
                                try:
                                    if not active_view.GetFilterVisibility(f_id):
                                        f_el = doc.GetElement(f_id)
                                        if f_el and hasattr(f_el, 'GetElementFilter'):
                                            cat_ids = f_el.GetCategories()
                                            if el.Category and el.Category.Id in cat_ids:
                                                el_filter = f_el.GetElementFilter()
                                                if el_filter and el_filter.PassesFilter(doc, el.Id):
                                                    hidden_reasons.append(u"Элемент не проходит по фильтру '{}' (видимость фильтра отключена).".format(f_el.Name))
                                except Exception: pass
                                
                        # 4. Рабочие наборы
                        try:
                            ws_param = el.get_Parameter(BuiltInParameter.ELEM_PARTITION_PARAM)
                            if ws_param:
                                ws_id = WorksetId(ws_param.AsInteger())
                                if not active_view.IsWorksetVisible(ws_id):
                                    try:
                                        ws_name = doc.GetWorksetTable().GetWorkset(ws_id).Name
                                    except:
                                        ws_name = ws_param.AsValueString() or str(ws_param.AsInteger())
                                    hidden_reasons.append(u"Элемент находится в скрытом рабочем наборе '{}'.".format(ws_name))
                        except: pass
                        
                        # Проверка связи
                        if isinstance(el, RevitLinkInstance):
                            link_type = doc.GetElement(el.GetTypeId())
                            if hasattr(link_type, 'GetLinkedFileStatus'):
                                from Autodesk.Revit.DB import LinkedFileStatus
                                if link_type.GetLinkedFileStatus() != LinkedFileStatus.Loaded:
                                    hidden_reasons.append(u"Связанный файл НЕ ЗАГРУЖЕН (статус: {}).".format(link_type.GetLinkedFileStatus()))
                                    
                        if hidden_reasons:
                            for r in hidden_reasons:
                                ctx += u"      -> [!] {}\n".format(r)
                        else:
                            ctx += u"      -> [OK] Элемент был проверен (Локальное скрытие, Категории, Фильтры, Рабочие наборы) — скрывающих настроек не найдено.\n"
                            ctx += u"      -> [?] Проверьте, пожалуйста, границы видимости (Crop Region) на данном виде!\n"
                        
                        # 5. Текущий (секущий) диапазон
                        bb = el.get_BoundingBox(None)
                        if bb:
                            ctx += u"      -> [В последнюю очередь - Текущий диапазон] Фактические отметки Z элемента: от {:.0f}мм до {:.0f}мм\n".format(bb.Min.Z * 304.8, bb.Max.Z * 304.8)
                    else:
                        definition = active_view.Definition
                        if el.Category and definition.CategoryId != ElementId.InvalidElementId:
                            if el.Category.Id != definition.CategoryId:
                                ctx += u"   [!] ОШИБКА: Категория элемента не совпадает с категорией спецификации!\n"
                                
                        # Проверка фильтрами спецификации
                        if sched_filters_info:
                            ctx += u"   [Анализ фильтров спецификации для этого элемента]:\n"
                            for f_info in sched_filters_info:
                                try:
                                    found_param = False
                                    for p in el.Parameters:
                                        if p.Id == f_info["param_id"]:
                                            found_param = True
                                            val = u"<Пусто>"
                                            if p.HasValue:
                                                if p.StorageType == StorageType.String: 
                                                    val = p.AsString()
                                                    if not val: val = u"<Пусто>"
                                                else: 
                                                    val_str = p.AsValueString()
                                                    if val_str is None:
                                                        if p.StorageType == StorageType.Integer: val = str(p.AsInteger())
                                                        elif p.StorageType == StorageType.Double: val = str(p.AsDouble())
                                                        elif p.StorageType == StorageType.ElementId: val = str(p.AsElementId())
                                                    else:
                                                        val = val_str
                                            filter_rule = u"{} '{}'".format(f_info["type"], f_info["value"]) if f_info["value"] else f_info["type"]
                                            ctx += u"      -> Поле '{}': текущее значение = '{}' (Требуется: {})\n".format(
                                                f_info["name"], val, filter_rule
                                            )
                                            break
                                    if not found_param:
                                        ctx += u"      -> [!] Элемент не имеет параметра '{}', по которому фильтруется спецификация.\n".format(f_info["name"])
                                except: pass
                                
                    ws_param = el.get_Parameter(BuiltInParameter.ELEM_PARTITION_PARAM)
                    if ws_param and ws_param.AsValueString():
                        ctx += u"   Рабочий набор: {}\n".format(ws_param.AsValueString())
                    phase_c = el.get_Parameter(BuiltInParameter.PHASE_CREATED)
                    if phase_c and phase_c.AsValueString():
                        ctx += u"   Стадия возведения: {}\n".format(phase_c.AsValueString())
                    phase_d = el.get_Parameter(BuiltInParameter.PHASE_DEMOLISHED)
                    if phase_d and phase_d.HasValue and phase_d.AsElementId() != ElementId.InvalidElementId:
                        ctx += u"   Стадия сноса: {}\n".format(phase_d.AsValueString())
                except Exception: pass
                # -----------------------------
                
                params = []
                count = 0
                param_limit = 40 if is_mentioned else 10
                filter_param_ids = [f["param_id"] for f in sched_filters_info] if is_schedule else []
                
                for p in el.Parameters:
                    is_filter_param = is_schedule and p.Id in filter_param_ids
                    if count >= param_limit and not is_filter_param:
                        continue
                        
                    if p.HasValue:
                        val = None
                        if p.StorageType == StorageType.String:
                            val = p.AsString()
                        else:
                            val = p.AsValueString()
                            if val is None:
                                if p.StorageType == StorageType.Integer: val = str(p.AsInteger())
                                elif p.StorageType == StorageType.Double: val = str(p.AsDouble())
                                elif p.StorageType == StorageType.ElementId: val = str(p.AsElementId())
                        if val:
                            params.append(u"{}: {}".format(p.Definition.Name, val))
                            if not is_filter_param:
                                count += 1
                if params:
                    ctx += u"   Параметры: {}\n".format(u" | ".join(params))
            if len(combined_ids) > 5:
                ctx += u"   ... и еще {} элементов.\n".format(len(combined_ids) - 5)
        else:
            ctx += u"\nЭлементы в данный момент не выделены и ID в запросе не найдены.\n"
            
        return ctx
    except Exception as e:
        return u"[Ошибка получения контекста Revit: {}]\n".format(e)

# ─────────────────────────────────────────────
#  ИНТЕРФЕЙС
# ─────────────────────────────────────────────

class ChatWindow(Window):
    def __init__(self):
        Window.__init__(self)
        self.Title = "MEP Assistant"
        self.Width = 750
        self.Height = 600
        self.MinWidth = 450
        self.MinHeight = 350
        self.ResizeMode = System.Windows.ResizeMode.CanResizeWithGrip
        self.Background = SolidColorBrush(COLOR_BG)
        self.WindowStartupLocation = System.Windows.WindowStartupLocation.CenterScreen
        self.Topmost = True
        self.config = load_config()
        self.ban_words = load_ban_words()
        
        # Хранилище для индикатора размышлений
        self.current_thinking_bubble = None
        self.current_thinking_panel = None
        self.is_model_mode = False
        
        self._setup_ui()
        self._refresh_docs()
        
        user_name = u"коллега"
        try:
            user_name = __revit__.Application.Username
        except NameError:
            try:
                user_name = System.Environment.UserName
            except:
                pass
        self._add_bubble(u"Привет, {}! Я — MEP-ассистент. Задавай вопросы по документации ENECA в этой вкладке.".format(user_name), "bot", show_copy=False, is_model_mode=False)
        self._add_bubble(u"Привет, {}! Я — MEP-ассистент. Я могу проанализировать выделенные элементы и открытый вид. Задавай вопросы по текущей модели в этой вкладке.".format(user_name), "bot", show_copy=False, is_model_mode=True)

    def _refresh_docs(self):
        self.docs = get_docs_content()
        status = u"Бот готов. Найдено файлов: {}".format(len(self.docs))
        if not self.docs: status += u"\nОШИБКА: Файлы не найдены!\nПуть: {}".format(DOCS_FOLDER)
        self._add_system_msg(status, is_model_mode=False)

    def _get_active_ui(self, is_model_mode=None):
        if is_model_mode is None:
            is_model_mode = self.is_model_mode
        panel = self.chat_panel_model if is_model_mode else self.chat_panel_docs
        scroll = self.scroll_model if is_model_mode else self.scroll_docs
        return panel, scroll

    def _setup_ui(self):
        grid = Grid()
        grid.RowDefinitions.Add(RowDefinition()) # Header
        grid.RowDefinitions.Add(RowDefinition()) # Chat (TabControl)
        grid.RowDefinitions.Add(RowDefinition()) # Input
        grid.RowDefinitions[0].Height = GridLength(50)
        grid.RowDefinitions[1].Height = GridLength(1, GridUnitType.Star)
        grid.RowDefinitions[2].Height = GridLength(1, GridUnitType.Auto)

        header = Border(Background=SolidColorBrush(COLOR_PANEL), Padding=Thickness(15,0,15,0))
        header.Child = TextBlock(Text=u"MEP Assistant", Foreground=SolidColorBrush(COLOR_ACCENT), 
                                FontSize=16, FontWeight=FontWeights.Bold, VerticalAlignment=VerticalAlignment.Center)
        Grid.SetRow(header, 0)
        grid.Children.Add(header)

        chat_layout = Grid()
        chat_layout.RowDefinitions.Add(RowDefinition())
        chat_layout.RowDefinitions.Add(RowDefinition())
        chat_layout.RowDefinitions[0].Height = GridLength(1, GridUnitType.Auto)
        chat_layout.RowDefinitions[1].Height = GridLength(1, GridUnitType.Star)

        tabs_container = Border(Background=SolidColorBrush(COLOR_PANEL), CornerRadius=System.Windows.CornerRadius(20), Margin=Thickness(10, 10, 10, 5), Height=38)
        tabs_grid = Grid()
        tabs_grid.ColumnDefinitions.Add(ColumnDefinition())
        tabs_grid.ColumnDefinitions.Add(ColumnDefinition())

        self.tab_btn_docs = Border(Background=SolidColorBrush(COLOR_ACCENT), CornerRadius=System.Windows.CornerRadius(19, 0, 0, 19), Cursor=System.Windows.Input.Cursors.Hand)
        self.tab_txt_docs = TextBlock(Text=u"Документация", Foreground=SolidColorBrush(COLOR_BTN_TEXT), HorizontalAlignment=HorizontalAlignment.Center, VerticalAlignment=VerticalAlignment.Center, FontWeight=FontWeights.SemiBold)
        self.tab_btn_docs.Child = self.tab_txt_docs
        Grid.SetColumn(self.tab_btn_docs, 0)
        tabs_grid.Children.Add(self.tab_btn_docs)

        self.tab_btn_model = Border(Background=SolidColorBrush(Color.FromArgb(0,0,0,0)), CornerRadius=System.Windows.CornerRadius(0, 19, 19, 0), Cursor=System.Windows.Input.Cursors.Hand)
        self.tab_txt_model = TextBlock(Text=u"Модель", Foreground=SolidColorBrush(COLOR_SUBTEXT), HorizontalAlignment=HorizontalAlignment.Center, VerticalAlignment=VerticalAlignment.Center, FontWeight=FontWeights.SemiBold)
        self.tab_btn_model.Child = self.tab_txt_model
        Grid.SetColumn(self.tab_btn_model, 1)
        tabs_grid.Children.Add(self.tab_btn_model)
        
        tabs_container.Child = tabs_grid
        Grid.SetRow(tabs_container, 0)
        chat_layout.Children.Add(tabs_container)
        
        self.tab_btn_docs.MouseLeftButtonDown += self._on_tab_docs_click
        self.tab_btn_model.MouseLeftButtonDown += self._on_tab_model_click

        self.scroll_docs = ScrollViewer(VerticalScrollBarVisibility=ScrollBarVisibility.Auto, Padding=Thickness(10))
        self.chat_panel_docs = StackPanel()
        self.scroll_docs.Content = self.chat_panel_docs
        Grid.SetRow(self.scroll_docs, 1)
        chat_layout.Children.Add(self.scroll_docs)

        self.scroll_model = ScrollViewer(VerticalScrollBarVisibility=ScrollBarVisibility.Auto, Padding=Thickness(10), Visibility=System.Windows.Visibility.Collapsed)
        self.chat_panel_model = StackPanel()
        self.scroll_model.Content = self.chat_panel_model
        Grid.SetRow(self.scroll_model, 1)
        chat_layout.Children.Add(self.scroll_model)
        
        Grid.SetRow(chat_layout, 1)
        grid.Children.Add(chat_layout)

        input_wrap = Border(Background=SolidColorBrush(COLOR_PANEL))
        input_grid = Grid(Margin=Thickness(10))
        input_grid.ColumnDefinitions.Add(ColumnDefinition())
        input_grid.ColumnDefinitions.Add(ColumnDefinition())
        input_grid.ColumnDefinitions[0].Width = GridLength(1, GridUnitType.Star)
        input_grid.ColumnDefinitions[1].Width = GridLength(45)

        self.input_box = TextBox(Background=SolidColorBrush(COLOR_INPUT_BG), Foreground=SolidColorBrush(COLOR_TEXT),
                                 BorderBrush=SolidColorBrush(COLOR_BORDER), Padding=Thickness(8),
                                 FontSize=13, TextWrapping=TextWrapping.Wrap,
                                 AcceptsReturn=True, VerticalScrollBarVisibility=ScrollBarVisibility.Auto)
        self.input_box.MinHeight = 35
        self.input_box.MaxHeight = 150
        self.input_box.PreviewKeyDown += self._on_key_down
        Grid.SetColumn(self.input_box, 0)
        
        icon_path = WpfPath()
        icon_path.Data = Geometry.Parse("M2.01 21L23 12L2.01 3L2 10l15 2l-15 2z")
        icon_path.Fill = SolidColorBrush(COLOR_BTN_TEXT)
        icon_path.Width = 16
        icon_path.Height = 16
        icon_path.Stretch = Stretch.Uniform
        icon_path.Margin = Thickness(2, 0, 0, 0)
        
        self.btn = Button(Content=icon_path, Background=SolidColorBrush(COLOR_SEND_BTN), ToolTip=u"Отправить",
                     Margin=Thickness(5,0,0,0), Height=35, Width=40, VerticalAlignment=VerticalAlignment.Bottom)
        self.btn.Click += self._on_send
        Grid.SetColumn(self.btn, 1)

        input_grid.Children.Add(self.input_box)
        input_grid.Children.Add(self.btn)
        input_wrap.Child = input_grid
        Grid.SetRow(input_wrap, 2)
        grid.Children.Add(input_wrap)
        self.Content = grid

    def _on_tab_docs_click(self, sender, e):
        self.is_model_mode = False
        self.tab_btn_docs.Background = SolidColorBrush(COLOR_ACCENT)
        self.tab_txt_docs.Foreground = SolidColorBrush(COLOR_BTN_TEXT)
        self.tab_btn_model.Background = SolidColorBrush(Color.FromArgb(0,0,0,0))
        self.tab_txt_model.Foreground = SolidColorBrush(COLOR_SUBTEXT)
        self.scroll_docs.Visibility = System.Windows.Visibility.Visible
        self.scroll_model.Visibility = System.Windows.Visibility.Collapsed

    def _on_tab_model_click(self, sender, e):
        self.is_model_mode = True
        self.tab_btn_docs.Background = SolidColorBrush(Color.FromArgb(0,0,0,0))
        self.tab_txt_docs.Foreground = SolidColorBrush(COLOR_SUBTEXT)
        self.tab_btn_model.Background = SolidColorBrush(COLOR_ACCENT)
        self.tab_txt_model.Foreground = SolidColorBrush(COLOR_BTN_TEXT)
        self.scroll_docs.Visibility = System.Windows.Visibility.Collapsed
        self.scroll_model.Visibility = System.Windows.Visibility.Visible

    def _on_key_down(self, sender, e):
        if e.Key == Key.Return and not (System.Windows.Input.Keyboard.Modifiers & System.Windows.Input.ModifierKeys.Shift):
            self._on_send(None, None)
            e.Handled = True

    def _on_send(self, sender, e):
        query = self.input_box.Text.strip()
        if not query: return
        self.input_box.Text = ""
        
        is_model_mode = self.is_model_mode
        self._add_bubble(query, "user", is_model_mode=is_model_mode)
        
        query_u = query if isinstance(query, type(u"")) else (query.decode("utf-8", "ignore") if sys.version_info[0] < 3 else str(query))
        query_lower = query_u.lower()
        padded_query = u" " + re.sub(r'[^\w\s]', u' ', query_lower, flags=re.UNICODE) + u" "
        
        found_ban = []
        for w in self.ban_words:
            if re.search(r'[^\w\s]', w, flags=re.UNICODE):
                if w in query_lower:
                    found_ban.append(w)
            else:
                if (u" " + w + u" ") in padded_query:
                    found_ban.append(w)
                    
        if found_ban:
            user_name = u"Пользователь"
            try:
                user_name = __revit__.Application.Username
            except NameError:
                try:
                    user_name = System.Environment.UserName
                except:
                    pass
            warning_msg = u"{}, все я вызываю ментов! (бан-слова: {})".format(user_name, u", ".join(found_ban))
            self._add_bubble(warning_msg, "bot", is_warning=True, is_model_mode=is_model_mode)
            return
        self.btn.IsEnabled = False
        
        revit_context = get_revit_context(query) if is_model_mode else u""
        threading.Thread(target=self._process, args=(query, revit_context, is_model_mode)).start()

    def _process(self, query, revit_context, is_model_mode):
        try:
            self.Dispatcher.Invoke(System.Action(lambda: self._show_thinking(is_model_mode)))
            
            context = u""
            sources = []
            hits = []
            
            if not is_model_mode:
                self.docs = get_docs_content()
                hits = search_docs(query, self.docs, self.config)
                sources = list(set(h[0] for h in hits))
                context = u"\n\n".join([u"Источник: {}\n{}".format(h[0], h[1]) for h in hits])
            
            sys_prompt = self.config.get("system_prompt") or ""
            
            strict_rules = u"\n\n[ЖЕСТКОЕ ПРАВИЛО: Тебе категорически запрещено предлагать код или способы изменения модели Revit, вносить изменения в файлы на диске, а также выходить за пределы папок скрипта и просматривать сторонние файлы.]"
            if u"ЖЕСТКОЕ ПРАВИЛО" not in sys_prompt:
                sys_prompt += strict_rules
                
            if is_model_mode:
                sys_prompt += u"\n\nТы находишься в режиме анализа модели. Тебе передается [ТЕКУЩЕЕ СОСТОЯНИЕ МОДЕЛИ REVIT], которое содержит информацию об активном виде, выделенных элементах (с их параметрами) и настройках спецификаций. Анализируй эти данные и отвечай на вопрос пользователя только опираясь на них. Если причина проблемы или ответ на вопрос конкретны, отвечай максимально кратко и сжато, без лишней воды."
            else:
                sys_prompt += u"\n\nТы находишься в режиме поиска по базе знаний ENECA. Отвечай на вопросы, используя переданные выдержки из документов."
                
            messages = [{"role": "system", "content": sys_prompt}]
            
            prompt = u""
            if is_model_mode and revit_context:
                prompt += revit_context + u"\n\n"
                
            if not is_model_mode and context:
                prompt += u"Используй данные из документов ENECA:\n{}\n\nВопрос: {}".format(context, query)
            else:
                prompt += u"Вопрос: " + query
                
            messages.append({"role": "user", "content": prompt})
            
            ans, err = call_api(messages, self.config)
            
            self.Dispatcher.Invoke(System.Action(lambda: self._hide_thinking()))
            self.Dispatcher.Invoke(System.Action(lambda: self._finalize(ans, err, sources, not bool(hits) and not is_model_mode, is_model_mode)))
        except Exception as e:
            err_msg = repr(e)
            try:
                self.Dispatcher.Invoke(System.Action(lambda: self._hide_thinking()))
                self.Dispatcher.Invoke(System.Action(lambda: self._finalize(None, u"Системная ошибка: " + err_msg, [], False, is_model_mode)))
            except:
                pass

    def _show_thinking(self, is_model_mode):
        panel, scroll = self._get_active_ui(is_model_mode)
        border = Border(Margin=Thickness(5), Padding=Thickness(10), CornerRadius=System.Windows.CornerRadius(8), 
                        Background=SolidColorBrush(COLOR_THINK_BG), HorizontalAlignment=HorizontalAlignment.Left, MaxWidth=400)
        txt = TextBlock(Text=u"Анализирую данные и формулирую ответ...", Foreground=SolidColorBrush(COLOR_SUBTEXT), FontStyle=FontStyles.Italic, FontSize=12)
        border.Child = txt
        panel.Children.Add(border)
        scroll.ScrollToBottom()
        self.current_thinking_bubble = border
        self.current_thinking_panel = panel

    def _hide_thinking(self):
        if self.current_thinking_bubble and hasattr(self, 'current_thinking_panel') and self.current_thinking_panel:
            self.current_thinking_panel.Children.Remove(self.current_thinking_bubble)
            self.current_thinking_bubble = None
            self.current_thinking_panel = None

    def _finalize(self, ans, err, sources, is_external, is_model_mode):
        self.btn.IsEnabled = True
        if err: 
            if not isinstance(err, type(u"")):
                try: err = err.decode("utf-8", "ignore") if sys.version_info[0] < 3 else str(err)
                except: err = repr(err)
            self._add_bubble(u"Ошибка: " + err, "bot", is_warning=True, is_model_mode=is_model_mode)
        else: 
            self._add_bubble(ans if ans else u"(Пустой ответ)", "bot", sources=sources, is_external=is_external, is_model_mode=is_model_mode)

    def _add_bubble(self, text, role, sources=None, is_external=False, is_warning=False, show_copy=True, is_model_mode=None):
        panel, scroll = self._get_active_ui(is_model_mode)
        
        if not text: text = u""
        if not isinstance(text, type(u"")):
            try: text = text.decode("utf-8", "ignore") if sys.version_info[0] < 3 else str(text)
            except: text = repr(text)
            
        border = Border(Margin=Thickness(5), Padding=Thickness(12), CornerRadius=System.Windows.CornerRadius(10), MaxWidth=550)
        stack = StackPanel()
        stack.Children.Add(TextBlock(Text=text, TextWrapping=TextWrapping.Wrap, Foreground=SolidColorBrush(COLOR_TEXT), FontSize=13))
        if sources:
            stack.Children.Add(TextBlock(Text=u"📎 Файлы: " + u", ".join(sources), FontSize=10, 
                               Foreground=SolidColorBrush(COLOR_ACCENT2), Margin=Thickness(0,8,0,0)))
        if is_external and role == "bot":
            stack.Children.Add(TextBlock(Text=u"⚠ Ответ найден вне документации ENECA", FontSize=10, 
                               Foreground=SolidColorBrush(Color.FromRgb(255,180,0)), Margin=Thickness(0,5,0,0)))

        bg_color = COLOR_USER_BG if role == "user" else (COLOR_WARNING_BG if is_warning else COLOR_BOT_BG)

        if show_copy:
            copy_btn = Button(Content=u"📋 Копировать", Background=SolidColorBrush(bg_color), 
                              Foreground=SolidColorBrush(COLOR_SUBTEXT), BorderThickness=Thickness(0),
                              HorizontalAlignment=HorizontalAlignment.Right, Margin=Thickness(0, 8, 0, 0),
                              FontSize=10, Padding=Thickness(5, 2, 5, 2))
            def on_copy(s, e, t=text):
                if t:
                    try:
                        System.Windows.Clipboard.SetText(t)
                        s.Content = u"✔ Скопировано"
                        threading.Timer(2.0, lambda: s.Dispatcher.Invoke(System.Action(lambda: setattr(s, 'Content', u"📋 Копировать")))).start()
                    except: pass
            copy_btn.Click += on_copy
            stack.Children.Add(copy_btn)
            
        border.Background = SolidColorBrush(bg_color)
        border.HorizontalAlignment = HorizontalAlignment.Right if role == "user" else HorizontalAlignment.Left
        border.Child = stack
        panel.Children.Add(border)
        scroll.ScrollToBottom()

    def _add_system_msg(self, text, is_model_mode=False):
        panel, _ = self._get_active_ui(is_model_mode)
        t = TextBlock(Text=text, Foreground=SolidColorBrush(COLOR_SUBTEXT), FontSize=10, 
                      HorizontalAlignment=HorizontalAlignment.Center, Margin=Thickness(10), TextAlignment=System.Windows.TextAlignment.Center)
        panel.Children.Add(t)

if __name__ == "__main__":
    window = ChatWindow()
    window.ShowDialog()
