import json
import os
from urllib.parse import parse_qsl

from django import template
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from django.core.exceptions import FieldDoesNotExist
from django.db.models import Q
from django.forms import CheckboxInput
from django.forms import ModelChoiceField
from django.forms import ModelMultipleChoiceField
from django.forms import Select
from django.forms import SelectMultiple
from django.urls import reverse
from django.utils.encoding import smart_str
from django.utils.formats import get_format
from django.utils.safestring import mark_safe

from jet import VERSION
from jet.models import Bookmark
from jet.settings import get_setting
from jet.utils import get_admin_site
from jet.utils import get_menu_items
from jet.utils import get_model_instance_label
from jet.utils import get_model_queryset
from jet.utils import get_possible_language_codes


register = template.Library()
assignment_tag = (
    register.assignment_tag
    if hasattr(register, "assignment_tag")
    else register.simple_tag
)


@assignment_tag
def jet_get_date_format():
    return get_format("DATE_INPUT_FORMATS")[0]


@assignment_tag
def jet_get_time_format():
    return get_format("TIME_INPUT_FORMATS")[0]


@assignment_tag
def jet_get_datetime_format():
    return get_format("DATETIME_INPUT_FORMATS")[0]


@assignment_tag(takes_context=True)
def jet_get_menu(context):
    return get_menu_items(context)


@assignment_tag
def jet_get_bookmarks(user):
    if user is None:
        return None
    return Bookmark.objects.filter(user=user.pk)


@register.filter
def jet_is_checkbox(field):
    return field.field.widget.__class__.__name__ == CheckboxInput().__class__.__name__


@register.filter
def jet_select2_lookups(field):
    if hasattr(field, "field") and (
        isinstance(field.field, ModelChoiceField)
        or isinstance(field.field, ModelMultipleChoiceField)
    ):
        qs = field.field.queryset
        model = qs.model

        if getattr(model, "autocomplete_search_fields", None) and getattr(
            field.field, "autocomplete", True
        ):
            choices = []
            app_label = model._meta.app_label
            model_name = model._meta.object_name

            attrs = {
                "class": "ajax",
                "data-app-label": app_label,
                "data-model": model_name,
                "data-ajax--url": reverse("jet:model_lookup"),
            }

            initial_value = field.value()

            if hasattr(field, "field") and isinstance(
                field.field, ModelMultipleChoiceField
            ):
                if initial_value:
                    initial_objects = model.objects.filter(pk__in=initial_value)
                    choices.extend(
                        [
                            (
                                initial_object.pk,
                                get_model_instance_label(initial_object),
                            )
                            for initial_object in initial_objects
                        ]
                    )

                if isinstance(field.field.widget, RelatedFieldWidgetWrapper):
                    field.field.widget.widget = SelectMultiple(attrs)
                else:
                    field.field.widget = SelectMultiple(attrs)
                field.field.choices = choices
            elif hasattr(field, "field") and isinstance(field.field, ModelChoiceField):
                if initial_value:
                    try:
                        initial_object = model.objects.get(pk=initial_value)
                        attrs["data-object-id"] = initial_value
                        choices.append(
                            (
                                initial_object.pk,
                                get_model_instance_label(initial_object),
                            )
                        )
                    except model.DoesNotExist:
                        pass

                if isinstance(field.field.widget, RelatedFieldWidgetWrapper):
                    field.field.widget.widget = Select(attrs)
                else:
                    field.field.widget = Select(attrs)
                field.field.choices = choices

    return field


@assignment_tag(takes_context=True)
def jet_get_current_theme(context):
    if "request" in context and context["request"].user.is_authenticated:
        from jet.models import UserPreferences

        try:
            prefs = UserPreferences.objects.get(user=context["request"].user.pk)
            if prefs.theme:
                jet_themes = get_setting("JET_THEMES", [])
                if isinstance(jet_themes, list) and len(jet_themes) > 0:
                    for conf_theme in jet_themes:
                        if (
                            isinstance(conf_theme, dict)
                            and conf_theme.get("theme") == prefs.theme
                        ):
                            return prefs.theme
                return prefs.theme
        except UserPreferences.DoesNotExist:
            pass

    if "request" in context and "JET_THEME" in context["request"].COOKIES:
        theme = context["request"].COOKIES["JET_THEME"]
        jet_themes = get_setting("JET_THEMES", [])
        if isinstance(jet_themes, list) and len(jet_themes) > 0:
            for conf_theme in jet_themes:
                if isinstance(conf_theme, dict) and conf_theme.get("theme") == theme:
                    return theme
    return get_setting("JET_DEFAULT_THEME", "default")


@assignment_tag
def jet_get_themes():
    return get_setting("JET_THEMES", [])


@assignment_tag
def jet_get_current_version():
    return VERSION


@register.filter
def jet_append_version(url):
    if "?" in url:
        return f"{url}&v={VERSION}"
    else:
        return f"{url}?v={VERSION}"


