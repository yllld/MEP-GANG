# -*- coding: utf-8 -*-

import re

from core.logger import log_debug, log_error

try:
    import System
except Exception:
    System = None
    log_debug(u"Модуль System недоступен при импорте revit_context.")


MM_IN_FOOT = 304.8


def _safe_text(value):
    if value is None:
        return u""
    if isinstance(value, type(u"")):
        return value
    try:
        return unicode(value)
    except Exception:
        return str(value)


def _line(status, text):
    return u"   [{}] {}\n".format(status, text)


def _unavailable(reason):
    return _line(u"?", u"Проверка недоступна: {}".format(reason))


def _mm(value):
    try:
        return value * MM_IN_FOOT
    except Exception:
        return 0


def _point_mm_text(point):
    return u"X={:.0f} мм, Y={:.0f} мм, Z={:.0f} мм".format(_mm(point.X), _mm(point.Y), _mm(point.Z))


def _bbox_text(bb):
    return u"Min({}); Max({})".format(_point_mm_text(bb.Min), _point_mm_text(bb.Max))


def _is_valid_id(element_id, ElementId):
    try:
        return element_id and element_id != ElementId.InvalidElementId
    except Exception:
        return False


def _get_element_name(element):
    if not element:
        return u"<нет>"
    try:
        if hasattr(element, "Name") and element.Name:
            return element.Name
    except Exception as exc:
        log_error(u"Не удалось прочитать имя элемента.", exc)
    try:
        return _safe_text(element)
    except Exception:
        return u"<без имени>"


def _get_param_value(param, doc, StorageType):
    if not param:
        return u"<нет>"
    try:
        if not param.HasValue:
            return u"<пусто>"
        if param.StorageType == StorageType.String:
            value = param.AsString()
            return value if value else u"<пусто>"
        value_string = param.AsValueString()
        if value_string:
            return value_string
        if param.StorageType == StorageType.Integer:
            return _safe_text(param.AsInteger())
        if param.StorageType == StorageType.Double:
            return _safe_text(param.AsDouble())
        if param.StorageType == StorageType.ElementId:
            element_id = param.AsElementId()
            element = doc.GetElement(element_id)
            if element:
                return _get_element_name(element)
            return _safe_text(element_id)
    except Exception as exc:
        log_error(u"Не удалось прочитать значение параметра Revit.", exc)
    return u"<недоступно>"


def _id_text(element_id):
    try:
        return element_id.ToString()
    except Exception:
        return _safe_text(element_id)


def _same_id(left, right):
    try:
        return _id_text(left) == _id_text(right)
    except Exception:
        return False


def _is_empty_param_value(param, value):
    try:
        if not param or not param.HasValue:
            return True
    except Exception:
        return True
    if value is None:
        return True
    value_text = _safe_text(value).strip()
    return value_text in (u"", u"<пусто>", u"<нет>", u"<недоступно>")


def _normalize_compare_value(value):
    return _safe_text(value).strip().lower().replace(u"ё", u"е")


def _get_builtin_param(element, BuiltInParameter, param_name):
    try:
        builtin = getattr(BuiltInParameter, param_name)
        return element.get_Parameter(builtin)
    except Exception as exc:
        log_debug(u"BuiltInParameter недоступен или параметр не найден: {}".format(param_name))
        return None


def _get_phase_name_from_param(element, doc, BuiltInParameter, ElementId, param_name):
    try:
        param = _get_builtin_param(element, BuiltInParameter, param_name)
        if not param:
            return u"<нет параметра>"
        phase_id = param.AsElementId()
        if not _is_valid_id(phase_id, ElementId):
            return u"<нет>"
        phase = doc.GetElement(phase_id)
        return _get_element_name(phase)
    except Exception as exc:
        log_error(u"Не удалось прочитать стадию элемента: {}".format(param_name), exc)
        return u"<недоступно>"


def _get_active_view_phase_info(active_view, doc, BuiltInParameter, ElementId):
    lines = []
    phase_name = u"<нет>"
    phase_filter_name = u"<нет>"
    try:
        phase_param = active_view.get_Parameter(BuiltInParameter.VIEW_PHASE)
        if phase_param and _is_valid_id(phase_param.AsElementId(), ElementId):
            phase = doc.GetElement(phase_param.AsElementId())
            phase_name = _get_element_name(phase)
        lines.append(_line(u"OK", u"Стадия активного вида: {}".format(phase_name)))
    except Exception as exc:
        log_error(u"Не удалось прочитать стадию активного вида.", exc)
        lines.append(_unavailable(u"стадия активного вида не прочитана"))

    try:
        phase_filter_param = active_view.get_Parameter(BuiltInParameter.VIEW_PHASE_FILTER)
        if phase_filter_param and _is_valid_id(phase_filter_param.AsElementId(), ElementId):
            phase_filter = doc.GetElement(phase_filter_param.AsElementId())
            phase_filter_name = _get_element_name(phase_filter)
        lines.append(_line(u"OK", u"Фильтр стадий активного вида: {}".format(phase_filter_name)))
    except Exception as exc:
        log_error(u"Не удалось прочитать фильтр стадий активного вида.", exc)
        lines.append(_unavailable(u"фильтр стадий активного вида не прочитан"))

    return lines, phase_name, phase_filter_name


