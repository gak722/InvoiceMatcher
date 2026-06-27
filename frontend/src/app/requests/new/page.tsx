'use client';

import { useRouter } from 'next/navigation';
import { useCallback, useState } from 'react';
import {
  createRequest,
  uploadOrderFile,
  uploadPDFs,
} from '@/lib/api';
import DropZone from '@/components/DropZone';

type Step = 'create' | 'order' | 'pdfs' | 'done';

export default function NewRequestWizard() {
  const router = useRouter();
  const [step, setStep] = useState<Step>('create');
  const [requestId, setRequestId] = useState<string | null>(null);
  const [requestName, setRequestName] = useState('');
  const [creating, setCreating] = useState(false);
  const [orderFile, setOrderFile] = useState<File | null>(null);
  const [orderProgress, setOrderProgress] = useState(0);
  const [uploadingOrder, setUploadingOrder] = useState(false);
  const [pdfFiles, setPdfFiles] = useState<File[]>([]);
  const [pdfProgress, setPdfProgress] = useState(0);
  const [uploadingPdfs, setUploadingPdfs] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCreate = useCallback(async () => {
    setCreating(true);
    setError(null);
    try {
      const resp = await createRequest(requestName ? { name: requestName } : undefined);
      setRequestId(resp.id);
      setStep('order');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create request');
    } finally {
      setCreating(false);
    }
  }, [requestName]);

  const handleOrderFiles = useCallback(
    async (files: File[]) => {
      const file = files[0];
      if (!file || !requestId) return;
      setOrderFile(file);
      setUploadingOrder(true);
      setError(null);
      setOrderProgress(0);
      try {
        await uploadOrderFile(requestId, file, 'Order Id', setOrderProgress);
        setStep('pdfs');
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to upload order file');
      } finally {
        setUploadingOrder(false);
      }
    },
    [requestId]
  );

  const handlePdfFiles = useCallback(
    async (files: File[]) => {
      if (!requestId || files.length === 0) return;
      setPdfFiles((prev) => [...prev, ...files]);
    },
    [requestId]
  );

  const handleUploadPdfs = useCallback(async () => {
    if (!requestId || pdfFiles.length === 0) return;
    setUploadingPdfs(true);
    setError(null);
    setPdfProgress(0);
    try {
      const resp = await uploadPDFs(requestId, pdfFiles, setPdfProgress);
      if (resp.failed.length > 0) {
        setError(`${resp.failed.length} PDF(s) failed: ${resp.failed.map((f) => f.file_name).join(', ')}`);
      }
      setStep('done');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload PDFs');
    } finally {
      setUploadingPdfs(false);
    }
  }, [requestId, pdfFiles]);

  const removePdf = (index: number) => {
    setPdfFiles((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="mx-auto max-w-2xl">
      {/* Steps indicator */}
      <div className="mb-8 flex items-center justify-center gap-2 text-sm">
        {(['create', 'order', 'pdfs', 'done'] as Step[]).map((s, i) => {
          const currentIdx = ['create', 'order', 'pdfs', 'done'].indexOf(step);
          const stepIdx = ['create', 'order', 'pdfs', 'done'].indexOf(s);
          const isComplete = stepIdx < currentIdx;
          const isCurrent = s === step;
          return (
            <div key={s} className="flex items-center gap-2">
              {i > 0 && <span className="text-gray-300">—</span>}
              <span
                className={`flex h-7 w-7 items-center justify-center rounded-full text-xs font-medium ${
                  isComplete
                    ? 'bg-green-500 text-white'
                    : isCurrent
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-200 text-gray-500'
                }`}
              >
                {isComplete ? '✓' : i + 1}
              </span>
              <span
                className={
                  isCurrent ? 'font-medium text-gray-900' : 'text-gray-500'
                }
              >
                {s === 'create'
                  ? 'Create'
                  : s === 'order'
                    ? 'Order File'
                    : s === 'pdfs'
                      ? 'Invoice PDFs'
                      : 'Done'}
              </span>
            </div>
          );
        })}
      </div>

      {/* Error */}
      {error && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Step: Create */}
      {step === 'create' && (
        <div className="rounded-lg border bg-white p-6 shadow-sm">
          <h3 className="mb-4 text-lg font-medium">Create a New Request</h3>
          <div className="space-y-4">
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-gray-700">
                Request Name (optional)
              </label>
              <input
                id="name"
                type="text"
                value={requestName}
                onChange={(e) => setRequestName(e.target.value)}
                placeholder="e.g. January 2025 Reconciliation"
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
            </div>
            <button
              type="button"
              onClick={handleCreate}
              disabled={creating}
              className="rounded-md bg-blue-600 px-6 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {creating ? 'Creating…' : 'Create Request'}
            </button>
          </div>
        </div>
      )}

      {/* Step: Order File */}
      {step === 'order' && (
        <div className="rounded-lg border bg-white p-6 shadow-sm">
          <h3 className="mb-4 text-lg font-medium">Upload Order File</h3>
          <p className="mb-4 text-sm text-gray-500">
            Upload a CSV or Excel file containing order IDs.
          </p>
          <DropZone
            accept=".csv,.xlsx,.xls"
            label="Drop order file here or click to browse"
            disabled={uploadingOrder}
            onFiles={handleOrderFiles}
          />
          {uploadingOrder && (
            <div className="mt-4">
              <div className="mb-1 flex justify-between text-xs text-gray-500">
                <span>Uploading…</span>
                <span>{orderProgress}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-gray-200">
                <div
                  className="h-full rounded-full bg-blue-500 transition-all"
                  style={{ width: `${orderProgress}%` }}
                />
              </div>
            </div>
          )}
        </div>
      )}

      {/* Step: PDFs */}
      {step === 'pdfs' && (
        <div className="rounded-lg border bg-white p-6 shadow-sm">
          <h3 className="mb-4 text-lg font-medium">Upload Invoice PDFs</h3>
          <p className="mb-4 text-sm text-gray-500">
            Drag and drop invoice PDF files. You can add multiple files at once.
          </p>
          <DropZone
            accept=".pdf"
            multiple
            label="Drop PDF files here or click to browse"
            disabled={uploadingPdfs}
            onFiles={handlePdfFiles}
          />

          {/* Selected files */}
          {pdfFiles.length > 0 && (
            <div className="mt-4 space-y-2">
              <p className="text-xs font-medium text-gray-500">
                {pdfFiles.length} file(s) selected
              </p>
              {pdfFiles.map((f, i) => (
                <div
                  key={`${f.name}-${i}`}
                  className="flex items-center justify-between rounded border px-3 py-2 text-sm"
                >
                  <span className="truncate text-gray-700">{f.name}</span>
                  <button
                    type="button"
                    onClick={() => removePdf(i)}
                    className="ml-2 shrink-0 text-red-500 hover:text-red-700"
                    disabled={uploadingPdfs}
                  >
                    ✕
                  </button>
                </div>
              ))}
              <button
                type="button"
                onClick={handleUploadPdfs}
                disabled={uploadingPdfs}
                className="mt-3 rounded-md bg-blue-600 px-6 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {uploadingPdfs
                  ? `Uploading… ${pdfProgress}%`
                  : `Upload ${pdfFiles.length} PDF(s)`}
              </button>
              {uploadingPdfs && (
                <div className="mt-2">
                  <div className="h-2 overflow-hidden rounded-full bg-gray-200">
                    <div
                      className="h-full rounded-full bg-blue-500 transition-all"
                      style={{ width: `${pdfProgress}%` }}
                    />
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Step: Done */}
      {step === 'done' && (
        <div className="rounded-lg border bg-white p-8 text-center shadow-sm">
          <svg
            className="mx-auto mb-4 h-12 w-12 text-green-500"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          <h3 className="mb-2 text-lg font-medium">Request Created!</h3>
          <p className="mb-6 text-sm text-gray-500">
            Your request has been set up. You can now run analysis to reconcile orders
            against invoice PDFs.
          </p>
          <div className="flex justify-center gap-4">
            <button
              type="button"
              onClick={() => router.push(`/requests/${requestId}`)}
              className="rounded-md bg-blue-600 px-6 py-2 text-sm font-medium text-white hover:bg-blue-700"
            >
              View Request Details
            </button>
            <button
              type="button"
              onClick={() => router.push('/')}
              className="rounded-md border border-gray-300 px-6 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Back to Dashboard
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