@assignment_tag(takes_context=True)
def jet_get_side_menu_compact(context):
    if "request" in context and context["request"].user.is_authenticated:
        from jet.models import UserPreferences

        try:
            prefs = UserPreferences.objects.get(user=context["request"].user.pk)
            if prefs.side_menu_compact is not None:
                return prefs.side_menu_compact
        except UserPreferences.DoesNotExist:
            pass
    return get_setting("JET_SIDE_MENU_COMPACT", False)


@assignment_tag
def jet_change_form_sibling_links_enabled():
    return get_setting("JET_CHANGE_FORM_SIBLING_LINKS", True)


def _keyset_sibling(queryset, original, next):
    """
    Neighbour of ``original`` in ``queryset`` via a LIMIT 1 keyset query instead
    of loading every pk. Returns False when the ordering isn't plain local,
    non-nullable columns (expressions, relations, random, NULL-able fields whose
    NULL rows gt/lt can't reach), so the caller falls back.
    """
    opts = queryset.model._meta
    keys = []
    for item in queryset.query.order_by or opts.ordering:
        if not isinstance(item, str) or item == "?":
            return False
        name = item.lstrip("-")
        if name != "pk":
            try:
                field = opts.get_field(name)
            except FieldDoesNotExist:
                return False
            if field.is_relation or not field.concrete or field.null:
                return False
            name = "pk" if field.primary_key else name
        keys.append((name, item.startswith("-")))
    if "pk" not in (name for name, _ in keys):
        keys.append(("pk", False))

    values = queryset.filter(pk=original.pk).values_list(*(n for n, _ in keys)).first()
    if values is None:
        return None

    # (a > x) | (a == x & b > y) | ... with the direction flipped per desc / prev
    after = Q(pk__in=[])
    for i, (name, desc) in enumerate(keys):
        op = "gt" if desc != next else "lt"
        after |= Q(
            **{n: v for (n, _), v in zip(keys[:i], values[:i])},
            **{f"{name}__{op}": values[i]},
        )
    order = [("-" if desc == next else "") + name for name, desc in keys]
    return queryset.filter(after).order_by(*order).first()


def jet_sibling_object(context, next):
    original = context.get("original")

    if not original:
        return

    model = type(original)
    preserved_filters_plain = context.get("preserved_filters", "")
    preserved_filters = dict(parse_qsl(preserved_filters_plain))
    admin_site = get_admin_site(context)

    if admin_site is None:
        return

    request = context.get("request")
    queryset = get_model_queryset(
        admin_site, model, request, preserved_filters=preserved_filters
    )

    if queryset is None:
        return

    sibling_object = _keyset_sibling(queryset, original, next)

    if sibling_object is False:  # ordering keyset can't handle: scan all pks
        sibling_object = None
        object_pks = list(queryset.values_list("pk", flat=True))

        try:
            index = object_pks.index(original.pk)
            sibling_index = index + 1 if next else index - 1
            exists = sibling_index < len(object_pks) if next else sibling_index >= 0
            sibling_object = (
                queryset.get(pk=object_pks[sibling_index]) if exists else None
            )
        except ValueError:
            pass

    if sibling_object is None:
        return

    url = reverse(
        "%s:%s_%s_change"
        % (admin_site.name, model._meta.app_label, model._meta.model_name),
        args=(sibling_object.pk,),
    )

    if preserved_filters_plain != "":
        url += "?" + preserved_filters_plain

    return {"label": str(sibling_object), "url": url}


@assignment_tag(takes_context=True)
def jet_previous_object(context):
    return jet_sibling_object(context, False)


@assignment_tag(takes_context=True)
def jet_next_object(context):
    return jet_sibling_object(context, True)


@assignment_tag(takes_context=True)
def jet_popup_response_data(context):
    if context.get("popup_response_data"):
        return context["popup_response_data"]

    return json.dumps(
        {
            "action": context.get("action"),
            "value": context.get("value") or context.get("pk_value"),
            #'obj': smart_str(context.get('obj')),
            "obj": smart_str(context.get("obj")),  # Django 2&3+
            "new_value": context.get("new_value"),
        }
    )


@assignment_tag(takes_context=True)
def jet_delete_confirmation_context(context):
    if (
        context.get("deletable_objects") is None
        and context.get("deleted_objects") is None
    ):
        return ""
    return mark_safe('<div class="delete-confirmation-marker"></div>')


@assignment_tag
def jet_static_translation_urls():
    language_codes = get_possible_language_codes()

    urls = []
    url_templates = [
        "jet/js/i18n/jquery-ui/datepicker-__LANGUAGE_CODE__.js",
        "jet/js/i18n/jquery-ui-timepicker/jquery.ui.timepicker-__LANGUAGE_CODE__.js",
        "jet/js/i18n/select2/__LANGUAGE_CODE__.js",
    ]

    static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")

    for tpl in url_templates:
        for language_code in language_codes:
            url = tpl.replace("__LANGUAGE_CODE__", language_code)
            path = os.path.join(static_dir, url)

            if os.path.exists(path):
                urls.append(url)
                break

    return urls