def _collect_view_info(active_view, doc, BuiltInParameter, ElementId, PlanViewPlane):
    lines = []
    lines.append(u"\n=== ДИАГНОСТИКА АКТИВНОГО ВИДА ===\n")
    lines.append(_line(u"OK", u"Вид: {} (ID: {})".format(active_view.Name, active_view.Id)))
    lines.append(_line(u"OK", u"Тип вида: {}".format(active_view.ViewType)))

    phase_lines, phase_name, phase_filter_name = _get_active_view_phase_info(active_view, doc, BuiltInParameter, ElementId)
    lines.extend(phase_lines)

    try:
        if hasattr(active_view, "ViewTemplateId") and _is_valid_id(active_view.ViewTemplateId, ElementId):
            template = doc.GetElement(active_view.ViewTemplateId)
            lines.append(_line(u"?", u"Шаблон вида: {}. Часть настроек может управляться шаблоном.".format(_get_element_name(template))))
        else:
            lines.append(_line(u"OK", u"Шаблон вида: <нет>"))
    except Exception as exc:
        log_error(u"Не удалось проверить шаблон активного вида.", exc)
        lines.append(_unavailable(u"шаблон вида не прочитан"))

    try:
        if hasattr(active_view, "Discipline"):
            lines.append(_line(u"OK", u"Discipline: {}".format(active_view.Discipline)))
        else:
            lines.append(_unavailable(u"discipline недоступна для этого вида"))
    except Exception as exc:
        log_error(u"Не удалось прочитать discipline активного вида.", exc)
        lines.append(_unavailable(u"discipline не прочитана"))

    try:
        if hasattr(active_view, "DetailLevel"):
            lines.append(_line(u"OK", u"Detail level: {}".format(active_view.DetailLevel)))
        else:
            lines.append(_unavailable(u"detail level недоступен для этого вида"))
    except Exception as exc:
        log_error(u"Не удалось прочитать detail level активного вида.", exc)
        lines.append(_unavailable(u"detail level не прочитан"))

    lines.extend(_diagnose_view_range(active_view, doc, None, PlanViewPlane, ElementId))
    lines.extend(_diagnose_crop_box(active_view, None))
    return lines, phase_name, phase_filter_name


def _get_view_range_plane_text(view_range, plane, doc, ElementId):
    try:
        offset = view_range.GetOffset(plane)
        level_text = u""
        try:
            level_id = view_range.GetLevelId(plane)
            if _is_valid_id(level_id, ElementId):
                level = doc.GetElement(level_id)
                if level and hasattr(level, "Elevation"):
                    absolute = (level.Elevation + offset) * MM_IN_FOOT
                    level_text = u", абсолютная отметка={:.0f} мм".format(absolute)
        except Exception:
            level_text = u""
        return u"{:.0f} мм{}".format(offset * MM_IN_FOOT, level_text)
    except Exception:
        return u"<недоступно>"


def _diagnose_view_range(active_view, doc, element_bb, PlanViewPlane, ElementId):
    lines = []
    try:
        if not hasattr(active_view, "GetViewRange"):
            return [_unavailable(u"view range доступен только для планов")]

        view_range = active_view.GetViewRange()
        top_text = _get_view_range_plane_text(view_range, PlanViewPlane.TopClipPlane, doc, ElementId)
        cut_text = _get_view_range_plane_text(view_range, PlanViewPlane.CutPlane, doc, ElementId)
        bottom_text = _get_view_range_plane_text(view_range, PlanViewPlane.BottomClipPlane, doc, ElementId)
        depth_text = _get_view_range_plane_text(view_range, PlanViewPlane.ViewDepthPlane, doc, ElementId)
        lines.append(_line(u"OK", u"View range: Верх={}, Секущая={}, Низ={}, Глубина={}".format(top_text, cut_text, bottom_text, depth_text)))

        if element_bb:
            lines.append(_line(u"?", u"Сравнение с view range ориентировочное: Z элемента от {:.0f} до {:.0f} мм.".format(_mm(element_bb.Min.Z), _mm(element_bb.Max.Z))))
    except Exception as exc:
        log_error(u"Не удалось проверить view range.", exc)
        lines.append(_unavailable(u"view range не прочитан"))
    return lines


def _diagnose_crop_box(active_view, element_bb):
    lines = []
    try:
        if not hasattr(active_view, "CropBoxActive"):
            return [_unavailable(u"crop box недоступен для этого вида")]

        if not active_view.CropBoxActive:
            return [_line(u"OK", u"Crop box / crop region: выключен")]

        crop = active_view.CropBox
        crop_visible = u"<недоступно>"
        try:
            crop_visible = _safe_text(active_view.CropBoxVisible)
        except Exception as exc:
            log_error(u"Не удалось прочитать видимость рамки crop box.", exc)

        if not crop:
            return [_line(u"?", u"Crop box / crop region включен, но границы CropBox недоступны")]

        crop_text = u"Crop box / crop region: включен, видимость рамки={}, Min({}), Max({})".format(
            crop_visible, _point_mm_text(crop.Min), _point_mm_text(crop.Max)
        )
        if not element_bb:
            lines.append(_line(u"?", crop_text + u". Bounding box элемента недоступен для сравнения."))
            return lines

        try:
            corners = _bbox_corners(element_bb)
            transformed = []
            transform = crop.Transform
            inverse = transform.Inverse if transform else None
            for point in corners:
                transformed.append(inverse.OfPoint(point) if inverse else point)

            min_x = min(p.X for p in transformed)
            max_x = max(p.X for p in transformed)
            min_y = min(p.Y for p in transformed)
            max_y = max(p.Y for p in transformed)
            overlaps = not (max_x < crop.Min.X or min_x > crop.Max.X or max_y < crop.Min.Y or min_y > crop.Max.Y)
            if overlaps:
                lines.append(_line(u"OK", crop_text + u". Bounding box элемента пересекает crop region по X/Y."))
            else:
                lines.append(_line(u"!", crop_text + u". Bounding box элемента вне crop region по X/Y."))
        except Exception as exc:
            log_error(u"Не удалось сравнить bounding box элемента с crop region.", exc)
            lines.append(_line(u"?", crop_text + u". Проверка пересечения с элементом недоступна."))
    except Exception as exc:
        log_error(u"Не удалось проверить crop box / crop region.", exc)
        lines.append(_unavailable(u"crop box / crop region не прочитан"))
    return lines


def _bbox_corners(bb):
    return [
        bb.Min,
        bb.Max,
        _make_xyz(bb.Min.X, bb.Min.Y, bb.Max.Z),
        _make_xyz(bb.Min.X, bb.Max.Y, bb.Min.Z),
        _make_xyz(bb.Max.X, bb.Min.Y, bb.Min.Z),
        _make_xyz(bb.Min.X, bb.Max.Y, bb.Max.Z),
        _make_xyz(bb.Max.X, bb.Min.Y, bb.Max.Z),
        _make_xyz(bb.Max.X, bb.Max.Y, bb.Min.Z)
    ]


