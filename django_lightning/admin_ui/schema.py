"""Turn what the stock admin views compute into JSON for the interface.

Nothing here decides behaviour. The ``ModelAdmin`` views have already applied
permissions, built the changelist, the forms and the inline formsets; these
functions read the result (the context a template would have received) and
describe it.

Strings Django marked as safe HTML (the output of ``format_html`` in a
``list_display`` method, a read-only field, help text) are sent as
``{"html": ...}`` and inserted as markup, exactly as the stock templates do.
Everything else is sent as plain text and can never be parsed as HTML.
"""

from __future__ import annotations

import datetime
import decimal
import uuid
from collections.abc import Iterable
from typing import Any

from django import forms
from django.contrib.admin import helpers, widgets
from django.contrib.admin.models import LogEntry
from django.contrib.admin.templatetags.admin_list import date_hierarchy, result_headers
from django.contrib.admin.templatetags.admin_modify import submit_row
from django.contrib.admin.templatetags.admin_urls import add_preserved_filters
from django.contrib.admin.utils import (
    display_for_field,
    display_for_value,
    get_fields_from_path,
    lookup_field,
    quote,
)
from django.contrib.auth.forms import ReadOnlyPasswordHashWidget
from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX, identify_hasher
from django.core.exceptions import NON_FIELD_ERRORS, FieldDoesNotExist, ObjectDoesNotExist
from django.db import models
from django.db.models.constants import LOOKUP_SEP
from django.forms.boundfield import BoundField
from django.forms.widgets import Input
from django.template import Context
from django.urls import NoReverseMatch, reverse
from django.utils import formats, timezone
from django.utils.functional import Promise
from django.utils.safestring import SafeData
from django.utils.text import capfirst
from django.utils.translation import gettext as _

from django_lightning.conf import get_setting

# HTML attributes of a widget the interface understands.
_ATTRS = (
    "maxlength",
    "minlength",
    "min",
    "max",
    "step",
    "placeholder",
    "rows",
    "autocomplete",
    "inputmode",
    "pattern",
    "readonly",
)


def text(value: Any) -> Any:
    """A display value: ``{"html": ...}`` for safe markup, else a plain string."""
    if value is None:
        return ""
    if isinstance(value, SafeData):
        return {"html": str(value)}
    return str(value)


