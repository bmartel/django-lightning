# Lightning Admin Demo

A self-contained Django project showcasing the features and Material Design 3
interface of `django_lightning.admin_ui`.

## Run it locally

From the repository root:

```bash
just demo-admin
```

Or run the commands directly:

```bash
uv run examples/admin_demo/manage.py migrate
uv run examples/admin_demo/manage.py seed_demo
uv run examples/admin_demo/manage.py runbolt --dev
```

Then open `http://localhost:8000/admin/` and sign in with username `admin` and
password `admin` (local demo account; pass `--password` to `seed_demo` to choose
another, or `--reset` to regenerate the synthetic dataset cleanly).

Try a different theme seed at any time:

```bash
ADMIN_THEME_SEED="#006a60" uv run examples/admin_demo/manage.py runbolt --dev
```

## What this demo exercises

- **Dashboard**: Pinned ECharts (`Orders per day` line chart and `Weekly revenue`
  column chart), 30-day stacked **Activity** chart, model count tiles across
  multiple apps, recent actions, and cache refresh.
- **Changelists & Insights**: Filter chips (choices, booleans, foreign keys,
  custom `SimpleListFilter`), `date_hierarchy` drill-down chips, live search,
  inline `list_editable` cells on **Products** and **Categories**, row selection
  with custom bulk actions, column visibility, row density, CSV export, and
  filter-reactive **Insights** charts.
- **Change forms & widgets**: Multi-section `fieldsets` with the **"On this
  page"** sticky outline, paired short fields on the 2-track grid, collapsed
  accordion fieldsets, switches, radio groups, `filter_horizontal` chip fields,
  date and time pickers, search-as-you-type `autocomplete_fields`, monospace
  `JSONField`, `prepopulated_fields`, plus `TabularInline` and `StackedInline`
  formsets on **Orders**.
- **Global search (`/` or `⌘K`)**: Cross-model object search and quick model
  navigation.
- **Object history, Admin settings, Light & Dark schemes**, all running under
  `default-src 'self'` Content Security Policy.