def _make_xyz(x, y, z):
    try:
        from Autodesk.Revit.DB import XYZ
        return XYZ(x, y, z)
    except Exception as exc:
        log_error(u"Не удалось создать XYZ для проверки crop region.", exc)
        return None


def _id_in_collection(element_id, ids):
    try:
        element_id_text = element_id.ToString()
        for item in ids:
            if item.ToString() == element_id_text:
                return True
    except Exception:
        return False
    return False


def _diagnose_local_hide(element, active_view):
    try:
        if element.IsHidden(active_view):
            return [_line(u"!", u"Локальное скрытие: элемент скрыт на активном виде.")]
        return [_line(u"OK", u"Локальное скрытие: элемент не скрыт индивидуально на активном виде.")]
    except Exception as exc:
        log_error(u"Не удалось проверить локальное скрытие элемента.", exc)
        return [_unavailable(u"локальное скрытие элемента не проверено")]


def _diagnose_category(element, active_view):
    lines = []
    try:
        if not element.Category:
            return [_unavailable(u"у элемента нет категории")]
        if active_view.GetCategoryHidden(element.Category.Id):
            lines.append(_line(u"!", u"Категория: '{}' выключена на активном виде.".format(element.Category.Name)))
        else:
            lines.append(_line(u"OK", u"Категория: '{}' включена на активном виде.".format(element.Category.Name)))
    except Exception as exc:
        log_error(u"Не удалось проверить видимость категории элемента.", exc)
        lines.append(_unavailable(u"видимость категории не проверена"))
    return lines


def _diagnose_subcategory(element, doc, active_view, ElementId):
    lines = []
    try:
        graphics_style_id = getattr(element, "GraphicsStyleId", None)
        if not _is_valid_id(graphics_style_id, ElementId):
            return [_unavailable(u"подкатегория элемента не определена API")]

        graphics_style = doc.GetElement(graphics_style_id)
        if not graphics_style or not hasattr(graphics_style, "GraphicsStyleCategory"):
            return [_unavailable(u"graphics style элемента не найден")]

        subcategory = graphics_style.GraphicsStyleCategory
        if not subcategory:
            return [_unavailable(u"подкатегория graphics style не определена")]

        parent_name = u""
        try:
            if subcategory.Parent:
                parent_name = u" (родитель: {})".format(subcategory.Parent.Name)
        except Exception:
            parent_name = u""

        if active_view.GetCategoryHidden(subcategory.Id):
            lines.append(_line(u"!", u"Подкатегория: '{}'{} выключена на активном виде.".format(subcategory.Name, parent_name)))
        else:
            lines.append(_line(u"OK", u"Подкатегория: '{}'{} включена на активном виде.".format(subcategory.Name, parent_name)))
    except Exception as exc:
        log_error(u"Не удалось проверить видимость подкатегории элемента.", exc)
        lines.append(_unavailable(u"видимость подкатегории не проверена"))
    return lines


def _diagnose_filters(element, doc, active_view):
    lines = []
    try:
        if not hasattr(active_view, "GetFilters"):
            return [_unavailable(u"фильтры вида недоступны для этого типа вида")]

        filter_ids = active_view.GetFilters()
        if not filter_ids or len(filter_ids) == 0:
            return [_line(u"OK", u"Фильтры вида: фильтры не применены.")]

        matched_disabled = []
        matched_enabled = []
        unknown = []

        for filter_id in filter_ids:
            try:
                filter_element = doc.GetElement(filter_id)
                filter_name = _get_element_name(filter_element)
                filter_visibility = active_view.GetFilterVisibility(filter_id)
                passes = False
                can_check = False

                if filter_element and hasattr(filter_element, "GetElementFilter"):
                    try:
                        categories = filter_element.GetCategories()
                        if element.Category and not _id_in_collection(element.Category.Id, categories):
                            can_check = True
                            passes = False
                        else:
                            element_filter = filter_element.GetElementFilter()
                            if element_filter:
                                can_check = True
                                passes = element_filter.PassesFilter(doc, element.Id)
                    except Exception as exc:
                        log_error(u"Не удалось проверить применимость фильтра вида '{}' к элементу.".format(filter_name), exc)

                if can_check and passes and not filter_visibility:
                    matched_disabled.append(filter_name)
                elif can_check and passes and filter_visibility:
                    matched_enabled.append(filter_name)
                elif not can_check:
                    unknown.append(filter_name)
            except Exception as exc:
                log_error(u"Не удалось прочитать фильтр активного вида.", exc)

        if matched_disabled:
            lines.append(_line(u"!", u"Фильтры вида отключают видимость элемента: {}".format(u"; ".join(matched_disabled))))
        else:
            lines.append(_line(u"OK", u"Фильтры вида: отключающих видимость фильтров для элемента не найдено."))
        if matched_enabled:
            lines.append(_line(u"OK", u"Фильтры, которым соответствует элемент и видимость включена: {}".format(u"; ".join(matched_enabled))))
        if unknown:
            lines.append(_line(u"?", u"Проверка недоступна для фильтров: {}".format(u"; ".join(unknown))))
    except Exception as exc:
        log_error(u"Не удалось проверить фильтры вида.", exc)
        lines.append(_unavailable(u"фильтры вида не проверены"))
    return lines


