"""Charts for Lightning Admin, drawn with Apache ECharts.

Declare charts on a ``ModelAdmin`` and they appear in an "Insights" panel on
that model's list page, computed over the rows the list currently shows: the
``ModelAdmin``'s own queryset with the active filters and search applied::

    from django_lightning.admin_ui import charts

    @admin.register(Order)
    class OrderAdmin(admin.ModelAdmin):
        lightning_charts = (
            charts.TimeSeries("created_at", title="Orders per day", dashboard=True),
            charts.TimeSeries("created_at", aggregate=Sum("total"), period="month"),
            charts.Breakdown("status"),
        )

``dashboard=True`` also puts the chart on the admin home page.

Without ``lightning_charts`` the panel is filled from what the ``ModelAdmin``
already declares: a time series for ``date_hierarchy`` and a breakdown for the
first choice, boolean or foreign-key fields in ``list_filter``. Set
``lightning_charts = ()`` to switch that off.

Every chart is one bounded ``GROUP BY`` (plus one ``MAX`` for a time series), and
none of it runs until someone opens the panel. As with ``list_filter``, the
columns a chart groups by should be indexed on large tables.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable, Iterable
from decimal import Decimal
from typing import Any

from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.contrib.admin.utils import get_fields_from_path
from django.core.exceptions import FieldDoesNotExist
from django.db import models
from django.db.models import Count, Max, Sum
from django.db.models.functions import Trunc
from django.utils import timezone
from django.utils.text import capfirst
from django.utils.translation import gettext as _

# period -> default number of buckets
PERIODS = {"day": 30, "week": 12, "month": 12}

# Charts shown without being declared: at most this many breakdowns per model.
AUTO_BREAKDOWNS = 2


def _number(value: Any) -> float | int:
    if value is None:
        return 0
    if isinstance(value, Decimal):
        return float(value)
    return value


def _terminal_field(model: type[models.Model], path: str) -> models.Field:
    """The model field a lookup path ("status", "category__name") ends at."""
    return get_fields_from_path(model, path)[-1]


class Chart:
    """A titled chart computed from a queryset.

    Subclass it and implement ``build`` to return the description the interface
    draws: ``{"kind", "labels", "series": [{"name", "data"}]}`` or, for full
    control, ``{"option": <ECharts option>}``.
    """

    def __init__(self, *, title: str | None = None, dashboard: bool = False) -> None:
        self.title = title
        self.dashboard = dashboard

    def check(self, model: type[models.Model]) -> list[str]:
        """Problems with this declaration for ``model`` (for the system check)."""
        return []

    def default_title(self, model: type[models.Model]) -> str:
        return str(capfirst(model._meta.verbose_name_plural))

    def build(self, request: Any, queryset: models.QuerySet) -> dict[str, Any]:
        raise NotImplementedError

    def describe(self, request: Any, queryset: models.QuerySet, key: str) -> dict[str, Any]:
        data = self.build(request, queryset.order_by())
        data.setdefault("title", str(self.title or self.default_title(queryset.model)))
        data["key"] = key
        return data


class TimeSeries(Chart):
    """A value per day, week or month of a date field.

    ``aggregate`` defaults to a row count; pass any aggregate expression
    (``Sum("total")``, ``Avg("rating")``). The window is ``periods`` buckets
    long and ends today, or at the newest row when the data is older than that.
    """

    def __init__(
        self,
        field: str,
        *,
        period: str = "day",
        periods: int | None = None,
        aggregate: Any = None,
        kind: str = "line",
        title: str | None = None,
        dashboard: bool = False,
    ) -> None:
        super().__init__(title=title, dashboard=dashboard)
        if period not in PERIODS:
            raise ValueError(f"period must be one of {', '.join(PERIODS)}, not {period!r}")
        if kind not in ("line", "column"):
            raise ValueError("kind must be 'line' or 'column'")
        self.field = field
        self.period = period
        self.periods = max(2, min(int(periods or PERIODS[period]), 366))
        self.aggregate = aggregate
        self.kind = kind

    def check(self, model: type[models.Model]) -> list[str]:
        try:
            field = _terminal_field(model, self.field)
        except FieldDoesNotExist:
            return [f"TimeSeries field {self.field!r} does not exist on {model._meta.label}."]
        if not isinstance(field, models.DateField):
            return [f"TimeSeries field {self.field!r} must be a DateField or DateTimeField."]
        return []

    def default_title(self, model: type[models.Model]) -> str:
        field = _terminal_field(model, self.field)
        return _("%(objects)s by %(field)s") % {
            "objects": capfirst(model._meta.verbose_name_plural),
            "field": field.verbose_name,
        }

    # -- buckets ---------------------------------------------------------
    def _floor(self, day: datetime.date) -> datetime.date:
        if self.period == "week":
            return day - datetime.timedelta(days=day.weekday())
        if self.period == "month":
            return day.replace(day=1)
        return day

    def _next(self, day: datetime.date) -> datetime.date:
        if self.period == "week":
            return day + datetime.timedelta(days=7)
        if self.period == "month":
            return (day.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        return day + datetime.timedelta(days=1)

    def _previous(self, day: datetime.date) -> datetime.date:
        if self.period == "week":
            return day - datetime.timedelta(days=7)
        if self.period == "month":
            return (day - datetime.timedelta(days=1)).replace(day=1)
        return day - datetime.timedelta(days=1)

    def _buckets(self, end: datetime.date) -> list[datetime.date]:
        out = [self._floor(end)]
        while len(out) < self.periods:
            out.append(self._previous(out[-1]))
        return out[::-1]

    def build(self, request: Any, queryset: models.QuerySet) -> dict[str, Any]:
        field = _terminal_field(queryset.model, self.field)
        is_datetime = isinstance(field, models.DateTimeField)
        today = timezone.localdate()

        def as_date(value: Any) -> datetime.date:
            if isinstance(value, datetime.datetime):
                return (
                    timezone.localtime(value).date() if timezone.is_aware(value) else value.date()
                )
            return value

        latest = queryset.aggregate(latest=Max(self.field))["latest"]
        end = today
        if latest is not None:
            newest = as_date(latest)
            window_start = self._buckets(today)[0]
            if newest > today or newest < window_start:
                end = newest
        buckets = self._buckets(end)
        start, stop = buckets[0], self._next(buckets[-1])

        lower: Any = start
        upper: Any = stop
        if is_datetime:
            tz = timezone.get_current_timezone()
            lower = datetime.datetime.combine(start, datetime.time.min, tzinfo=tz)
            upper = datetime.datetime.combine(stop, datetime.time.min, tzinfo=tz)
        output = models.DateTimeField() if is_datetime else models.DateField()
        aggregate = self.aggregate if self.aggregate is not None else Count("pk")
        rows = (
            queryset.filter(**{f"{self.field}__gte": lower, f"{self.field}__lt": upper})
            .annotate(la_bucket=Trunc(self.field, self.period, output_field=output))
            .values("la_bucket")
            .annotate(la_value=aggregate)
            .order_by("la_bucket")
        )
        values = {as_date(row["la_bucket"]): _number(row["la_value"]) for row in rows}
        data = [values.get(bucket, 0) for bucket in buckets]
        additive = self.aggregate is None or isinstance(self.aggregate, (Count, Sum))
        return {
            "kind": self.kind,
            "x": "time",
            "period": self.period,
            "labels": [bucket.isoformat() for bucket in buckets],
            "series": [
                {"name": str(self.title or self.default_title(queryset.model)), "data": data}
            ],
            "total": sum(data) if additive else None,
        }


class Breakdown(Chart):
    """The rows grouped by one field, largest first.

    Past ``limit`` groups the rest is folded into "Other". Choices, booleans and
    foreign keys are labelled as the admin labels them.
    """

    def __init__(
        self,
        field: str,
        *,
        aggregate: Any = None,
        limit: int = 8,
        title: str | None = None,
        dashboard: bool = False,
    ) -> None:
        super().__init__(title=title, dashboard=dashboard)
        self.field = field
        self.aggregate = aggregate
        self.limit = max(2, min(int(limit), 20))

    def check(self, model: type[models.Model]) -> list[str]:
        try:
            _terminal_field(model, self.field)
        except FieldDoesNotExist:
            return [f"Breakdown field {self.field!r} does not exist on {model._meta.label}."]
        return []

    def default_title(self, model: type[models.Model]) -> str:
        field = _terminal_field(model, self.field)
        return _("%(objects)s by %(field)s") % {
            "objects": capfirst(model._meta.verbose_name_plural),
            "field": field.verbose_name,
        }

    def _labels(self, field: models.Field, values: list[Any]) -> dict[Any, str]:
        if field.choices:
            choices = dict(field.flatchoices)
            return {value: str(choices.get(value, value)) for value in values}
        if isinstance(field, models.BooleanField):
            return {True: _("Yes"), False: _("No")}
        if field.remote_field is not None and field.many_to_one:
            related = field.remote_field.model._default_manager.in_bulk(
                [value for value in values if value is not None]
            )
            return {value: str(related[value]) for value in values if value in related}
        return {value: str(value) for value in values if value not in (None, "")}

    def build(self, request: Any, queryset: models.QuerySet) -> dict[str, Any]:
        field = _terminal_field(queryset.model, self.field)
        aggregate = self.aggregate if self.aggregate is not None else Count("pk")
        rows = list(
            queryset.values(self.field)
            .annotate(la_value=aggregate)
            .order_by("-la_value")[: self.limit + 1]
        )
        folded = len(rows) > self.limit
        rows = rows[: self.limit]
        values = [row[self.field] for row in rows]
        labels = self._labels(field, values)
        names = [labels.get(value, "—") for value in values]
        data = [_number(row["la_value"]) for row in rows]
        if folded and self.aggregate is None:
            # One more group than fits: the rest is shown as a single bar.
            rest = queryset.count() - sum(data)
            if rest > 0:
                names.append(_("Other"))
                data.append(rest)
        return {
            "kind": "bar",
            "x": "category",
            "labels": names,
            "series": [{"name": str(capfirst(field.verbose_name)), "data": data}],
            "total": None,
        }


class ECharts(Chart):
    """Any ECharts chart: ``option`` is an option dict or builds one.

    ``option(request, queryset)`` receives the same queryset the other charts
    do. The interface applies the theme (colours, type, tooltip) underneath, so
    the option only needs data and structure. It must be JSON: no functions.
    """

    def __init__(
        self,
        title: str,
        option: dict[str, Any] | Callable[[Any, models.QuerySet], dict[str, Any]],
        *,
        dashboard: bool = False,
    ) -> None:
        super().__init__(title=title, dashboard=dashboard)
        self.option = option

    def build(self, request: Any, queryset: models.QuerySet) -> dict[str, Any]:
        option = self.option(request, queryset) if callable(self.option) else self.option
        return {"option": option}


# --------------------------------------------------------------------------- #
# Which charts a ModelAdmin has
# --------------------------------------------------------------------------- #
def _automatic(model_admin: Any, request: Any) -> list[Chart]:
    """Charts implied by ``date_hierarchy`` and ``list_filter``."""
    model = model_admin.model
    found: list[Chart] = []
    if model_admin.date_hierarchy:
        series = TimeSeries(model_admin.date_hierarchy)
        if not series.check(model):
            found.append(series)
    breakdowns = 0
    for item in model_admin.get_list_filter(request):
        if breakdowns >= AUTO_BREAKDOWNS:
            break
        if not isinstance(item, str):
            continue
        try:
            field = _terminal_field(model, item)
        except FieldDoesNotExist:
            continue
        groupable = bool(field.choices) or isinstance(field, models.BooleanField)
        if groupable or (field.remote_field is not None and field.many_to_one):
            found.append(Breakdown(item))
            breakdowns += 1
    return found


def charts_for(model_admin: Any, request: Any) -> list[Chart]:
    """The charts of a ModelAdmin: declared ones, else the automatic ones."""
    getter = getattr(model_admin, "get_lightning_charts", None)
    declared = (
        getter(request) if callable(getter) else getattr(model_admin, "lightning_charts", None)
    )
    if declared is None:
        return _automatic(model_admin, request)
    return list(declared)


def describe(
    charts: Iterable[Chart], request: Any, queryset: models.QuerySet
) -> list[dict[str, Any]]:
    return [chart.describe(request, queryset, str(i)) for i, chart in enumerate(charts)]


# --------------------------------------------------------------------------- #
# Admin activity (the home page)
# --------------------------------------------------------------------------- #
ACTIVITY_DAYS = 30


def activity(request: Any) -> dict[str, Any]:
    """Additions, changes and deletions per day, from the admin log.

    Staff who may view log entries see everyone's actions; others see their own,
    as the stock "recent actions" list does.
    """
    user = request.user
    everyone = user.has_perm("admin.view_logentry")
    today = timezone.localdate()
    days = [today - datetime.timedelta(days=offset) for offset in range(ACTIVITY_DAYS - 1, -1, -1)]
    tz = timezone.get_current_timezone()
    start = datetime.datetime.combine(days[0], datetime.time.min, tzinfo=tz)
    entries = LogEntry.objects.filter(action_time__gte=start)
    if not everyone:
        entries = entries.filter(user_id=user.pk)
    rows = (
        entries.annotate(la_day=Trunc("action_time", "day", output_field=models.DateTimeField()))
        .values("la_day", "action_flag")
        .annotate(la_value=Count("pk"))
        .order_by()
    )
    counts: dict[tuple[datetime.date, int], int] = {}
    for row in rows:
        counts[(timezone.localtime(row["la_day"]).date(), row["action_flag"])] = row["la_value"]
    series = [
        {"name": str(name), "data": [counts.get((day, flag), 0) for day in days]}
        for flag, name in (
            (ADDITION, _("Addition")),
            (CHANGE, _("Change")),
            (DELETION, _("Deletion")),
        )
    ]
    return {
        "key": "activity",
        "title": _("Activity"),
        "scope": "all" if everyone else "own",
        "kind": "column",
        "stacked": True,
        "x": "time",
        "period": "day",
        "labels": [day.isoformat() for day in days],
        "series": series,
        "total": sum(counts.values()),
    }
