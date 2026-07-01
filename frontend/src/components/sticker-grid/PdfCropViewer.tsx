'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { Rnd } from 'react-rnd';
import { loadPdfDocument } from '@/lib/pdfjs-client';
import type { CropRect } from '@/lib/sticker-grid/types';
import { pdfCropToScreenRect, ptToMm, screenRectToPdfCrop } from '@/lib/sticker-grid/coordinates';

interface PdfCropViewerProps {
  file: File | null;
  crop: CropRect;
  onCropChange: (crop: CropRect) => void;
  onPageInfo: (info: { widthPt: number; heightPt: number; pageCount: number }) => void;
}

export default function PdfCropViewer({
  file,
  crop,
  onCropChange,
  onPageInfo,
}: PdfCropViewerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const panStart = useRef<{ x: number; y: number; panX: number; panY: number } | null>(null);

  const renderPage = useCallback(async () => {
    if (!file || !canvasRef.current) return;
    setLoading(true);
    setError(null);
    try {
      const data = await file.arrayBuffer();
      const pdf = await loadPdfDocument(data);
      const page = await pdf.getPage(1);
      const viewport = page.getViewport({ scale: 1 });
      onPageInfo({
        widthPt: viewport.width,
        heightPt: viewport.height,
        pageCount: pdf.numPages,
      });

      const containerWidth = containerRef.current?.clientWidth ?? 600;
      const baseScale = Math.min(containerWidth / viewport.width, 1.2);
      setScale(baseScale);

      const renderViewport = page.getViewport({ scale: baseScale * zoom });
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      canvas.width = renderViewport.width;
      canvas.height = renderViewport.height;
      await page.render({ canvas, canvasContext: ctx, viewport: renderViewport }).promise;
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load PDF');
    } finally {
      setLoading(false);
    }
  }, [file, onPageInfo, zoom]);

  useEffect(() => {
    void renderPage();
  }, [renderPage]);

  const effectiveScale = scale * zoom;
  const screenRect = pdfCropToScreenRect(crop, effectiveScale);

  const handleCropDrag = (_e: unknown, d: { x: number; y: number }) => {
    const next = screenRectToPdfCrop(
      { x: d.x, y: d.y, width: screenRect.width, height: screenRect.height },
      effectiveScale
    );
    onCropChange({ ...crop, ...next });
  };

  const handleCropResize = (
    _e: unknown,
    _dir: unknown,
    ref: HTMLElement,
    _delta: unknown,
    position: { x: number; y: number }
  ) => {
    const next = screenRectToPdfCrop(
      {
        x: position.x,
        y: position.y,
        width: ref.offsetWidth,
        height: ref.offsetHeight,
      },
      effectiveScale
    );
    onCropChange({ ...crop, ...next });
  };

  const handlePanStart = (e: React.MouseEvent) => {
    if (e.button !== 0 || e.altKey) return;
    panStart.current = { x: e.clientX, y: e.clientY, panX: pan.x, panY: pan.y };
  };

  const handlePanMove = (e: React.MouseEvent) => {
    if (!panStart.current) return;
    setPan({
      x: panStart.current.panX + (e.clientX - panStart.current.x),
      y: panStart.current.panY + (e.clientY - panStart.current.y),
    });
  };

  const handlePanEnd = () => {
    panStart.current = null;
  };

  if (!file) {
    return (
      <div className="flex h-96 items-center justify-center rounded-lg border bg-gray-50 text-sm text-gray-400">
        Upload a PDF to preview the first page
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => setZoom((z) => Math.max(0.5, z - 0.1))}
          className="rounded border px-2 py-1 text-sm hover:bg-gray-50"
        >
          −
        </button>
        <span className="text-xs text-gray-500">{Math.round(zoom * 100)}%</span>
        <button
          type="button"
          onClick={() => setZoom((z) => Math.min(3, z + 0.1))}
          className="rounded border px-2 py-1 text-sm hover:bg-gray-50"
        >
          +
        </button>
        <button
          type="button"
          onClick={() => {
            setZoom(1);
            setPan({ x: 0, y: 0 });
          }}
          className="rounded border px-2 py-1 text-xs hover:bg-gray-50"
        >
          Reset view
        </button>
      </div>

      <div
        ref={containerRef}
        className="relative max-h-[520px] overflow-auto rounded-lg border bg-gray-100"
        onMouseDown={handlePanStart}
        onMouseMove={handlePanMove}
        onMouseUp={handlePanEnd}
        onMouseLeave={handlePanEnd}
      >
        {loading && (
          <div className="absolute inset-0 z-10 flex items-center justify-center bg-white/80 text-sm">
            Loading PDF…
          </div>
        )}
        {error && (
          <div className="p-4 text-sm text-red-600">{error}</div>
        )}
        <div
          className="relative inline-block"
          style={{ transform: `translate(${pan.x}px, ${pan.y}px)` }}
        >
          <canvas ref={canvasRef} className="block" />
          {!loading && !error && (
            <Rnd
              size={{ width: screenRect.width, height: screenRect.height }}
              position={{ x: screenRect.x, y: screenRect.y }}
              onDragStop={handleCropDrag}
              onResizeStop={handleCropResize}
              bounds="parent"
              minWidth={20}
              minHeight={20}
              className="border-2 border-blue-500 bg-blue-500/10"
            >
              <div className="pointer-events-none absolute -top-6 left-0 whitespace-nowrap text-xs font-medium text-blue-700">
                {ptToMm(crop.width).toFixed(1)} × {ptToMm(crop.height).toFixed(1)} mm
              </div>
            </Rnd>
          )}
        </div>
      </div>

      <p className="text-xs text-gray-500">
        Crop: X {ptToMm(crop.left).toFixed(1)} mm, Y {ptToMm(crop.top).toFixed(1)} mm ·{' '}
        {ptToMm(crop.width).toFixed(1)} × {ptToMm(crop.height).toFixed(1)} mm (stored in PDF points)
      </p>
    </div>
  );
}