def _diagnose_workset(element, doc, active_view, BuiltInParameter, WorksetId):
    try:
        if hasattr(doc, "IsWorkshared") and not doc.IsWorkshared:
            return [_line(u"OK", u"Рабочий набор: модель не является совместной.")]

        ws_param = element.get_Parameter(BuiltInParameter.ELEM_PARTITION_PARAM)
        if not ws_param:
            return [_unavailable(u"параметр рабочего набора отсутствует")]

        ws_id = WorksetId(ws_param.AsInteger())
        ws_name = ws_param.AsValueString() or _safe_text(ws_param.AsInteger())
        try:
            ws = doc.GetWorksetTable().GetWorkset(ws_id)
            if ws:
                ws_name = ws.Name
        except Exception as exc:
            log_error(u"Не удалось получить имя рабочего набора элемента.", exc)

        try:
            if active_view.IsWorksetVisible(ws_id):
                return [_line(u"OK", u"Рабочий набор '{}' видим на активном виде.".format(ws_name))]
            return [_line(u"!", u"Рабочий набор '{}' скрыт на активном виде.".format(ws_name))]
        except Exception as exc:
            log_error(u"Не удалось проверить видимость рабочего набора элемента.", exc)
            return [_line(u"?", u"Рабочий набор элемента: '{}'. Проверка видимости набора недоступна.".format(ws_name))]
    except Exception as exc:
        log_error(u"Не удалось проверить рабочий набор элемента.", exc)
        return [_unavailable(u"рабочий набор не проверен")]


def _diagnose_phases(element, doc, BuiltInParameter, ElementId, view_phase_name, view_phase_filter_name):
    lines = []
    created = _get_phase_name_from_param(element, doc, BuiltInParameter, ElementId, "PHASE_CREATED")
    demolished = _get_phase_name_from_param(element, doc, BuiltInParameter, ElementId, "PHASE_DEMOLISHED")
    lines.append(_line(u"OK", u"Стадия создания элемента: {}".format(created)))
    if demolished and demolished != u"<нет>":
        lines.append(_line(u"!", u"Стадия сноса элемента: {}. Сопоставьте со стадией и фильтром стадий вида.".format(demolished)))
    else:
        lines.append(_line(u"OK", u"Стадия сноса элемента: <нет>"))
    lines.append(_line(u"OK", u"Стадия вида / фильтр стадий: {} / {}".format(view_phase_name, view_phase_filter_name)))
    return lines


def _diagnose_element_bbox(element):
    try:
        bb = element.get_BoundingBox(None)
        if not bb:
            return None, [_unavailable(u"bounding box элемента недоступен")]
        return bb, [_line(u"OK", u"Bounding box элемента: {}".format(_bbox_text(bb)))]
    except Exception as exc:
        log_error(u"Не удалось прочитать bounding box элемента.", exc)
        return None, [_unavailable(u"bounding box элемента не прочитан")]


def _diagnose_design_option(element, doc, BuiltInParameter, ElementId):
    lines = []
    try:
        option = None
        if hasattr(element, "DesignOption"):
            try:
                option = element.DesignOption
            except Exception as exc:
                log_error(u"Не удалось прочитать Element.DesignOption.", exc)

        if not option:
            param = None
            for param_name in ("DESIGN_OPTION_ID", "ELEM_DESIGN_OPTION_ID"):
                param = _get_builtin_param(element, BuiltInParameter, param_name)
                if param:
                    break
            if param and _is_valid_id(param.AsElementId(), ElementId):
                option = doc.GetElement(param.AsElementId())

        if option:
            lines.append(_line(u"!", u"Вариант проектирования: элемент находится в варианте '{}'.".format(_get_element_name(option))))
        else:
            lines.append(_line(u"OK", u"Вариант проектирования: элемент не находится в варианте проектирования или вариант не задан."))
    except Exception as exc:
        log_error(u"Не удалось проверить вариант проектирования элемента.", exc)
        lines.append(_unavailable(u"design option не проверен"))
    return lines


def _diagnose_revit_link(element, doc, RevitLinkInstance):
    lines = []
    try:
        if not isinstance(element, RevitLinkInstance):
            return lines
        link_type = doc.GetElement(element.GetTypeId())
        if hasattr(link_type, "GetLinkedFileStatus"):
            from Autodesk.Revit.DB import LinkedFileStatus
            status = link_type.GetLinkedFileStatus()
            if status == LinkedFileStatus.Loaded:
                lines.append(_line(u"OK", u"Связанный файл загружен."))
            else:
                lines.append(_line(u"!", u"Связанный файл не загружен. Статус: {}".format(status)))
    except Exception as exc:
        log_error(u"Не удалось проверить статус связанного файла.", exc)
        lines.append(_unavailable(u"статус связанного файла не проверен"))
    return lines


def _get_schedule_field_by_field_id(definition, field_id):
    try:
        for index in range(definition.GetFieldCount()):
            field = definition.GetField(index)
            if _same_id(field.FieldId, field_id):
                return field
    except Exception as exc:
        log_error(u"Не удалось найти поле спецификации по FieldId.", exc)
    return None


def _schedule_filter_type_text(filter_type):
    filter_type_text = _safe_text(filter_type)
    if "NotEqual" in filter_type_text:
        return u"не равно"
    if "Equal" in filter_type_text:
        return u"равно"
    if "GreaterThanOrEqual" in filter_type_text:
        return u"больше или равно"
    if "GreaterThan" in filter_type_text:
        return u"больше"
    if "LessThanOrEqual" in filter_type_text:
        return u"меньше или равно"
    if "LessThan" in filter_type_text:
        return u"меньше"
    if "NotContains" in filter_type_text:
        return u"не содержит"
    if "Contains" in filter_type_text:
        return u"содержит"
    if "NotBeginsWith" in filter_type_text:
        return u"не начинается с"
    if "BeginsWith" in filter_type_text:
        return u"начинается с"
    if "NotEndsWith" in filter_type_text:
        return u"не заканчивается на"
    if "EndsWith" in filter_type_text:
        return u"заканчивается на"
    if "IsBlank" in filter_type_text or "HasNoValue" in filter_type_text:
        return u"пусто"
    if "IsNotBlank" in filter_type_text or "HasValue" in filter_type_text:
        return u"не пусто"
    return filter_type_text


