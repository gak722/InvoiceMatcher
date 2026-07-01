'use client';

import type { Alignment, MarginConfig, PageConfig, PagePreset, StickerGridConfig } from '@/lib/sticker-grid/types';
import { PAGE_PRESETS } from '@/lib/sticker-grid/types';

interface LayoutConfigPanelProps {
  config: StickerGridConfig;
  onChange: (config: StickerGridConfig) => void;
}

function NumInput({
  label,
  value,
  onChange,
  min = 0,
  step = 0.5,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  min?: number;
  step?: number;
}) {
  return (
    <label className="block text-xs">
      <span className="mb-0.5 block text-gray-500">{label}</span>
      <input
        type="number"
        min={min}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value) || 0)}
        className="w-full rounded border px-2 py-1 text-sm"
      />
    </label>
  );
}

export default function LayoutConfigPanel({ config, onChange }: LayoutConfigPanelProps) {
  const setPage = (patch: Partial<PageConfig>) => {
    onChange({ ...config, page: { ...config.page, ...patch } });
  };

  const setMargin = (patch: Partial<MarginConfig>) => {
    onChange({ ...config, margin: { ...config.margin, ...patch } });
  };

  const handlePreset = (preset: PagePreset) => {
    if (preset === 'Custom') {
      setPage({ preset });
      return;
    }
    const dims = PAGE_PRESETS[preset];
    onChange({
      ...config,
      page: { preset, width_mm: dims.width_mm, height_mm: dims.height_mm },
    });
  };

  return (
    <div className="space-y-4 rounded-lg border bg-white p-4">
      <h3 className="text-sm font-semibold text-gray-800">Layout options</h3>

      <div>
        <span className="mb-1 block text-xs text-gray-500">Page size</span>
        <div className="flex flex-wrap gap-2">
          {(['A4', 'Letter', 'Legal', 'Custom'] as PagePreset[]).map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => handlePreset(p)}
              className={`rounded px-3 py-1 text-xs font-medium ${
                config.page.preset === p
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {p}
            </button>
          ))}
        </div>
        {config.page.preset === 'Custom' && (
          <div className="mt-2 grid grid-cols-2 gap-2">
            <NumInput
              label="Width (mm)"
              value={config.page.width_mm}
              onChange={(v) => setPage({ width_mm: v })}
            />
            <NumInput
              label="Height (mm)"
              value={config.page.height_mm}
              onChange={(v) => setPage({ height_mm: v })}
            />
          </div>
        )}
      </div>

      <div>
        <span className="mb-1 block text-xs font-medium text-gray-600">Margins (mm)</span>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <NumInput label="Left" value={config.margin.left} onChange={(v) => setMargin({ left: v })} />
          <NumInput label="Right" value={config.margin.right} onChange={(v) => setMargin({ right: v })} />
          <NumInput label="Top" value={config.margin.top} onChange={(v) => setMargin({ top: v })} />
          <NumInput
            label="Bottom"
            value={config.margin.bottom}
            onChange={(v) => setMargin({ bottom: v })}
          />
        </div>
      </div>

      <div>
        <span className="mb-1 block text-xs font-medium text-gray-600">Gap between stickers (mm)</span>
        <div className="grid grid-cols-2 gap-2">
          <NumInput
            label="Horizontal"
            value={config.gap.x}
            onChange={(v) => onChange({ ...config, gap: { ...config.gap, x: v } })}
          />
          <NumInput
            label="Vertical"
            value={config.gap.y}
            onChange={(v) => onChange({ ...config, gap: { ...config.gap, y: v } })}
          />
        </div>
      </div>

      <div>
        <span className="mb-1 block text-xs text-gray-500">Horizontal alignment</span>
        <div className="flex gap-2">
          {(['left', 'center', 'right'] as Alignment[]).map((a) => (
            <button
              key={a}
              type="button"
              onClick={() => onChange({ ...config, alignment: a })}
              className={`rounded px-3 py-1 text-xs capitalize ${
                config.alignment === a
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {a}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
