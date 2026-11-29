# Lightning Admin

A Material Design 3 interface for the Django admin. It replaces the pages of
`django.contrib.admin` and keeps everything behind them: your `ModelAdmin`
classes, permissions, forms, validation, actions, filters, inlines and log
entries are used as they are.

- [Switch it on](#switch-it-on)
- [What is replaced](#what-is-replaced)
- [Design](#design)
- [How it works](#how-it-works)
- [ModelAdmin options](#modeladmin-options)
- [Charts](#charts)
- [Caching](#caching)
- [Settings](#settings)
- [Keeping stock pages](#keeping-stock-pages)
- [Security](#security)
- [Accessibility](#accessibility)
- [Upgrading the bundled components](#upgrading-the-bundled-components)
- [Limitations](#limitations)

## Switch it on

`django_lightning` and `django.contrib.admin` must be in `INSTALLED_APPS` (they
already are in a project that uses this package). Change one line of the URL
configuration:

```python
from django.urls import include, path

from django_lightning import admin_ui

urlpatterns = [
    path("admin/", admin_ui.site.urls),  # was: admin.site.urls
    ...,
]
```

`admin_ui.site` wraps `django.contrib.admin.site`. For a custom `AdminSite`:

```python
path("backoffice/", admin_ui.LightningAdmin(my_admin_site).urls)
```

No model registration changes, no template changes, no new app, no migration.
In production run `collectstatic` as you already do for the stock admin. To go
back, restore `admin.site.urls`.

## What is replaced

| Page | Notes |
| :-- | :-- |
| Log in, log out, change own password | The login form is the site's `login_form`, extra fields included |
| Index and app index | Every model the user may open with its row count, admin activity over the last 30 days, their recent actions, and the charts the project pins there |
| Changelist | Search, `list_filter`, `date_hierarchy`, sorting, paging, "show all", bulk actions, `list_editable`, column visibility, row density, CSV of the visible page, and an Insights panel of [charts](#charts) |
| Add and change forms | Fieldsets, collapsed fieldsets, several fields per line, read-only fields, inlines (add, change, delete), `prepopulated_fields`, every save button |
| Delete confirmation | Related objects, missing permissions, protected objects |
| Object history | |
| Set another user's password | For a `UserAdmin` |

Also: a search bar (press `/` or `Ctrl`/`⌘`+`K`) that opens any model and
searches objects across every model with `search_fields`, light and dark
themes, and layouts for phones.

URLs and URL names do not change. `reverse("admin:app_model_change", args=[pk])`
returns the same address, and that address now shows the new page.

## Design

The interface follows Material Design 3.

- **Window.** A top bar with the search bar, a navigation drawer on the window
  surface, and one content pane: a rounded surface that each page fills with a
  header, a scrolling body and, where the page has actions, an action area
  docked to the pane's bottom edge. On a phone the pane is the whole screen and
  the drawer is modal.
- **Lists.** The table fills the pane; its header and pagination stay in place
  while rows scroll. Filters are filter chips. Selecting rows turns the table's
  toolbar into a contextual bar with the count and the bulk actions.
- **Forms.** One 720dp column on a two-track grid: a field takes the row unless
  it is short (a date, a time, a number), and short neighbours pair up. Booleans
  are switch rows. Collapsed fieldsets are expansion panels. A form with several
  sections gets an "On this page" list beside it on a wide window.
- **Type.** Google Sans Flex, served from this package (Latin and Latin Extended
  subsets, SIL Open Font License). Other scripts use the system font.
- **Colour, shape, elevation, motion** are tokens generated from the theme seed,
  for light and dark.

## How it works

The interface is a single-page app written with
[Alacris](https://github.com/bmartel/alacris): `@alacris/core` (signals and
fine-grained DOM updates) and `@alacris/ui` (Material components). It ships as
static files of this package. There is no Node toolchain, no CDN and no inline
script or style.

It talks to a JSON API mounted under the admin (`/admin/-/api/`). Every endpoint
calls the view the stock admin would have called, with the same request data:

| Request | Stock view that runs |
| :-- | :-- |
| List, bulk action, `list_editable` save | `ModelAdmin.changelist_view` |
| Add, change | `ModelAdmin.add_view`, `ModelAdmin.change_view` |
| Delete | `ModelAdmin.delete_view` |
| History | `ModelAdmin.history_view` |
| Log in, change password | `AdminSite.login`, `AdminSite.password_change` |
| Relation lookup | `AdminSite.autocomplete_view` |

The endpoint reads what the view decided (a redirect, a form with errors, a
confirmation page) and returns it as JSON. So overrides such as `get_queryset`,
`has_change_permission`, `get_form`, `save_model`, `formfield_for_foreignkey`,
`get_search_results` or a custom `clean()` apply exactly as before.

## ModelAdmin options

Honoured as declared: `list_display` (fields, methods, `@admin.display`
booleans, `format_html` output), `list_display_links`, `list_filter` (including
custom `SimpleListFilter` classes), `list_editable`, `list_per_page`,
`list_max_show_all`, `search_fields`, `search_help_text`, `date_hierarchy`,
`ordering`, `sortable_by`, `actions`, `fields`, `fieldsets`, `exclude`,
`readonly_fields`, `prepopulated_fields`, `autocomplete_fields`,
`raw_id_fields`, `filter_horizontal`, `radio_fields`, `inlines`, `save_as`,
`view_on_site`, `empty_value_display`, and every `has_*_permission` method.

How widgets are shown:

| Django widget | Control |
| :-- | :-- |
| Text, email, URL, number, password inputs; `Textarea` | Text field |
| `CheckboxInput` | Switch |
| `Select`, `NullBooleanSelect` | Select, with a filter once the list is long |
| `SelectMultiple`, `filter_horizontal` | Chip field |
| `RadioSelect`, `CheckboxSelectMultiple` | Radio group, checkboxes |
| Date, time, split date-time | Date picker, time picker |
| `autocomplete_fields`, `raw_id_fields` | Search-as-you-type lookup |
| File and image inputs | File input with "currently" and "clear" |
| `JSONField` | Monospace text area |
| Password hash | Algorithm and masked digest, never the hash |
| Any other widget | The widget's own HTML, submitted with the form |

A foreign key with more than `ADMIN_MAX_CHOICES` rows is not sent as a list of
options. The field becomes a lookup that searches the related model, so a form
no longer loads a whole table to draw one select box.

An action that returns a response of its own is passed through: a file is
downloaded, an HTML page (an intermediate "are you sure" step) is shown as it
is and continues with the stock admin.

## Charts

Charts are drawn with [Apache ECharts](https://echarts.apache.org), served from
this package and loaded only by pages that show one.

Declare them on a `ModelAdmin`:

```python
from django.db.models import Sum
from django_lightning.admin_ui import charts


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    lightning_charts = (
        charts.TimeSeries("created_at", title="Orders per day", dashboard=True),
        charts.TimeSeries("created_at", aggregate=Sum("total"), period="month", kind="column"),
        charts.Breakdown("status"),
    )
```

They appear in the **Insights** panel of that model's list page (the chart
button in the header). The panel charts the rows the list currently shows: the
`ModelAdmin`'s queryset with the active filters and search applied, so picking a
filter chip redraws the charts. `dashboard=True` also pins a chart to the home
page, computed over the whole `get_queryset`.

| Chart | Shows | Options |
| :-- | :-- | :-- |
| `TimeSeries(field)` | A value per bucket of a date or datetime field | `period` (`"day"`, `"week"`, `"month"`), `periods` (how many buckets; 30, 12, 12 by default), `aggregate` (any aggregate; default a row count), `kind` (`"line"` or `"column"`) |
| `Breakdown(field)` | The rows grouped by one field, largest first | `aggregate`, `limit` (default 8; the rest is folded into "Other") |
| `ECharts(title, option)` | Anything ECharts can draw | `option` is an option dict, or `option(request, queryset)` returning one. It must be JSON (no functions); the theme is applied underneath |

All take `title` and `dashboard`. A time series ends today, or at the newest row
when the data is older than its window. Choices, booleans and foreign keys in a
breakdown are labelled the way the admin labels them.

**Without a declaration** the panel is filled from what the `ModelAdmin` already
says: a time series for `date_hierarchy`, and a breakdown for the first two
choice, boolean or foreign-key fields in `list_filter`. Set
`lightning_charts = ()` to switch that off, or define
`get_lightning_charts(self, request)` to decide per request.

**Cost.** Each chart is one bounded `GROUP BY` (a time series adds one `MAX`).
Nothing runs until someone opens the panel, and results are [cached](#caching).
As with `list_filter`, index the columns a chart groups by on a large table. The
home page counts each model and skips any `ModelAdmin` with
`show_full_result_count = False`.

**Reading a chart.** Every chart has a table view (the button on its card) with
the same numbers, the tooltip lists every series at once, and the colours are a
fixed order checked for colour-vision separation on both the light and the dark
surface. `manage.py check` reports a chart that names a missing field or a
non-date field for a time series.

## Caching

The home page's counts, activity and pinned charts, and the charts of each
Insights panel, are kept in a Django cache so they are not recomputed on every
visit.

**How long is set in the admin itself.** Open **Settings** in the account menu
(or "Admin settings" under Django Lightning). There are two durations, each from
Off to one day and one minute by default:

| Setting | Covers |
| :-- | :-- |
| Home page cache | Model counts, the activity chart, pinned charts |
| Insights cache | A list page's charts, one entry per combination of filters and search |

Changing them needs the `django_lightning.change_adminsettings` permission, is
recorded in the record's history like any other admin change, and takes effect
on the next request.

What keeps cached numbers honest:

- **Anything saved through the admin clears the cache at once**: an add, a
  change, a delete, a bulk action, an inline list edit, or saving these
  settings. What the admin shows never lags behind what was just done in it.
- **Changes made elsewhere** (your API, a worker) appear when the entry expires.
  The home page shows how old its numbers are and has a Refresh button that
  recomputes them for you.
- **Entries are per user.** A `ModelAdmin` may show different rows to different
  people, so one person's numbers are never served to another. Your own recent
  actions are never cached.
- **If the cache is unavailable**, pages are computed without it.

The cache used is `CACHES["default"]`; set `LIGHTNING["ADMIN_CACHE_ALIAS"]` to
use another. With several server processes use a shared cache such as Redis: a
per-process cache (Django's default `LocMemCache`) is only cleared in the
process that handled the save, so the others can show older numbers until the
entry expires.

## Settings

All optional, in the `LIGHTNING` dict:

```python
LIGHTNING = {
    # Theme: a seed colour derives the light and dark schemes.
    "ADMIN_THEME": {"seed": "#0b57d0"},
    # Relations above this many rows are searched instead of listed.
    "ADMIN_MAX_CHOICES": 200,
    # Models that keep the stock pages.
    "ADMIN_CLASSIC_MODELS": ("billing.invoice",),
    # Keep the stock login page (custom template, second factor).
    "ADMIN_CLASSIC_LOGIN": False,
    # Which of CACHES holds counts and chart results (durations: see Caching).
    "ADMIN_CACHE_ALIAS": "default",
}
```

`ADMIN_THEME` is passed to the Alacris theme engine and accepts `seed`,
`colors` (`primary`, `secondary`, `tertiary`, `neutral`, `error`), `shape`
(`{"radius": 0.5}`), `density` (`0` to `-2`) and `typography`. The default
typeface, Google Sans Flex, is served from this package, so nothing is fetched
from another origin. Setting `typography` replaces it: `"system"` uses the
system font, and a named web font makes the browser request it from Google
Fonts, so allow that origin in your Content Security Policy if you choose one.

The title and header are the admin site's own: `admin.site.site_header`,
`admin.site.site_title`, `admin.site.index_title`.

## Keeping stock pages

Anything this interface does not cover is served by the stock admin at the same
address, so nothing breaks:

- **Custom admin views** (`ModelAdmin.get_urls`, `AdminSite.get_urls`) are
  untouched. Links to them leave the single-page app and load normally.
- **One model**: set `lightning_admin = False` on its `ModelAdmin`, or list it
  in `ADMIN_CLASSIC_MODELS`. Use this for a model whose admin relies on a custom
  `change_form_template` or on widget JavaScript.
- **The login page**: `ADMIN_CLASSIC_LOGIN = True`.

## Security

- **Authorization is the admin's.** Every API endpoint requires
  `AdminSite.has_permission` (an active staff user) and answers `401`
  otherwise. Each `ModelAdmin` view then applies its own `has_*_permission` and
  `get_queryset`. A user sees only the apps and models
  `AdminSite.get_app_list` returns for them.
- **Sessions and CSRF** work as in the stock admin: the session cookie
  authenticates, and every state-changing request carries the CSRF token.
- **Content Security Policy.** The pages load only same-origin scripts and
  stylesheets and contain no inline script or style. They work under
  `default-src 'self'`.
- **Markup.** Text is rendered as text. Only strings Django marked safe
  (`format_html` in a `list_display` method, a read-only field, help text) are
  inserted as HTML, the same strings the stock templates print unescaped.
- **Password hashes** are never sent. The user form shows the algorithm and a
  masked digest, from the hasher's `safe_summary`.
- Responses are sent with `Cache-Control: no-store`, like stock admin pages.

## Accessibility

- Every control is a native element or an ARIA pattern from the WAI-ARIA
  Authoring Practices: combobox selects, a grid with labelled row checkboxes,
  modal dialogs that trap and restore focus, menus with roving focus.
- Keyboard: a skip link, `/` or `Ctrl`/`⌘`+`K` for search, `Enter` to save from
  a text field, `Ctrl`/`⌘`+`S` to save and keep editing, arrow keys in menus,
  pickers and lookups, `Escape` to close.
- Navigation moves focus to the new page and announces its title. Validation
  errors are announced and each is attached to its field.
- Colours come from tonal palettes built for contrast, in light and dark.
  `prefers-reduced-motion` and `prefers-color-scheme` are followed.
- The page language and direction follow `LANGUAGE_CODE`; interface text comes
  from Django's own admin translations.

## Upgrading the bundled components

The Alacris builds, ECharts and the font files are vendored under
`django_lightning/static/lightning_admin/vendor/`, pinned by version and hash
in `scripts/vendor_alacris.py`:

```bash
just vendor-admin-ui          # download, verify and write the pinned files
just vendor-admin-ui --check  # fail if the vendored files differ
```

## Limitations

- Related-object pop-ups (the stock "+" and pencil next to a relation) are not
  provided. Add or change the related object on its own page.
- Widget `Media` (a widget's own JavaScript and CSS) is not loaded. A widget
  that needs it is shown through its HTML fallback without behaviour; keep that
  model on the stock pages.
- `ModelAdmin` templates (`change_form_template`, `change_list_template`) and
  `extra_context` do not affect the new pages.
- Charts take up to eight series; past that, split the chart. A raw `ECharts`
  option cannot contain JavaScript functions (formatters), since it travels as
  JSON.
- Sorting is by one column at a time. A multi-column `o=` parameter in a URL is
  still honoured.
- The time picker works in minutes. Seconds already stored are kept until the
  time is edited.
- Needs a browser with custom elements, constructable stylesheets and the
  Popover API (Chrome and Edge 114+, Safari 17+, Firefox 125+).