def _get_schedule_filter_value(schedule_filter, doc):
    try:
        if hasattr(schedule_filter, "IsStringValue") and schedule_filter.IsStringValue:
            return schedule_filter.GetStringValue(), True
        if hasattr(schedule_filter, "IsIntegerValue") and schedule_filter.IsIntegerValue:
            return _safe_text(schedule_filter.GetIntegerValue()), True
        if hasattr(schedule_filter, "IsDoubleValue") and schedule_filter.IsDoubleValue:
            return _safe_text(schedule_filter.GetDoubleValue()), True
        if hasattr(schedule_filter, "IsElementIdValue") and schedule_filter.IsElementIdValue:
            element_id = schedule_filter.GetElementIdValue()
            element = doc.GetElement(element_id)
            if element:
                return _get_element_name(element), True
            return _safe_text(element_id), True
    except Exception as exc:
        log_error(u"Не удалось прочитать значение фильтра спецификации.", exc)
    return u"", False


def _collect_schedule_fields(definition):
    fields = []
    field_by_id = {}
    try:
        for index in range(definition.GetFieldCount()):
            field = definition.GetField(index)
            field_name = field.GetName()
            is_hidden = False
            hidden_available = False
            try:
                is_hidden = bool(field.IsHidden)
                hidden_available = True
            except Exception:
                hidden_available = False
            info = {
                "name": field_name,
                "field_id": field.FieldId,
                "param_id": field.ParameterId,
                "hidden": is_hidden,
                "hidden_available": hidden_available
            }
            fields.append(info)
            field_by_id[_id_text(field.FieldId)] = info
    except Exception as exc:
        log_error(u"Не удалось собрать поля спецификации.", exc)
    return fields, field_by_id


def _collect_schedule_filters(definition, doc, field_by_id):
    filters = []
    try:
        for index in range(definition.GetFilterCount()):
            schedule_filter = definition.GetFilter(index)
            field_info = field_by_id.get(_id_text(schedule_filter.FieldId))
            if not field_info:
                field = _get_schedule_field_by_field_id(definition, schedule_filter.FieldId)
                field_name = field.GetName() if field else u"<поле не найдено>"
                param_id = field.ParameterId if field else None
            else:
                field_name = field_info.get("name")
                param_id = field_info.get("param_id")
            value, has_value = _get_schedule_filter_value(schedule_filter, doc)
            filter_type_raw = _safe_text(schedule_filter.FilterType)
            filter_type_text = _schedule_filter_type_text(schedule_filter.FilterType)
            filters.append({
                "index": index + 1,
                "field_name": field_name,
                "param_id": param_id,
                "field_id": schedule_filter.FieldId,
                "type_raw": filter_type_raw,
                "type_text": filter_type_text,
                "value": value,
                "has_value": has_value
            })
    except Exception as exc:
        log_error(u"Не удалось собрать фильтры спецификации.", exc)
    return filters


def _collect_schedule_sorting(definition, field_by_id):
    sortings = []
    try:
        for index in range(definition.GetSortGroupFieldCount()):
            sort_field = definition.GetSortGroupField(index)
            field_info = field_by_id.get(_id_text(sort_field.FieldId))
            field_name = field_info.get("name") if field_info else u"<поле не найдено>"
            parts = [field_name, u"по возрастанию={}".format(_safe_text(sort_field.Ascending))]
            for attr_name, label in (
                ("ShowHeader", u"заголовок"),
                ("ShowFooter", u"итог"),
                ("ShowBlankLine", u"пустая строка")
            ):
                try:
                    if hasattr(sort_field, attr_name):
                        parts.append(u"{}={}".format(label, _safe_text(getattr(sort_field, attr_name))))
                except Exception as exc:
                    log_error(u"Не удалось прочитать настройку сортировки спецификации: {}".format(attr_name), exc)
            sortings.append(u"{}: {}".format(index + 1, u", ".join(parts)))
    except Exception as exc:
        log_error(u"Не удалось собрать сортировку/группирование спецификации.", exc)
    return sortings


def _schedule_definition_flag(definition, attr_name):
    try:
        if hasattr(definition, attr_name):
            return _safe_text(getattr(definition, attr_name))
    except Exception as exc:
        log_error(u"Не удалось прочитать настройку спецификации: {}".format(attr_name), exc)
    return u"<недоступно>"


