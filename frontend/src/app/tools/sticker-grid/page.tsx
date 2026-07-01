'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import DropZone from '@/components/DropZone';
import LayoutConfigPanel from '@/components/sticker-grid/LayoutConfigPanel';
import LayoutPreview from '@/components/sticker-grid/LayoutPreview';
import PdfCropViewer from '@/components/sticker-grid/PdfCropViewer';
import { ApiError, api } from '@/lib/api';
import { useAuth } from '@/lib/auth-context';
import { loadStoredConfig, saveConfig } from '@/lib/sticker-grid/storage';
import type { LayoutPreviewResponse, StickerGridConfig } from '@/lib/sticker-grid/types';

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

function getToken(): string | null {
  try {
    return localStorage.getItem('imp_token');
  } catch {
    return null;
  }
}

export default function StickerGridPage() {
  const router = useRouter();
  const { isAuthenticated, isAnalystOrAbove, initialising } = useAuth();
  const [config, setConfig] = useState<StickerGridConfig>(() => loadStoredConfig());
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [layout, setLayout] = useState<LayoutPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);

  useEffect(() => {
    if (!initialising && !isAuthenticated) {
      router.push('/login');
    }
  }, [initialising, isAuthenticated, router]);

  useEffect(() => {
    saveConfig(config);
  }, [config]);

  const handlePageInfo = useCallback(
    (info: { widthPt: number; heightPt: number; pageCount: number }) => {
      setConfig((c) => ({
        ...c,
        source_page_width_pt: info.widthPt,
        source_page_height_pt: info.heightPt,
        source_page_count: info.pageCount,
      }));
    },
    []
  );

  const fetchPreview = useCallback(async (cfg: StickerGridConfig) => {
    if (!cfg.source_page_width_pt || !pdfFile) {
      setLayout(null);
      return;
    }
    setPreviewLoading(true);
    setPreviewError(null);
    try {
      const result = await api<LayoutPreviewResponse>('/api/sticker-grid/preview', {
        method: 'POST',
        body: JSON.stringify(cfg),
      });
      setLayout(result);
    } catch (e) {
      setLayout(null);
      if (e instanceof ApiError) {
        setPreviewError(e.message);
      } else {
        setPreviewError('Failed to calculate layout');
      }
    } finally {
      setPreviewLoading(false);
    }
  }, [pdfFile]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void fetchPreview(config);
    }, 300);
    return () => clearTimeout(timer);
  }, [config, fetchPreview]);

  const handleGenerate = async () => {
    if (!pdfFile || !isAnalystOrAbove) return;
    setGenerating(true);
    setGenerateError(null);
    try {
      const formData = new FormData();
      formData.append('file', pdfFile);
      formData.append('config', JSON.stringify(config));
      const token = getToken();
      const res = await fetch(`${BASE}/api/sticker-grid/generate`, {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      if (!res.ok) {
        let msg = 'Generation failed';
        try {
          const body = await res.json();
          msg =
            (body.detail as { message?: string })?.message ??
            (body.detail as string) ??
            msg;
        } catch {
          // ignore
        }
        throw new Error(msg);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = pdfFile.name.replace(/\.pdf$/i, '') + '_grid.pdf';
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setGenerateError(e instanceof Error ? e.message : 'Generation failed');
    } finally {
      setGenerating(false);
    }
  };

  if (initialising) {
    return <p className="text-sm text-gray-500">Loading…</p>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Sticker Grid Imposition</h1>
        <p className="mt-1 text-sm text-gray-600">
          Arrange one-sticker-per-page PDFs onto printable A4/Letter sheets. Stickers are never
          scaled—only repositioned.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
          <h2 className="text-sm font-semibold text-gray-800">1. Source PDF</h2>
          <DropZone
            accept=".pdf"
            label="Drop PDF here or click to upload"
            onFiles={(files) => {
              setPdfFile(files[0]);
              setGenerateError(null);
            }}
          />
          {pdfFile && (
            <p className="text-xs text-gray-500">
              {pdfFile.name} · {(pdfFile.size / 1024).toFixed(0)} KB
            </p>
          )}

          <h2 className="text-sm font-semibold text-gray-800">2. Select sticker area (page 1)</h2>
          <PdfCropViewer
            file={pdfFile}
            crop={config.crop}
            onCropChange={(crop) => setConfig((c) => ({ ...c, crop }))}
            onPageInfo={handlePageInfo}
          />
        </div>

        <div className="space-y-4">
          <h2 className="text-sm font-semibold text-gray-800">3. Layout & preview</h2>
          <LayoutConfigPanel config={config} onChange={setConfig} />
          <LayoutPreview layout={layout} loading={previewLoading} error={previewError} />

          <div className="rounded-lg border bg-white p-4">
            <h2 className="mb-3 text-sm font-semibold text-gray-800">4. Generate</h2>
            {!isAnalystOrAbove && (
              <p className="mb-2 text-xs text-amber-700">
                Viewer accounts cannot generate PDFs. Sign in as analyst or admin.
              </p>
            )}
            {generateError && (
              <p className="mb-2 text-sm text-red-600">{generateError}</p>
            )}
            <button
              type="button"
              disabled={!pdfFile || !layout || generating || !!previewError || !isAnalystOrAbove}
              onClick={() => void handleGenerate()}
              className="w-full rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {generating ? 'Generating…' : 'Download grid PDF'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