def plain(value: Any) -> Any:
    """A form value as JSON: strings, numbers, booleans, lists and None."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Promise):
        return str(value)
    if isinstance(value, datetime.datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return value.replace(microsecond=0).isoformat(sep=" ")
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, datetime.time):
        return value.replace(microsecond=0).isoformat()
    if isinstance(value, (decimal.Decimal, uuid.UUID)):
        return str(value)
    if isinstance(value, models.Model):
        return plain(value.pk)
    if isinstance(value, (list, tuple, set, frozenset, models.QuerySet)):
        return [plain(item) for item in value]
    return str(value)


# --------------------------------------------------------------------------- #
# Navigation
# --------------------------------------------------------------------------- #
def app_list(la: Any, request: Any, apps: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """The apps and models the user may see (``AdminSite.get_app_list``)."""
    out = []
    for app in apps:
        entries = []
        for entry in app["models"]:
            model = entry["model"]
            model_admin = la.admin_site._registry.get(model)
            # A ModelAdmin for a single record opens it directly: no list, no add.
            single = getattr(model_admin, "lightning_singleton_pk", None)
            if single is not None and not la.is_classic(model_admin):
                entry = {
                    **entry,
                    "admin_url": _reverse(
                        la,
                        f"{model._meta.app_label}_{model._meta.model_name}_change",
                        quote(single),
                    ),
                    "add_url": None,
                }
            entries.append(
                {
                    "single": single is not None,
                    "name": str(entry["name"]),
                    "singular": str(capfirst(model._meta.verbose_name)),
                    "object_name": entry["object_name"],
                    "model_name": model._meta.model_name,
                    "app_label": model._meta.app_label,
                    "perms": entry["perms"],
                    "url": entry.get("admin_url"),
                    "add_url": entry.get("add_url"),
                    "view_only": entry.get("view_only", False),
                    "classic": model_admin is None or la.is_classic(model_admin),
                    "searchable": bool(getattr(model_admin, "search_fields", None)),
                    "user_password": hasattr(model_admin, "user_change_password"),
                }
            )
        out.append(
            {
                "name": str(app["name"]),
                "app_label": app["app_label"],
                "url": app["app_url"],
                "models": entries,
            }
        )
    return out


def log_entries(entries: Iterable[LogEntry]) -> list[dict[str, Any]]:
    out = []
    for entry in entries:
        try:
            url = entry.get_admin_url() if not entry.is_deletion() else None
        except NoReverseMatch:
            url = None
        content_type = entry.content_type
        out.append(
            {
                "time": entry.action_time.isoformat(),
                "time_display": formats.date_format(
                    timezone.localtime(entry.action_time), "DATETIME_FORMAT"
                ),
                "user": entry.user.get_username(),
                "action": {1: "add", 2: "change", 3: "delete"}.get(entry.action_flag, "change"),
                "object": entry.object_repr,
                "model": str(capfirst(content_type.name)) if content_type else "",
                "message": entry.get_change_message(),
                "url": url,
            }
        )
    return out


# --------------------------------------------------------------------------- #
# Form fields
# --------------------------------------------------------------------------- #
def _choices(field: forms.Field) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for value, label in field.choices:  # type: ignore[attr-defined]
        if isinstance(label, (list, tuple)):
            out.extend(
                {"value": _choice_value(v), "label": str(text_), "group": str(value)}
                for v, text_ in label
            )
        else:
            out.append({"value": _choice_value(value), "label": str(label)})
    return out


def _choice_value(value: Any) -> str:
    # ModelChoiceIteratorValue and friends: the submitted form of a choice.
    value = getattr(value, "value", value)
    return "" if value is None else str(value)


def _model_choices(field: Any, selected: list[str]) -> dict[str, Any]:
    """Choices of a model-backed field, bounded.

    The stock admin renders one ``<option>`` per row of the related table. Past
    ``ADMIN_MAX_CHOICES`` rows this sends only the selected ones and the
    interface looks the rest up on demand.
    """
    limit = int(get_setting("ADMIN_MAX_CHOICES"))
    key = field.to_field_name or "pk"
    rows = list(field.queryset.all()[: limit + 1])
    if len(rows) <= limit:
        options = [
            {"value": str(field.prepare_value(obj)), "label": str(field.label_from_instance(obj))}
            for obj in rows
        ]
        return {"choices": options, "complete": True}
    return {"choices": _labels(field, key, selected), "complete": False}


def _labels(field: Any, key: str, selected: list[str]) -> list[dict[str, Any]]:
    if not selected:
        return []
    try:
        rows = list(field.queryset.filter(**{f"{key}__in": selected}))
    except (ValueError, TypeError):
        return [{"value": value, "label": value} for value in selected]
    return [
        {"value": str(field.prepare_value(obj)), "label": str(field.label_from_instance(obj))}
        for obj in rows
    ]


def _related(la: Any, request: Any, model: Any, to_field: str | None = None) -> dict[str, Any]:
    """What the interface may do with the model a relation points at."""
    opts = model._meta
    model_admin = la.admin_site._registry.get(model)
    info: dict[str, Any] = {
        "app_label": opts.app_label,
        "model_name": opts.model_name,
        "name": str(capfirst(opts.verbose_name)),
        "registered": False,
        "to_field": to_field,
    }
    if model_admin is not None and not la.is_classic(model_admin):
        info["registered"] = True
        info["can_view"] = model_admin.has_view_or_change_permission(request)
        info["can_add"] = model_admin.has_add_permission(request)
    return info


def _help(bf: BoundField) -> str:
    """Help text, without the stock admin's hint about its own multi-select box."""
    if not bf.help_text:
        return ""
    hint = _("Hold down “Control”, or “Command” on a Mac, to select more than one.")
    return str(bf.help_text).replace(str(hint), "").strip()


def _selected(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, (list, tuple, set, frozenset)):
        return [str(plain(item)) for item in value if item not in (None, "")]
    return [str(plain(value))]