def _collect_schedule_info(active_view, doc, api):
    ElementId = api["ElementId"]
    Category = api["Category"]

    lines = []
    data = {
        "category_id": None,
        "category_name": u"<нет>",
        "fields": [],
        "filters": []
    }

    lines.append(u"\n=== ДИАГНОСТИКА АКТИВНОЙ СПЕЦИФИКАЦИИ ===\n")
    lines.append(_line(u"OK", u"Имя спецификации: {}".format(active_view.Name)))

    try:
        definition = active_view.Definition
        data["definition"] = definition
    except Exception as exc:
        log_error(u"Не удалось получить Definition активной спецификации.", exc)
        lines.append(_unavailable(u"настройки спецификации не прочитаны"))
        return lines, data

    try:
        if _is_valid_id(definition.CategoryId, ElementId):
            category = Category.GetCategory(doc, definition.CategoryId)
            data["category_id"] = definition.CategoryId
            data["category_name"] = _get_element_name(category)
            lines.append(_line(u"OK", u"Категория спецификации: {}".format(data["category_name"])))
        else:
            lines.append(_line(u"?", u"Категория спецификации: <многокатегорийная или не задана>"))
    except Exception as exc:
        log_error(u"Не удалось прочитать категорию спецификации.", exc)
        lines.append(_unavailable(u"категория спецификации не прочитана"))

    fields, field_by_id = _collect_schedule_fields(definition)
    data["fields"] = fields
    field_names = []
    hidden_names = []
    hidden_unknown = False
    for field in fields:
        field_names.append(field.get("name"))
        if field.get("hidden_available") and field.get("hidden"):
            hidden_names.append(field.get("name"))
        if not field.get("hidden_available"):
            hidden_unknown = True
    if field_names:
        lines.append(_line(u"OK", u"Поля спецификации: {}".format(u", ".join(field_names))))
    else:
        lines.append(_line(u"?", u"Поля спецификации не прочитаны или отсутствуют."))
    if hidden_names:
        lines.append(_line(u"OK", u"Скрытые поля: {}".format(u", ".join(hidden_names))))
    elif hidden_unknown:
        lines.append(_unavailable(u"API не дал определить скрытые поля для части полей"))
    else:
        lines.append(_line(u"OK", u"Скрытые поля: не найдены."))

    filters = _collect_schedule_filters(definition, doc, field_by_id)
    data["filters"] = filters
    if filters:
        filter_texts = []
        for item in filters:
            rule = item.get("type_text")
            if item.get("has_value"):
                rule += u" '{}'".format(item.get("value"))
            filter_texts.append(u"{}: {} -> {}".format(item.get("index"), item.get("field_name"), rule))
        lines.append(_line(u"OK", u"Фильтры спецификации: {}".format(u"; ".join(filter_texts))))
    else:
        lines.append(_line(u"OK", u"Фильтры спецификации: нет активных фильтров."))

    sortings = _collect_schedule_sorting(definition, field_by_id)
    if sortings:
        lines.append(_line(u"OK", u"Сортировка/группирование: {}".format(u"; ".join(sortings))))
    else:
        lines.append(_line(u"OK", u"Сортировка/группирование: не задано или не прочитано."))

    lines.append(_line(u"OK", u"Для каждого экземпляра / IsItemized: {}".format(_schedule_definition_flag(definition, "IsItemized"))))
    grand_total = _schedule_definition_flag(definition, "ShowGrandTotal")
    grand_total_count = _schedule_definition_flag(definition, "ShowGrandTotalCount")
    grand_total_title = _schedule_definition_flag(definition, "ShowGrandTotalTitle")
    lines.append(_line(u"OK", u"Grand totals: ShowGrandTotal={}, ShowGrandTotalCount={}, ShowGrandTotalTitle={}".format(grand_total, grand_total_count, grand_total_title)))

    return lines, data


def _find_parameter_on_element_or_type(element, doc, param_id):
    try:
        if not param_id:
            return None, None, None
        for param in element.Parameters:
            if _same_id(param.Id, param_id):
                return param, u"экземпляра", element
        try:
            type_id = element.GetTypeId()
            type_element = doc.GetElement(type_id)
        except Exception:
            type_element = None
        if type_element:
            for param in type_element.Parameters:
                if _same_id(param.Id, param_id):
                    return param, u"типа", type_element
    except Exception as exc:
        log_error(u"Не удалось найти параметр элемента или типа для фильтра спецификации.", exc)
    return None, None, None


def _try_float(value):
    try:
        return float(_safe_text(value).replace(",", "."))
    except Exception:
        return None


def _evaluate_schedule_filter(filter_info, param, param_value):
    filter_type = filter_info.get("type_raw") or u""
    filter_type_norm = filter_type.lower()
    value = filter_info.get("value") or u""
    left = _normalize_compare_value(param_value)
    right = _normalize_compare_value(value)
    is_empty = _is_empty_param_value(param, param_value)

    try:
        if "IsBlank".lower() in filter_type_norm or "HasNoValue".lower() in filter_type_norm:
            return is_empty, u"значение пустое" if is_empty else u"значение не пустое"
        if "IsNotBlank".lower() in filter_type_norm or "HasValue".lower() in filter_type_norm:
            return not is_empty, u"значение не пустое" if not is_empty else u"значение пустое"
        if "NotContains".lower() in filter_type_norm:
            return right not in left, u"проверено как текст"
        if "Contains".lower() in filter_type_norm:
            return right in left, u"проверено как текст"
        if "NotBeginsWith".lower() in filter_type_norm:
            return not left.startswith(right), u"проверено как текст"
        if "BeginsWith".lower() in filter_type_norm:
            return left.startswith(right), u"проверено как текст"
        if "NotEndsWith".lower() in filter_type_norm:
            return not left.endswith(right), u"проверено как текст"
        if "EndsWith".lower() in filter_type_norm:
            return left.endswith(right), u"проверено как текст"
        if "GreaterThanOrEqual".lower() in filter_type_norm:
            left_num = _try_float(left)
            right_num = _try_float(right)
            if left_num is None or right_num is None:
                return None, u"числовое сравнение недоступно"
            return left_num >= right_num, u"числовое сравнение"
        if "GreaterThan".lower() in filter_type_norm:
            left_num = _try_float(left)
            right_num = _try_float(right)
            if left_num is None or right_num is None:
                return None, u"числовое сравнение недоступно"
            return left_num > right_num, u"числовое сравнение"
        if "LessThanOrEqual".lower() in filter_type_norm:
            left_num = _try_float(left)
            right_num = _try_float(right)
            if left_num is None or right_num is None:
                return None, u"числовое сравнение недоступно"
            return left_num <= right_num, u"числовое сравнение"
        if "LessThan".lower() in filter_type_norm:
            left_num = _try_float(left)
            right_num = _try_float(right)
            if left_num is None or right_num is None:
                return None, u"числовое сравнение недоступно"
            return left_num < right_num, u"числовое сравнение"
        if "NotEqual".lower() in filter_type_norm:
            return left != right, u"сравнение строкового представления"
        if "Equal".lower() in filter_type_norm:
            return left == right, u"сравнение строкового представления"
    except Exception as exc:
        log_error(u"Не удалось вычислить соответствие фильтру спецификации.", exc)
        return None, u"проверка фильтра недоступна"

    return None, u"тип фильтра не поддержан диагностикой"


