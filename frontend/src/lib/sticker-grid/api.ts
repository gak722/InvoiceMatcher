import { api } from '@/lib/api';
import type { LayoutPreviewResponse, StickerGridConfig } from './types';

export function previewStickerGridLayout(
  config: StickerGridConfig
): Promise<LayoutPreviewResponse> {
  return api<LayoutPreviewResponse>('/api/sticker-grid/preview', {
    method: 'POST',
    body: JSON.stringify(config),
  });
}