def field(bf: BoundField, la: Any, request: Any) -> dict[str, Any]:
    """Describe one editable form field."""
    form_field: Any = bf.field
    widget = form_field.widget
    if isinstance(widget, widgets.RelatedFieldWidgetWrapper):
        widget = widget.widget
    value = bf.value()
    out: dict[str, Any] = {
        "name": bf.html_name,
        "label": str(bf.label),
        "help": _help(bf),
        "required": bool(form_field.required),
        "disabled": bool(form_field.disabled),
        "errors": [str(error) for error in bf.errors],
        "attrs": {k: v for k, v in widget.attrs.items() if k in _ATTRS},
    }

    is_model_field = isinstance(form_field, forms.ModelChoiceField)
    multiple = isinstance(form_field, forms.ModelMultipleChoiceField) or isinstance(
        widget, forms.SelectMultiple
    )

    if isinstance(widget, ReadOnlyPasswordHashWidget):
        # Algorithm and masked digest, as the stock admin shows them. The hash
        # itself is never sent.
        summary, note = _password_summary(value)
        context = widget.get_context(bf.html_name, value, {})
        out.update(
            widget="password-hash",
            summary=summary,
            note=note,
            button=str(context.get("button_label") or _("Change password")),
            value=None,
        )
    elif widget.is_hidden:
        out.update(widget="hidden", value=_selected(value) if multiple else plain(value))
    elif isinstance(widget, (widgets.AutocompleteSelect, widgets.AutocompleteSelectMultiple)):
        source = widget.field
        selected = _selected(value)
        out.update(
            widget="lookup",
            multiple=multiple,
            value=selected if multiple else (selected[0] if selected else ""),
            choices=_labels(form_field, form_field.to_field_name or "pk", selected),
            autocomplete={
                "app_label": source.model._meta.app_label,
                "model_name": source.model._meta.model_name,
                "field_name": source.name,
            },
            related=_related(la, request, form_field.queryset.model, form_field.to_field_name),
        )
    elif isinstance(widget, widgets.ForeignKeyRawIdWidget):
        many = isinstance(widget, widgets.ManyToManyRawIdWidget)
        selected = _selected(value)
        remote = widget.rel.model
        key = widget.rel.get_related_field().name
        try:
            labels = [
                {"value": str(getattr(obj, key)), "label": str(obj)}
                for obj in remote._default_manager.filter(**{f"{key}__in": selected})
            ]
        except (ValueError, TypeError):
            labels = []
        out.update(
            widget="lookup",
            multiple=many,
            raw=True,
            value=selected if many else (selected[0] if selected else ""),
            choices=labels,
            related=_related(la, request, remote, None if key == remote._meta.pk.name else key),
        )
    elif is_model_field and isinstance(widget, (forms.Select, forms.RadioSelect)):
        selected = _selected(value)
        info = _model_choices(form_field, selected)
        related = _related(la, request, form_field.queryset.model, form_field.to_field_name)
        if not info["complete"]:
            out.update(widget="lookup", choices=info["choices"], related=related)
        else:
            out.update(
                widget=_choice_widget(widget, multiple), choices=info["choices"], related=related
            )
            if not multiple and not form_field.required and form_field.empty_label is not None:
                out["empty_label"] = str(form_field.empty_label)
        out["multiple"] = multiple
        out["value"] = selected if multiple else (selected[0] if selected else "")
    elif isinstance(widget, forms.NullBooleanSelect):
        mapped = {True: "true", False: "false", "true": "true", "false": "false"}
        out.update(
            widget="select",
            choices=[{"value": str(v), "label": str(label)} for v, label in widget.choices],
            value=mapped.get(value, "unknown"),
        )
    elif isinstance(widget, (forms.Select, forms.RadioSelect, forms.CheckboxSelectMultiple)):
        selected = _selected(value)
        out.update(
            widget=_choice_widget(widget, multiple),
            multiple=multiple,
            choices=_choices(form_field),
            value=selected if multiple else (selected[0] if selected else ""),
        )
    elif isinstance(widget, forms.CheckboxInput):
        out.update(widget="checkbox", value=bool(widget.check_test(value)))
    elif isinstance(widget, forms.SplitDateTimeWidget):
        parts = value if isinstance(value, (list, tuple)) else widget.decompress(value)
        date_part, time_part = (list(parts) + [None, None])[:2]
        out.update(widget="datetime", split=True, value=[plain(date_part), plain(time_part)])
    elif isinstance(widget, forms.DateTimeInput):
        out.update(widget="datetime", split=False, value=plain(value))
    elif isinstance(widget, forms.DateInput):
        out.update(widget="date", value=plain(value))
    elif isinstance(widget, forms.TimeInput):
        out.update(widget="time", value=plain(value))
    elif isinstance(widget, forms.FileInput):
        current = bf.initial
        out.update(
            widget="file",
            value=None,
            current=(
                {"name": str(current), "url": getattr(current, "url", None)}
                if current and getattr(current, "name", None)
                else None
            ),
            clearable=isinstance(widget, forms.ClearableFileInput) and not form_field.required,
            clear_name=(
                widget.clear_checkbox_name(bf.html_name)
                if isinstance(widget, forms.ClearableFileInput)
                else None
            ),
            multiple=bool(widget.attrs.get("multiple")),
        )
    elif isinstance(widget, forms.Textarea):
        is_json = isinstance(form_field, forms.JSONField)
        shown: Any = widget.format_value(value) if is_json else plain(value)
        out.update(widget="textarea", code=is_json, value="" if shown is None else shown)
    elif isinstance(widget, forms.MultiWidget) or not isinstance(widget, Input):
        # A widget this interface has no component for. Its own HTML is used,
        # and its inputs are submitted with the rest of the form.
        out.update(widget="html", html=str(bf), value=None)
    else:
        input_type = getattr(widget, "input_type", "text") or "text"
        shown = "" if input_type == "password" else widget.format_value(value)
        if isinstance(form_field, forms.DecimalField | forms.FloatField | forms.IntegerField):
            input_type = "number"
        out.update(widget="input", type=input_type, value="" if shown is None else str(shown))
    return out