def _diagnose_schedule_element(element, doc, active_view, is_mentioned, api, schedule_data):
    ElementId = api["ElementId"]
    StorageType = api["StorageType"]

    lines = []
    cat_name = element.Category.Name if getattr(element, "Category", None) else u"Без категории"
    mention_mark = u" [ЗАПРОШЕН ПОЛЬЗОВАТЕЛЕМ]" if is_mentioned else u""
    lines.append(u"\n-- Элемент ID: {}{} --\n".format(element.Id, mention_mark))
    lines.append(u"Имя: {}\n".format(_get_element_name(element)))
    lines.append(u"Категория элемента: {}\n".format(cat_name))
    lines.append(u"Диагностика попадания в спецификацию '{}':\n".format(active_view.Name))

    schedule_category_id = schedule_data.get("category_id")
    schedule_category_name = schedule_data.get("category_name")
    try:
        if schedule_category_id and element.Category:
            if _same_id(element.Category.Id, schedule_category_id):
                lines.append(_line(u"OK", u"Категория элемента совпадает с категорией спецификации: {}".format(schedule_category_name)))
            else:
                lines.append(_line(u"!", u"Категория элемента '{}' не совпадает с категорией спецификации '{}'.".format(cat_name, schedule_category_name)))
        elif not schedule_category_id:
            lines.append(_line(u"?", u"Категория спецификации не задана или многокатегорийная; прямое сравнение категории недоступно."))
        else:
            lines.append(_unavailable(u"категория элемента не определена"))
    except Exception as exc:
        log_error(u"Не удалось сравнить категорию элемента с категорией спецификации.", exc)
        lines.append(_unavailable(u"сравнение категории со спецификацией не выполнено"))

    filters = schedule_data.get("filters") or []
    if not filters:
        lines.append(_line(u"OK", u"Фильтры спецификации отсутствуют: элемент не исключается фильтрами."))
    else:
        failed_filters = []
        unknown_filters = []
        for filter_info in filters:
            field_name = filter_info.get("field_name") or u"<поле>"
            param_id = filter_info.get("param_id")
            rule = filter_info.get("type_text") or filter_info.get("type_raw")
            if filter_info.get("has_value"):
                rule += u" '{}'".format(filter_info.get("value"))

            if not _is_valid_id(param_id, ElementId):
                unknown_filters.append(field_name)
                lines.append(_line(u"?", u"Фильтр '{}': поле не связано с обычным параметром элемента (возможно расчетное/системное поле). Правило: {}.".format(field_name, rule)))
                continue

            param, param_scope, owner = _find_parameter_on_element_or_type(element, doc, param_id)

            if not param:
                failed_filters.append(field_name)
                lines.append(_line(u"!", u"Фильтр '{}': параметр '{}' не найден ни у экземпляра, ни у типа.".format(field_name, field_name)))
                continue

            param_value = _get_param_value(param, doc, StorageType)
            empty_text = u"пусто" if _is_empty_param_value(param, param_value) else u"не пусто"
            result, note = _evaluate_schedule_filter(filter_info, param, param_value)
            owner_name = _get_element_name(owner)
            if result is True:
                lines.append(_line(u"OK", u"Фильтр '{}': параметр {} ({}, владелец '{}') = '{}' [{}], правило: {}. Элемент проходит ({})".format(
                    field_name, field_name, param_scope, owner_name, param_value, empty_text, rule, note
                )))
            elif result is False:
                failed_filters.append(field_name)
                lines.append(_line(u"!", u"Фильтр '{}': параметр {} ({}, владелец '{}') = '{}' [{}], правило: {}. Элемент может быть исключен фильтром ({})".format(
                    field_name, field_name, param_scope, owner_name, param_value, empty_text, rule, note
                )))
            else:
                unknown_filters.append(field_name)
                lines.append(_line(u"?", u"Фильтр '{}': параметр {} ({}, владелец '{}') = '{}' [{}], правило: {}. {}".format(
                    field_name, field_name, param_scope, owner_name, param_value, empty_text, rule, note
                )))

        if failed_filters:
            lines.append(_line(u"!", u"Итог по фильтрам спецификации: элемент вероятно не попадает из-за фильтров: {}".format(u"; ".join(failed_filters))))
        elif unknown_filters:
            lines.append(_line(u"?", u"Итог по фильтрам спецификации: явных блокирующих фильтров не найдено, но часть проверок недоступна: {}".format(u"; ".join(unknown_filters))))
        else:
            lines.append(_line(u"OK", u"Итог по фильтрам спецификации: элемент проходит все прочитанные фильтры."))

    params = _collect_element_params(element, StorageType, 12 if is_mentioned else 8)
    if params:
        lines.append(u"   [OK] Ключевые параметры элемента: {}\n".format(u" | ".join(params)))
    return lines


def _collect_element_params(element, StorageType, limit):
    params = []
    try:
        count = 0
        for param in element.Parameters:
            if count >= limit:
                break
            try:
                if not param.HasValue:
                    continue
                value = None
                if param.StorageType == StorageType.String:
                    value = param.AsString()
                else:
                    value = param.AsValueString()
                    if value is None:
                        if param.StorageType == StorageType.Integer:
                            value = _safe_text(param.AsInteger())
                        elif param.StorageType == StorageType.Double:
                            value = _safe_text(param.AsDouble())
                        elif param.StorageType == StorageType.ElementId:
                            value = _safe_text(param.AsElementId())
                if value:
                    params.append(u"{}: {}".format(param.Definition.Name, value))
                    count += 1
            except Exception as exc:
                log_error(u"Не удалось прочитать параметр элемента.", exc)
    except Exception as exc:
        log_error(u"Не удалось получить список параметров элемента.", exc)
    return params


def _parse_mentioned_ids(query, doc, ElementId):
    mentioned_ids = []
    if not query:
        return mentioned_ids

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
            log_debug(u"ID из запроса пропущен: {}".format(match))
    return mentioned_ids


def _combined_element_ids(uidoc, mentioned_ids):
    combined = []
    seen = set()
    try:
        selection_ids = list(uidoc.Selection.GetElementIds())
    except Exception as exc:
        log_error(u"Не удалось получить выделенные элементы.", exc)
        selection_ids = []

    for eid in (mentioned_ids + selection_ids):
        try:
            key = eid.ToString()
            if key not in seen:
                seen.add(key)
                combined.append(eid)
        except Exception as exc:
            log_error(u"Не удалось обработать ElementId.", exc)
    return combined


