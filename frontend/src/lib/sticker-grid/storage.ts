import { DEFAULT_CONFIG, STORAGE_KEY, StickerGridConfig } from './types';

export function loadStoredConfig(): StickerGridConfig {
  if (typeof window === 'undefined') return DEFAULT_CONFIG;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_CONFIG;
    const parsed = JSON.parse(raw) as Partial<StickerGridConfig>;
    return {
      ...DEFAULT_CONFIG,
      ...parsed,
      crop: { ...DEFAULT_CONFIG.crop, ...parsed.crop },
      page: { ...DEFAULT_CONFIG.page, ...parsed.page },
      margin: { ...DEFAULT_CONFIG.margin, ...parsed.margin },
      gap: { ...DEFAULT_CONFIG.gap, ...parsed.gap },
    };
  } catch {
    return DEFAULT_CONFIG;
  }
}

export function saveConfig(config: StickerGridConfig): void {
  try {
    const { crop, page, margin, gap, alignment } = config;
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ crop, page, margin, gap, alignment })
    );
  } catch {
    // ignore quota errors
  }
}
