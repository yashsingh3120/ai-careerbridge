// Pure Astryx CSS variable tokens for Recharts charts (Light & Dark mode safe)

export const RECHARTS_SERIES_COLORS = [
  'var(--color-data-categorical-blue)',
  'var(--color-data-categorical-green)',
  'var(--color-data-categorical-orange)',
  'var(--color-data-categorical-purple)',
  'var(--color-data-neutral)',
] as const;

export const RECHARTS_GRID_STROKE = 'var(--color-border)';

export const RECHARTS_AXIS_TICK = {
  fill: 'var(--color-text-secondary)',
  fontSize: 12,
};

export const RECHARTS_AXIS_LINE = {
  stroke: 'var(--color-border-emphasized)',
};

export const RECHARTS_TOOLTIP_PROPS = {
  cursor: { fill: 'var(--color-overlay-hover)' },
  contentStyle: {
    backgroundColor: 'var(--color-background-popover)',
    borderColor: 'var(--color-border-emphasized)',
    borderRadius: 'var(--radius-element)',
    color: 'var(--color-text-primary)',
    boxShadow: 'var(--shadow-med)',
  },
  labelStyle: {
    color: 'var(--color-text-primary)',
    fontWeight: 600,
  },
  itemStyle: {
    color: 'var(--color-text-secondary)',
  },
};

export const RECHARTS_PIE_TOOLTIP_PROPS = {
  contentStyle: RECHARTS_TOOLTIP_PROPS.contentStyle,
  labelStyle: RECHARTS_TOOLTIP_PROPS.labelStyle,
  itemStyle: RECHARTS_TOOLTIP_PROPS.itemStyle,
};

export const RECHARTS_PIE_STROKE = 'var(--color-background-card)';

export const RECHARTS_PIE_LABEL = {
  fill: 'var(--color-text-primary)',
  fontSize: 12,
};

export const RECHARTS_LEGEND_STYLE = {
  color: 'var(--color-text-secondary)',
  fontSize: 12,
};