def _diagnose_element(element, doc, active_view, is_mentioned, api, view_phase_name, view_phase_filter_name):
    BuiltInParameter = api["BuiltInParameter"]
    ElementId = api["ElementId"]
    PlanViewPlane = api["PlanViewPlane"]
    RevitLinkInstance = api["RevitLinkInstance"]
    StorageType = api["StorageType"]
    WorksetId = api["WorksetId"]

    lines = []
    cat_name = element.Category.Name if getattr(element, "Category", None) else u"Без категории"
    mention_mark = u" [ЗАПРОШЕН ПОЛЬЗОВАТЕЛЕМ]" if is_mentioned else u""
    lines.append(u"\n-- Элемент ID: {}{} --\n".format(element.Id, mention_mark))
    lines.append(u"Имя: {}\n".format(_get_element_name(element)))
    lines.append(u"Категория: {}\n".format(cat_name))
    lines.append(u"\nДиагностика видимости:\n")

    element_bb, bbox_lines = _diagnose_element_bbox(element)
    checks = []
    checks.extend(_diagnose_local_hide(element, active_view))
    checks.extend(_diagnose_category(element, active_view))
    checks.extend(_diagnose_subcategory(element, doc, active_view, ElementId))
    checks.extend(_diagnose_filters(element, doc, active_view))
    checks.extend(_diagnose_workset(element, doc, active_view, BuiltInParameter, WorksetId))
    checks.extend(_diagnose_phases(element, doc, BuiltInParameter, ElementId, view_phase_name, view_phase_filter_name))
    checks.extend(_diagnose_view_range(active_view, doc, element_bb, PlanViewPlane, ElementId))
    checks.extend(bbox_lines)
    checks.extend(_diagnose_crop_box(active_view, element_bb))
    checks.extend(_diagnose_design_option(element, doc, BuiltInParameter, ElementId))
    checks.extend(_diagnose_revit_link(element, doc, RevitLinkInstance))
    lines.extend(checks)

    params = _collect_element_params(element, StorageType, 40 if is_mentioned else 10)
    if params:
        lines.append(u"   [OK] Параметры: {}\n".format(u" | ".join(params)))

    return lines


def get_revit_context(query=u""):
    try:
        try:
            revit_app = __revit__
        except NameError:
            return u""

        uidoc = revit_app.ActiveUIDocument
        if not uidoc:
            return u""
        doc = uidoc.Document
        if not doc:
            return u""

        active_view = doc.ActiveView

        try:
            import clr
            clr.AddReference("RevitAPI")
        except Exception as exc:
            log_error(u"Не удалось подключить RevitAPI для сбора контекста.", exc)

        from Autodesk.Revit.DB import (
            BuiltInParameter, ElementId, PlanViewPlane, RevitLinkInstance,
            StorageType, WorksetId, ViewSchedule, Category
        )

        api = {
            "BuiltInParameter": BuiltInParameter,
            "ElementId": ElementId,
            "PlanViewPlane": PlanViewPlane,
            "RevitLinkInstance": RevitLinkInstance,
            "StorageType": StorageType,
            "WorksetId": WorksetId,
            "ViewSchedule": ViewSchedule,
            "Category": Category
        }

        ctx_parts = []
        ctx_parts.append(u"=== ТЕКУЩЕЕ СОСТОЯНИЕ МОДЕЛИ REVIT ===\n")
        ctx_parts.append(u"Имя файла: {}\n".format(doc.Title))

        is_schedule = isinstance(active_view, ViewSchedule)
        schedule_data = None
        if is_schedule:
            schedule_lines, schedule_data = _collect_schedule_info(active_view, doc, api)
            ctx_parts.extend(schedule_lines)
            view_phase_name = u"<не применяется для спецификации>"
            view_phase_filter_name = u"<не применяется для спецификации>"
        else:
            view_lines, view_phase_name, view_phase_filter_name = _collect_view_info(
                active_view, doc, BuiltInParameter, ElementId, PlanViewPlane
            )
            ctx_parts.extend(view_lines)

        mentioned_ids = _parse_mentioned_ids(query, doc, ElementId)
        combined_ids = _combined_element_ids(uidoc, mentioned_ids)

        if combined_ids:
            ctx_parts.append(u"\n=== ДИАГНОСТИКА ВЫДЕЛЕННЫХ / ЗАПРОШЕННЫХ ЭЛЕМЕНТОВ ({} шт.) ===\n".format(len(combined_ids)))
            mentioned_keys = set()
            for mentioned_id in mentioned_ids:
                try:
                    mentioned_keys.add(mentioned_id.ToString())
                except Exception as exc:
                    log_error(u"Не удалось обработать ID элемента из запроса.", exc)

            for eid in combined_ids[:5]:
                element = doc.GetElement(eid)
                if not element:
                    ctx_parts.append(u"\n-- Элемент ID: {} --\n".format(eid))
                    ctx_parts.append(_line(u"?", u"Проверка недоступна: элемент не найден в документе"))
                    continue
                is_mentioned = False
                try:
                    is_mentioned = eid.ToString() in mentioned_keys
                except Exception as exc:
                    log_error(u"Не удалось проверить, был ли элемент запрошен пользователем.", exc)
                    is_mentioned = False
                if is_schedule:
                    ctx_parts.extend(_diagnose_schedule_element(element, doc, active_view, is_mentioned, api, schedule_data or {}))
                else:
                    ctx_parts.extend(_diagnose_element(element, doc, active_view, is_mentioned, api, view_phase_name, view_phase_filter_name))

            if len(combined_ids) > 5:
                ctx_parts.append(u"   [?] Показаны первые 5 элементов, еще {} не включены в контекст.\n".format(len(combined_ids) - 5))
        else:
            ctx_parts.append(u"\n[?] Элементы не выделены и ID элементов в запросе не найдены.\n")

        return u"".join(ctx_parts)
    except Exception as exc:
        log_error(u"Ошибка получения контекста Revit.", exc)
        return u"[Не удалось получить контекст Revit. Подробности записаны в журнал.]\n"