def _password_summary(value: Any) -> tuple[list[dict[str, str]], str]:
    """Algorithm and masked digest of a stored password, never the hash itself."""
    if not value or str(value).startswith(UNUSABLE_PASSWORD_PREFIX):
        return [], _("No password set.")
    try:
        summary = identify_hasher(value).safe_summary(value)
    except ValueError:
        return [], _("Invalid password format or unknown hashing algorithm.")
    return [{"label": _(str(key)), "value": str(item)} for key, item in summary.items()], ""


def _choice_widget(widget: forms.Widget, multiple: bool) -> str:
    if isinstance(widget, forms.CheckboxSelectMultiple):
        return "checkboxes"
    if isinstance(widget, forms.RadioSelect):
        return "radio"
    return "multiselect" if multiple else "select"


def readonly_field(admin_field: helpers.AdminReadonlyField, obj: Any) -> dict[str, Any]:
    """A read-only field: the same rendering the stock change form shows."""
    info = admin_field.field
    out: dict[str, Any] = {
        "name": str(info["name"]),
        "label": str(capfirst(info["label"])),
        "help": str(info.get("help_text") or ""),
        "readonly": True,
        "widget": "readonly",
    }
    try:
        model_field, attr, value = lookup_field(info["field"], obj, admin_field.model_admin)
    except (AttributeError, ValueError, ObjectDoesNotExist):
        model_field, attr, value = None, None, None
    else:
        boolean = isinstance(model_field, models.BooleanField) or (
            model_field is None and getattr(attr, "boolean", False)
        )
        if boolean and (value is None or isinstance(value, bool)):
            out["display"] = {"bool": value}
            return out
    out["display"] = text(admin_field.contents())
    return out


def _fieldsets(admin_form: Any, la: Any, request: Any, obj: Any) -> list[dict[str, Any]]:
    out = []
    for fieldset in admin_form:
        lines = []
        for line in fieldset:
            cells = []
            for admin_field in line:
                if admin_field.is_readonly:
                    cells.append(readonly_field(admin_field, obj))
                else:
                    cells.append(field(admin_field.field, la, request))
            if cells:
                lines.append(cells)
        out.append(
            {
                "name": str(fieldset.name) if fieldset.name else "",
                "description": str(fieldset.description) if fieldset.description else "",
                "collapsed": "collapse" in (fieldset.classes or ""),
                "lines": lines,
            }
        )
    return out


def _hidden(form: forms.BaseForm, shown: set[str]) -> list[dict[str, Any]]:
    out = []
    for bf in form.hidden_fields():
        if bf.html_name in shown:
            continue
        value = bf.value()
        out.append({"name": bf.html_name, "value": "" if value is None else str(plain(value))})
    return out


