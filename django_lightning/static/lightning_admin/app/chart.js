// Charts, drawn with Apache ECharts.
//
// <la-chart-card> shows one chart the server described (admin_ui/charts.py):
// a title, the plot, and a table of the same numbers. ECharts is loaded the
// first time a chart is on screen, so pages without one never fetch it.
//
// The marks follow one specification everywhere: 2px lines, columns capped at
// 24px with a rounded data end, a surface-coloured gap between stacked
// segments, hairline grid, text in text colours (never the series colour), a
// legend whenever there are two or more series, and one tooltip listing every
// series. The tooltip is drawn on the canvas, so no inline styles are needed.

import {
  define, html, signal, computed, effect, onCleanup, untrack, keyed, scheme, strings,
} from './lib.js';

// Categorical colours in fixed order: the same eight hues stepped for each
// surface, validated for colour-vision separation on this interface's light
// (#ffffff) and dark (#0b0e13) panes. Series take them in order, never cycled
// or generated; a ninth series is a different chart.
const PALETTE = {
  light: ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948'],
  dark: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#0ca30c', '#9085e9', '#e66767'],
};

const lang = document.documentElement.lang || 'en';
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const number = new Intl.NumberFormat(lang, { maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat(lang, { notation: 'compact', maximumFractionDigits: 1 });
const dayFormat = new Intl.DateTimeFormat(lang, { month: 'short', day: 'numeric' });
const monthFormat = new Intl.DateTimeFormat(lang, { month: 'short', year: 'numeric' });

let library = null;
const loadECharts = () => (library ??= import('../vendor/echarts/echarts.esm.min.js'));

/** "2026-11-29" as a local date (never shifted by the time zone). */
const parseDay = (iso) => {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(y, m - 1, d);
};

/** The x labels of a chart as text. */
export function axisLabels(spec) {
  if (spec.x !== 'time') return spec.labels;
  const format = spec.period === 'month' ? monthFormat : dayFormat;
  return spec.labels.map((iso) => format.format(parseDay(iso)));
}

/** "Oct 31 – Nov 29" for a time chart. */
export function rangeText(spec) {
  if (spec.x !== 'time' || !spec.labels?.length) return '';
  const labels = axisLabels(spec);
  return labels.length > 1 ? `${labels[0]} – ${labels[labels.length - 1]}` : labels[0];
}

function tokens() {
  const css = getComputedStyle(document.documentElement);
  const read = (name) => css.getPropertyValue(name).trim();
  return {
    ink: read('--ui-color-on-surface'),
    muted: read('--ui-color-on-surface-variant'),
    grid: read('--ui-color-outline-variant'),
    surface: read('--ui-color-surface-container-lowest'),
    tooltip: read('--ui-color-surface-container-high'),
    font: read('--ui-font-plain') || 'system-ui, sans-serif',
  };
}

const axisText = (t) => ({ color: t.muted, fontFamily: t.font, fontSize: 12 });

function base(t, palette) {
  return {
    backgroundColor: 'transparent',
    color: palette,
    textStyle: { color: t.ink, fontFamily: t.font },
    animation: !reducedMotion.matches,
    animationDuration: 300,
    animationDurationUpdate: 200,
    // The card names the chart and offers the numbers as a table; ECharts'
    // generated description would replace that label with a long reading.
    aria: { enabled: true, label: { enabled: false } },
    tooltip: {
      trigger: 'axis',
      renderMode: 'richText',
      confine: true,
      backgroundColor: t.tooltip,
      borderWidth: 0,
      padding: [8, 12],
      textStyle: { color: t.ink, fontFamily: t.font, fontSize: 12 },
      valueFormatter: (value) => (typeof value === 'number' ? number.format(value) : value),
    },
  };
}

/** The ECharts option for a chart the server described with labels and series. */
function described(spec, t, palette) {
  const horizontal = spec.kind === 'bar';
  const line = spec.kind === 'line';
  const many = spec.series.length > 1;
  const labels = axisLabels(spec);
  const count = labels.length;

  // In a stack only the outermost segment has a rounded end.
  const top = (index) => {
    for (let s = spec.series.length - 1; s >= 0; s -= 1) if (spec.series[s].data[index] > 0) return s;
    return -1;
  };

  const series = spec.series.map((item, s) => {
    if (line) {
      return {
        name: item.name,
        type: 'line',
        data: item.data,
        showSymbol: count <= 1,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { width: 2, cap: 'round', join: 'round' },
        itemStyle: { borderColor: t.surface, borderWidth: 2 },
        areaStyle: many ? undefined : { opacity: 0.1 },
        emphasis: { focus: 'none', scale: false },
      };
    }
    const radius = horizontal ? [0, 4, 4, 0] : [4, 4, 0, 0];
    return {
      name: item.name,
      type: 'bar',
      stack: spec.stacked ? 'total' : undefined,
      barMaxWidth: horizontal ? 20 : 24,
      // A surface-coloured edge is the gap between touching marks.
      itemStyle: { borderColor: t.surface, borderWidth: spec.stacked ? 1 : 0 },
      emphasis: { focus: 'none' },
      label: horizontal
        ? { show: true, position: 'right', color: t.muted, fontFamily: t.font, fontSize: 12, formatter: (p) => number.format(p.value) }
        : undefined,
      data: item.data.map((value, index) => ({
        value,
        itemStyle: !spec.stacked || top(index) === s ? { borderRadius: radius } : undefined,
      })),
    };
  });

  const category = {
    type: 'category',
    data: labels,
    inverse: horizontal,
    boundaryGap: !line,
    axisTick: { show: false },
    axisLine: { show: !horizontal, lineStyle: { color: t.grid } },
    axisLabel: { ...axisText(t), hideOverlap: true, ...(horizontal ? { width: 140, overflow: 'truncate' } : {}) },
  };
  const value = {
    type: 'value',
    minInterval: 1,
    splitNumber: 4,
    axisLabel: { ...axisText(t), show: !horizontal, formatter: (v) => (Math.abs(v) >= 10000 ? compact.format(v) : number.format(v)) },
    splitLine: { show: !horizontal, lineStyle: { color: t.grid, type: 'solid', width: 1, opacity: 0.6 } },
  };

  return {
    ...base(t, palette),
    grid: {
      left: 4, right: horizontal ? 44 : 12, top: many ? 40 : 12, bottom: 4,
      outerBoundsMode: 'same', outerBoundsContain: 'axisLabel',
    },
    legend: many ? {
      top: 0, left: 0, icon: line ? 'roundRect' : 'roundRect', itemWidth: line ? 16 : 10, itemHeight: line ? 3 : 10, itemGap: 16,
      textStyle: { color: t.muted, fontFamily: t.font, fontSize: 12 },
    } : undefined,
    xAxis: horizontal ? value : category,
    yAxis: horizontal ? category : value,
    tooltip: {
      ...base(t, palette).tooltip,
      axisPointer: line
        ? { type: 'line', lineStyle: { color: t.muted, width: 1, type: 'solid' } }
        : { type: 'shadow', shadowStyle: { color: t.ink, opacity: 0.06 } },
    },
    series,
  };
}

/** A raw ECharts option from the project, with the theme applied underneath. */
function themed(option, t, palette) {
  const shell = base(t, palette);
  const axis = (a) => {
    if (!a) return a;
    const one = (x) => ({
      ...x,
      axisLine: { ...x.axisLine, lineStyle: { color: t.grid, ...x.axisLine?.lineStyle } },
      axisTick: { show: false, ...x.axisTick },
      axisLabel: { ...axisText(t), ...x.axisLabel },
      splitLine: { ...x.splitLine, lineStyle: { color: t.grid, opacity: 0.6, ...x.splitLine?.lineStyle } },
    });
    return Array.isArray(a) ? a.map(one) : one(a);
  };
  return {
    ...shell,
    ...option,
    textStyle: { ...shell.textStyle, ...option.textStyle },
    tooltip: { ...shell.tooltip, ...option.tooltip, renderMode: 'richText' },
    legend: option.legend ? { textStyle: { color: t.muted, fontFamily: t.font, fontSize: 12 }, ...option.legend } : undefined,
    xAxis: axis(option.xAxis),
    yAxis: axis(option.yAxis),
  };
}

/** The same numbers as a table: the reading that needs neither colour nor hover. */
function dataTable(spec) {
  const table = document.createElement('table');
  const cell = (tag, text, numeric) => {
    const el = document.createElement(tag);
    el.textContent = text;
    if (numeric) el.dataset.numeric = '';
    return el;
  };
  const head = table.createTHead().insertRow();
  head.append(cell('th', spec.x === 'time' ? strings.date : ''));
  for (const s of spec.series) head.append(cell('th', s.name, true));
  const body = table.createTBody();
  axisLabels(spec).forEach((label, i) => {
    const row = body.insertRow();
    row.append(cell('td', label));
    for (const s of spec.series) row.append(cell('td', number.format(s.data[i] ?? 0), true));
  });
  return table;
}

const isEmpty = (spec) => !spec.option
  && (!spec.labels?.length || spec.series.every((s) => s.data.every((v) => !v)));

define('la-chart-card', {
  shadow: false,
  props: { spec: null, busy: false, supporting: '', href: '' },
  setup({ spec, busy, supporting, href }) {
    const asTable = signal(false);
    const ready = signal(false);
    let box = null;
    let chart = null;
    let observer = null;
    let tables = 0;

    // What the plot area holds. It changes rarely; new data for the same
    // chart is applied to the existing canvas, not by rebuilding it.
    const mode = computed(() => {
      const s = spec();
      if (!s) return 'wait';
      if (asTable() && !s.option) return 'table';
      return isEmpty(s) ? 'empty' : 'canvas';
    });

    const dispose = () => {
      observer?.disconnect();
      chart?.dispose();
      chart = null;
      observer = null;
    };
    const draw = async () => {
      const current = spec();
      const dark = scheme() === 'dark';
      if (mode() !== 'canvas' || !box) return;
      const echarts = await loadECharts();
      if (!box?.isConnected || untrack(mode) !== 'canvas') return;
      if (!chart) {
        chart = echarts.init(box, null, { renderer: 'canvas' });
        observer = new ResizeObserver(() => chart?.resize());
        observer.observe(box);
      }
      const t = tokens();
      const palette = dark ? PALETTE.dark : PALETTE.light;
      chart.setOption(current.option ? themed(current.option, t, palette) : described(current, t, palette), true);
      ready.set(true);
    };
    effect(() => { draw(); });
    effect(() => {
      if (mode() === 'canvas') return;
      dispose();
      box = null;
      ready.set(false);
    });
    onCleanup(dispose);

    const subtitle = computed(() => {
      const s = spec();
      if (!s) return '';
      const parts = [];
      const range = rangeText(s);
      if (range) parts.push(range);
      if (typeof s.total === 'number') parts.push(`${number.format(s.total)} ${strings.total}`);
      if (supporting()) parts.push(supporting());
      return parts.join(' · ');
    });

    const plot = () => {
      switch (mode()) {
        case 'wait':
          return html`<ui-skeleton class="la-chart-wait" variant="rectangular" height="100%"></ui-skeleton>`;
        case 'empty':
          return html`<p class="la-chart-empty">${strings.none_available}</p>`;
        case 'table':
          // A fresh element per data set: the table component adopts the
          // <table> it is given once.
          return html`${() => [keyed(`t${tables += 1}`, html`
            <ui-table class="la-chart-table" variant="standard" dense
                      label=${spec().title}>${dataTable(spec())}</ui-table>`)]}`;
        default:
          return html`
            <div class="la-chart-canvas" role="img"
                 aria-label=${() => `${spec()?.title || ''}. ${subtitle()}`}
                 ref=${(el) => { box = el; queueMicrotask(draw); }}></div>
            ${() => (ready() ? null : html`<ui-skeleton class="la-chart-wait" variant="rectangular" height="100%"></ui-skeleton>`)}`;
      }
    };

    return html`
      <ui-card variant="outlined" class="la-chart-card">
        <header class="la-chart-head">
          <div class="la-chart-titles">
            <h3>${() => (href()
              ? html`<a href=${href}>${() => spec()?.title || ''}</a>` : (spec()?.title || ''))}</h3>
            <p>${subtitle}</p>
          </div>
          ${() => (spec() && !spec().option ? html`
            <ui-tooltip text=${() => (asTable() ? 'Show chart' : 'Show as table')} position="left">
              <ui-icon-button icon="table-chart" selected-icon="insights" toggle selected=${asTable}
                              label=${() => (asTable() ? 'Show chart' : 'Show as table')}
                              @change=${(e) => { e.stopPropagation(); asTable.set(!!e.detail.selected); }}>
              </ui-icon-button>
            </ui-tooltip>` : null)}
        </header>
        <div class=${() => (busy() ? 'la-chart-plot la-chart-busy' : 'la-chart-plot')}>${plot}</div>
      </ui-card>`;
  },
});