def _field_names(fieldsets: list[dict[str, Any]]) -> set[str]:
    return {cell["name"] for fs in fieldsets for line in fs["lines"] for cell in line}


def _prepopulated(fields: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for item in fields:
        target = item["field"]
        out.append(
            {
                "target": target.html_name,
                "sources": [dep.html_name for dep in item["dependencies"]],
                "maxlength": getattr(target.field, "max_length", None) or 50,
                "unicode": bool(getattr(target.field, "allow_unicode", False)),
            }
        )
    return out


def inline_formset(admin_formset: Any, la: Any, request: Any) -> dict[str, Any]:
    formset = admin_formset.formset
    inline = admin_formset.opts
    forms_out = []
    template = None
    for admin_form in admin_formset:
        form = admin_form.form
        fieldsets = _fieldsets(admin_form, la, request, admin_form.original)
        shown = _field_names(fieldsets)
        original = admin_form.original
        change_url = None
        if original is not None and getattr(inline, "show_change_link", False):
            model_admin = la.admin_site._registry.get(type(original))
            if model_admin is not None and model_admin.has_view_or_change_permission(request):
                try:
                    opts = original._meta
                    change_url = reverse(
                        f"admin:{opts.app_label}_{opts.model_name}_change",
                        args=(quote(original.pk),),
                        current_app=la.admin_site.name,
                    )
                except NoReverseMatch:
                    change_url = None
        delete_name = None
        if formset.can_delete and original is not None and admin_formset.has_delete_permission:
            delete_name = form[forms.formsets.DELETION_FIELD_NAME].html_name
            shown.add(delete_name)
        item = {
            "prefix": form.prefix,
            "original": str(original) if original is not None else None,
            "change_url": change_url,
            "fields": [cell for fs in fieldsets for line in fs["lines"] for cell in line],
            "hidden": _hidden(form, shown),
            "delete_name": delete_name,
            "errors": [str(error) for error in form.non_field_errors()],
        }
        if "__prefix__" in (form.prefix or ""):
            template = item
        else:
            forms_out.append(item)
    management = [
        {"name": bf.html_name, "value": "" if bf.value() is None else str(bf.value())}
        for bf in formset.management_form
    ]
    return {
        "prefix": formset.prefix,
        "name": str(capfirst(inline.verbose_name_plural)),
        "singular": str(capfirst(inline.verbose_name)),
        "layout": "table" if isinstance(inline, _tabular()) else "stacked",
        "forms": forms_out,
        "template": template if admin_formset.has_add_permission else None,
        "management": management,
        "max_num": formset.max_num,
        "errors": [str(error) for error in formset.non_form_errors()],
        "can_add": bool(admin_formset.has_add_permission),
        "can_change": bool(admin_formset.has_change_permission),
        "prepopulated": _inline_prepopulated(admin_formset),
    }


def _inline_prepopulated(admin_formset: Any) -> list[dict[str, Any]]:
    """`prepopulated_fields` of an inline, with a placeholder for the row index."""
    formset = admin_formset.formset
    out = []
    for target, sources in (admin_formset.prepopulated_fields or {}).items():
        try:
            model_field = formset.model._meta.get_field(target)
        except FieldDoesNotExist:
            continue
        out.append(
            {
                "target": f"{formset.prefix}-__prefix__-{target}",
                "sources": [f"{formset.prefix}-__prefix__-{source}" for source in sources],
                "maxlength": getattr(model_field, "max_length", None) or 50,
                "unicode": bool(getattr(model_field, "allow_unicode", False)),
            }
        )
    return out


def _tabular() -> type:
    from django.contrib.admin.options import TabularInline

    return TabularInline


def changeform(ctx: dict[str, Any], model_admin: Any, la: Any, request: Any) -> dict[str, Any]:
    """The add/change page: fieldsets, inlines, buttons and permissions."""
    admin_form = ctx["adminform"]
    original = ctx.get("original")
    fieldsets = _fieldsets(admin_form, la, request, original)
    try:
        buttons = submit_row(Context(ctx)).flatten()  # type: ignore[arg-type]
    except KeyError:
        # A form page that is not a model add/change page (set a user's password).
        buttons = {"show_save": True}
    opts = model_admin.opts
    if getattr(model_admin, "lightning_singleton_pk", None) is not None:
        # Saving a single record keeps its page open: one save button is enough.
        buttons["show_save_and_continue"] = False
    history_url = None
    if original is not None and ctx.get("change"):
        try:
            history_url = reverse(
                f"admin:{opts.app_label}_{opts.model_name}_history",
                args=(quote(original.pk),),
                current_app=la.admin_site.name,
            )
        except NoReverseMatch:
            history_url = None
    return {
        "title": str(ctx.get("title") or ""),
        "object": str(original) if original is not None else None,
        "object_id": ctx.get("object_id"),
        "add": bool(ctx.get("add")),
        "fieldsets": fieldsets,
        "hidden": _hidden(admin_form.form, _field_names(fieldsets)),
        "multipart": bool(ctx.get("has_file_field")),
        "errors": [str(error) for error in admin_form.form.non_field_errors()],
        "inlines": [inline_formset(item, la, request) for item in ctx["inline_admin_formsets"]],
        "prepopulated": _prepopulated(getattr(admin_form, "prepopulated_fields", [])),
        "buttons": {
            "save": bool(buttons.get("show_save")),
            "save_continue": bool(buttons.get("show_save_and_continue")),
            "save_add_another": bool(buttons.get("show_save_and_add_another")),
            "save_as_new": bool(buttons.get("show_save_as_new")),
            "delete": bool(buttons.get("show_delete_link")),
        },
        "perms": {
            "add": bool(ctx.get("has_add_permission")),
            "change": bool(ctx.get("has_change_permission")),
            "delete": bool(ctx.get("has_delete_permission")),
            "view": bool(ctx.get("has_view_permission")),
        },
        "view_on_site": ctx.get("absolute_url") if ctx.get("has_absolute_url") else None,
        "history_url": history_url,
        "list_url": (
            _reverse(la, "index")
            if getattr(model_admin, "lightning_singleton_pk", None) is not None
            else add_preserved_filters(
                {"preserved_filters": ctx.get("preserved_filters", ""), "opts": opts},
                _reverse(la, f"{opts.app_label}_{opts.model_name}_changelist") or "",
            )
        ),
        "name": (
            _("Home")
            if getattr(model_admin, "lightning_singleton_pk", None) is not None
            else str(capfirst(opts.verbose_name_plural))
        ),
        "singular": str(capfirst(opts.verbose_name)),
    }


def form_errors(ctx: dict[str, Any]) -> dict[str, Any]:
    """Validation errors of a submitted change form, keyed by input name."""
    form = ctx["adminform"].form
    fields: dict[str, list[str]] = {}
    forms_: dict[str, list[str]] = {}
    formsets: dict[str, list[str]] = {}
    _collect_errors(form, fields)
    for admin_formset in ctx.get("inline_admin_formsets", []):
        formset = admin_formset.formset
        if not formset.is_bound:
            continue
        non_form = [str(e) for e in formset.non_form_errors()]
        if non_form:
            formsets[formset.prefix] = non_form
        for inline_form in formset.forms:
            _collect_errors(inline_form, fields)
            non_field = [str(e) for e in inline_form.non_field_errors()]
            if non_field:
                forms_[inline_form.prefix] = non_field
    return {
        "fields": fields,
        "forms": forms_,
        "formsets": formsets,
        "non_field": [str(e) for e in form.non_field_errors()],
    }


def _collect_errors(form: forms.BaseForm, into: dict[str, list[str]]) -> None:
    if not form.is_bound:
        return
    for name, errors in form.errors.items():
        if name == NON_FIELD_ERRORS:
            continue
        into[form.add_prefix(name)] = [str(e) for e in errors]


def simple_form(form: forms.BaseForm, la: Any, request: Any) -> dict[str, Any]:
    """A plain Django form (log in, change password) as one list of fields."""
    return {
        "fields": [field(bf, la, request) for bf in form.visible_fields()],
        "hidden": _hidden(form, set()),
        "errors": [str(e) for e in form.non_field_errors()] if form.is_bound else [],
    }


def simple_form_errors(form: forms.BaseForm) -> dict[str, Any]:
    fields: dict[str, list[str]] = {}
    _collect_errors(form, fields)
    return {
        "fields": fields,
        "forms": {},
        "formsets": {},
        "non_field": [str(e) for e in form.non_field_errors()],
    }


# --------------------------------------------------------------------------- #
# Changelist
# --------------------------------------------------------------------------- #
def _cell(cl: Any, result: Any, field_name: Any, index: int, first_link: bool) -> Any:
    empty = cl.model_admin.get_empty_value_display()
    try:
        model_field, attr, value = lookup_field(field_name, result, cl.model_admin)
    except ObjectDoesNotExist:
        return text(empty)
    empty = getattr(attr, "empty_value_display", empty)
    if model_field is None and isinstance(field_name, str) and LOOKUP_SEP in field_name:
        try:
            model_field = get_fields_from_path(cl.model, field_name)[-1]
        except FieldDoesNotExist:
            model_field = None
    if model_field is None or model_field.auto_created:
        boolean = getattr(attr, "boolean", False)
        if isinstance(attr, property) and hasattr(attr, "fget"):
            boolean = getattr(attr.fget, "boolean", False)
        if boolean:
            return {"bool": None if value is None else bool(value)}
        return text(display_for_value(value, empty, False))
    if isinstance(model_field, models.BooleanField):
        return {"bool": value}
    if isinstance(model_field.remote_field, models.ManyToOneRel):
        return text(empty if value is None else value)
    return text(display_for_field(value, model_field, empty, avoid_link=first_link))


def _link_columns(cl: Any, names: list[Any]) -> set[int]:
    if cl.list_display_links is None:
        return set()
    if not cl.list_display_links:
        return {0} if names else set()
    return {i for i, name in enumerate(names) if name in cl.list_display_links}


def changelist(ctx: dict[str, Any], model_admin: Any, la: Any, request: Any) -> dict[str, Any]:
    """The list page: columns, rows, filters, search, paging and actions."""
    cl = ctx["cl"]
    opts = cl.opts
    names = [name for name in cl.list_display if name != "action_checkbox"]
    headers = [
        h
        for h in result_headers(cl)
        if "action-checkbox-column" not in str(h.get("class_attrib", ""))
    ]
    # Column positions in ``list_display`` (the ``o`` parameter counts from the
    # full list, action checkbox included).
    positions = [i for i, name in enumerate(cl.list_display) if name != "action_checkbox"]
    links = _link_columns(cl, names)
    columns = [
        {
            "key": f"c{position}",
            "index": position,
            "label": str(header["text"]),
            "sortable": bool(header.get("sortable")),
            "sorted": bool(header.get("sorted")),
            "ascending": bool(header.get("ascending")),
            "priority": header.get("sort_priority", 0),
            "link": i in links,
        }
        for i, (position, header) in enumerate(zip(positions, headers, strict=True))
    ]

    # Links into a form carry the list's filters, so saving returns to this view.
    preserved = {"preserved_filters": cl.preserved_filters, "opts": opts}
    formset = cl.formset
    editable_forms = list(formset.forms) if formset is not None else []
    pk_name = cl.model._meta.pk.name
    rows = []
    for row_index, result in enumerate(cl.result_list):
        form = editable_forms[row_index] if row_index < len(editable_forms) else None
        cells: dict[str, Any] = {}
        for i, (position, name) in enumerate(zip(positions, names, strict=True)):
            is_link = i in links
            editable = (
                form is not None
                and not is_link
                and isinstance(name, str)
                and name in form.fields
                and not (name == pk_name and form[pk_name].is_hidden)
            )
            if editable and form is not None:
                cells[f"c{position}"] = {"field": field(form[name], la, request)}
            else:
                cells[f"c{position}"] = _cell(cl, result, name, position, is_link)
        row: dict[str, Any] = {
            "pk": str(plain(result.pk)),
            "id": quote(result.pk),
            "label": str(result),
            "cells": cells,
        }
        if cl.to_field:
            row["to_field"] = str(plain(result.serializable_value(cl.to_field)))
        if form is not None:
            row["hidden"] = _hidden(form, set())
        try:
            row["url"] = add_preserved_filters(preserved, cl.url_for_result(result))
        except NoReverseMatch:
            row["url"] = None
        rows.append(row)

    filters = []
    for spec in cl.filter_specs or []:
        choices = [
            {
                "label": str(choice["display"]),
                "selected": bool(choice["selected"]),
                "query": str(choice["query_string"]),
            }
            for choice in spec.choices(cl)
        ]
        filters.append({"title": str(spec.title), "choices": choices})

    hierarchy = None
    if cl.date_hierarchy:
        data = date_hierarchy(cl)
        if data and data.get("show"):
            back = data.get("back")
            hierarchy = {
                "back": {"query": str(back["link"]), "label": str(back["title"])} if back else None,
                "choices": [
                    {"query": str(c["link"]), "label": str(c["title"])} for c in data["choices"]
                ],
            }

    actions = []
    if ctx.get("action_form") is not None:
        actions = [
            {"name": name, "label": str(label)}
            for name, label in model_admin.get_action_choices(request)
            if name
        ]

    return {
        "title": str(ctx.get("title") or ""),
        "name": str(capfirst(opts.verbose_name_plural)),
        "singular": str(capfirst(opts.verbose_name)),
        "columns": columns,
        "rows": rows,
        "count": cl.result_count,
        "full_count": cl.full_result_count if cl.show_full_result_count else None,
        "page": cl.page_num,
        "pages": cl.paginator.num_pages,
        "per_page": cl.list_per_page,
        "show_all": bool(cl.show_all),
        "can_show_all": bool(cl.can_show_all and cl.multi_page),
        "search": {
            "enabled": bool(cl.search_fields),
            "query": cl.query,
            "help": str(cl.search_help_text or ""),
        },
        "filters": filters,
        "has_active_filters": bool(cl.has_active_filters),
        "clear_filters_query": str(cl.clear_all_filters_qs),
        "date_hierarchy": hierarchy,
        "actions": actions,
        "selection_counter": bool(ctx.get("actions_selection_counter", True)),
        "editable": (
            {
                "management": [
                    {"name": bf.html_name, "value": "" if bf.value() is None else str(bf.value())}
                    for bf in formset.management_form
                ]
            }
            if formset is not None
            else None
        ),
        "perms": {
            "add": bool(ctx.get("has_add_permission")),
            "change": bool(model_admin.has_change_permission(request)),
            "delete": bool(model_admin.has_delete_permission(request)),
        },
        "add_url": add_preserved_filters(
            preserved, _reverse(la, f"{opts.app_label}_{opts.model_name}_add") or ""
        ),
    }


def formset_errors(formset: Any) -> dict[str, Any]:
    fields: dict[str, list[str]] = {}
    forms_: dict[str, list[str]] = {}
    for form in formset.forms:
        _collect_errors(form, fields)
        non_field = [str(e) for e in form.non_field_errors()]
        if non_field:
            forms_[form.prefix] = non_field
    return {
        "fields": fields,
        "forms": forms_,
        "formsets": {},
        "non_field": [str(e) for e in formset.non_form_errors()],
    }


def _reverse(la: Any, name: str, *args: Any) -> str | None:
    try:
        return reverse(f"admin:{name}", args=args, current_app=la.admin_site.name)
    except NoReverseMatch:
        return None


# --------------------------------------------------------------------------- #
# Delete confirmation and history
# --------------------------------------------------------------------------- #
def _tree(items: Any) -> list[Any]:
    """Nested lists of related objects, as ``get_deleted_objects`` builds them."""
    out: list[Any] = []
    for item in items:
        if isinstance(item, (list, tuple)):
            out.append(_tree(item))
        else:
            out.append(text(item))
    return out


def delete_confirmation(ctx: dict[str, Any]) -> dict[str, Any]:
    return {
        "title": str(ctx.get("title") or ""),
        "object": str(ctx["object"]) if ctx.get("object") is not None else None,
        "objects": _tree(ctx.get("deleted_objects") or ctx.get("deletable_objects") or []),
        "model_count": [[str(name), count] for name, count in ctx.get("model_count", [])],
        "perms_lacking": [str(item) for item in ctx.get("perms_lacking") or []],
        "protected": _tree(ctx.get("protected") or []),
    }


def history(ctx: dict[str, Any]) -> dict[str, Any]:
    page = ctx["action_list"]
    return {
        "title": str(ctx.get("title") or ""),
        "object": str(ctx["object"]),
        "entries": log_entries(page),
        "page": page.number,
        "pages": page.paginator.num_pages,
    }
