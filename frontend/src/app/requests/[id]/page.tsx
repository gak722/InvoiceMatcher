'use client';

import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  deleteRequest,
  downloadOrderFile,
  downloadPDF,
  exportExtraZip,
  exportMissingCsv,
  getAnalysisStatus,
  getRequestDetail,
  getResults,
  previewOrderData,
  RequestDetailResponse,
  runAnalysis,
  ResultsResponse,
  type AnalysisStatusResponse,
} from '@/lib/api';
import { useAuth } from '@/lib/auth-context';
import ConfirmModal from '@/components/ConfirmModal';
import StatusBadge from '@/components/StatusBadge';

type Tab = 'order' | 'pdfs' | 'missing' | 'extra';

export default function RequestDetail() {
  const params = useParams();
  const router = useRouter();
  const { isAuthenticated, initialising, isAdmin, isAnalystOrAbove, token } = useAuth();
  const id = params.id as string;

  const [detail, setDetail] = useState<RequestDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Tabs
  const [tab, setTab] = useState<Tab>('order');

  // Order preview
  const [orderPreview, setOrderPreview] = useState<{
    columns: string[];
    rows: Record<string, unknown>[];
    total_rows: number;
    preview_limit: number;
  } | null>(null);
  const [orderPreviewLoading, setOrderPreviewLoading] = useState(false);

  // PDFs
  const [pdfDownloading, setPdfDownloading] = useState<string | null>(null);

  // Analysis — async with progress polling
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [analysisProgress, setAnalysisProgress] = useState<{
    phase: string;
    percent: number;
  } | null>(null);
  const pollTimer = useRef<ReturnType<typeof setInterval> | null>(null);

  // Results
  const [missingResults, setMissingResults] = useState<ResultsResponse | null>(null);
  const [extraResults, setExtraResults] = useState<ResultsResponse | null>(null);
  const [resultsLoading, setResultsLoading] = useState(false);

  // Delete
  const [showDelete, setShowDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const fetchDetail = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getRequestDetail(id);
      setDetail(data);
      // Set initial tab based on available data
      if (data.has_results) {
        setTab('missing');
      } else if (data.pdfs.length > 0) {
        setTab('pdfs');
      } else if (data.order_file_name) {
        setTab('order');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load request');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchDetail();
  }, [fetchDetail]);

  // Auth guard
  useEffect(() => {
    if (!initialising && !isAuthenticated) {
      router.replace('/login');
    }
  }, [initialising, isAuthenticated, router]);

  // Load order preview
  const loadOrderPreview = useCallback(async () => {
    if (orderPreview || orderPreviewLoading) return;
    setOrderPreviewLoading(true);
    try {
      const data = await previewOrderData(id);
      setOrderPreview(data);
    } catch {
      // silently fail
    } finally {
      setOrderPreviewLoading(false);
    }
  }, [id, orderPreview, orderPreviewLoading]);

  useEffect(() => {
    if (tab === 'order' && detail?.order_file_name) {
      loadOrderPreview();
    }
  }, [tab, detail?.order_file_name, loadOrderPreview]);

  // Load results
  const loadResults = useCallback(
    async (type: 'missing_in_pdf' | 'extra_in_pdf') => {
      setResultsLoading(true);
      try {
        const data = await getResults(id, type, 1, 100);
        if (type === 'missing_in_pdf') setMissingResults(data);
        else setExtraResults(data);
      } catch {
        // silently fail
      } finally {
        setResultsLoading(false);
      }
    },
    [id]
  );

  useEffect(() => {
    if (tab === 'missing' && detail?.has_results && !missingResults) {
      loadResults('missing_in_pdf');
    }
    if (tab === 'extra' && detail?.has_results && !extraResults) {
      loadResults('extra_in_pdf');
    }
  }, [tab, detail?.has_results, missingResults, extraResults, loadResults]);

  // ── Analysis (async with progress polling) ──────────────────

  // Cleanup poll timer on unmount
  useEffect(() => {
    return () => {
      if (pollTimer.current) clearInterval(pollTimer.current);
    };
  }, []);

  const startPolling = useCallback(
    (jobId: string) => {
      if (pollTimer.current) clearInterval(pollTimer.current);

      pollTimer.current = setInterval(async () => {
        try {
          const status = await getAnalysisStatus(id);

          if (status.progress) {
            setAnalysisProgress({
              phase: status.progress.phase,
              percent: status.progress.percent,
            });
          }

          // Terminal states
          if (status.status === 'completed' || status.status === 'failed') {
            if (pollTimer.current) clearInterval(pollTimer.current);
            pollTimer.current = null;
            setAnalyzing(false);

            if (status.status === 'failed') {
              setAnalysisError(status.error_message || 'Analysis failed');
              setAnalysisProgress(null);
            } else {
              setAnalysisProgress(null);
              // Refresh detail and results
              const data = await getRequestDetail(id);
              setDetail(data);
              setMissingResults(null);
              setExtraResults(null);
              setTab('missing');
            }
          }
        } catch {
          // Poll errors are non-fatal — keep trying
        }
      }, 2000);
    },
    [id]
  );

  // Run analysis — non-blocking with progress polling
  const handleAnalyze = useCallback(async () => {
    setAnalyzing(true);
    setAnalysisError(null);
    setAnalysisProgress({ phase: 'queued', percent: 0 });
    try {
      const result = await runAnalysis(id);
      // result now contains { message, job_id, request_id }
      if ((result as unknown as Record<string, unknown>).job_id) {
        startPolling((result as unknown as Record<string, unknown>).job_id as string);
      } else {
        // Legacy sync path — shouldn't happen but handle gracefully
        const data = await getRequestDetail(id);
        setDetail(data);
        setMissingResults(null);
        setExtraResults(null);
        setTab('missing');
        setAnalyzing(false);
      }
    } catch (err) {
      setAnalysisError(err instanceof Error ? err.message : 'Analysis failed');
      setAnalyzing(false);
      setAnalysisProgress(null);
    }
  }, [id, startPolling]);

  // Delete
  const handleDelete = useCallback(async () => {
    setDeleting(true);
    try {
      await deleteRequest(id);
      router.push('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed');
      setShowDelete(false);
    } finally {
      setDeleting(false);
    }
  }, [id, router]);

  // Download order
  const handleDownloadOrder = useCallback(async () => {
    try {
      const blob = await downloadOrderFile(id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = detail?.order_file_name || 'order.csv';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Download failed');
    }
  }, [id, detail]);

  // Download PDF
  const handleDownloadPdf = useCallback(
    async (pdfId: string, fileName: string) => {
      setPdfDownloading(pdfId);
      try {
        const blob = await downloadPDF(id, pdfId);
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = fileName;
        a.click();
        URL.revokeObjectURL(url);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Download failed');
      } finally {
        setPdfDownloading(null);
      }
    },
    [id]
  );

  // Export
  const handleExportMissing = useCallback(async () => {
    try {
      const blob = await exportMissingCsv(id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `missing_${id.slice(0, 8)}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Export failed');
    }
  }, [id]);

  const handleExportExtra = useCallback(async () => {
    try {
      const blob = await exportExtraZip(id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `extra_pages_${id.slice(0, 8)}.zip`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Export failed');
    }
  }, [id]);

  // Initialising
  if (initialising) {
    return (
      <div className="rounded-lg border bg-white p-12 text-center text-gray-500">
        Loading…
      </div>
    );
  }

  if (!isAuthenticated) return null;

  // Loading / Error
  if (loading) {
    return (
      <div className="rounded-lg border bg-white p-12 text-center text-gray-500">
        Loading request…
      </div>
    );
  }

  if (error && !detail) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-center text-red-700">
        <p>{error}</p>
        <button
          type="button"
          onClick={fetchDetail}
          className="mt-3 text-sm underline"
        >
          Retry
        </button>
        <br />
        <Link href="/" className="mt-2 inline-block text-sm text-blue-600 underline">
          Back to Dashboard
        </Link>
      </div>
    );
  }

  if (!detail) return null;

  const canAnalyze =
    detail.order_file_name && detail.pdfs.length > 0 && detail.status !== 'processing';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="rounded-lg border bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-3">
              <h2 className="truncate text-xl font-semibold">
                {detail.name || detail.id.slice(0, 8)}
              </h2>
              <StatusBadge status={detail.status} />
            </div>
            <p className="mt-1 text-xs text-gray-400 font-mono">{detail.id}</p>
            <p className="mt-2 text-sm text-gray-500">
              Created {new Date(detail.created_at).toLocaleString()}
              {detail.updated_at !== detail.created_at &&
                ` · Updated ${new Date(detail.updated_at).toLocaleString()}`}
            </p>
          </div>

          <div className="flex shrink-0 gap-2">
            {/* Run Analysis — analysts & admins only */}
            {isAnalystOrAbove && (
              <button
                type="button"
                onClick={handleAnalyze}
                disabled={!canAnalyze || analyzing}
                className={`rounded-md px-4 py-2 text-sm font-medium text-white disabled:opacity-50 ${
                  analyzing
                    ? 'bg-blue-400 cursor-wait'
                    : canAnalyze
                      ? 'bg-blue-600 hover:bg-blue-700'
                      : 'bg-gray-400 cursor-not-allowed'
                }`}
                title={
                  !detail.order_file_name
                    ? 'Missing order file'
                    : detail.pdfs.length === 0
                      ? 'Missing PDF files'
                      : detail.status === 'processing'
                        ? 'Analysis in progress'
                        : 'Run analysis'
                }
              >
                {analyzing ? (
                  <span className="flex items-center gap-2">
                    <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24">
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                        fill="none"
                      />
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                      />
                    </svg>
                    {analysisProgress
                      ? `${analysisProgress.phase} ${analysisProgress.percent}%`
                      : 'Analyzing…'}
                  </span>
                ) : (
                  'Run Analysis'
                )}
              </button>
            )}

            {/* Delete — admins only */}
            {isAdmin && (
              <button
                type="button"
                onClick={() => setShowDelete(true)}
                className="rounded-md border border-red-300 px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50"
              >
                Delete
              </button>
            )}
          </div>
        </div>

        {/* Analysis error */}
        {analysisError && (
          <div className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {analysisError}
          </div>
        )}

        {/* Analysis progress bar */}
        {analysisProgress && (
          <div className="mt-4">
            <div className="flex items-center justify-between text-sm text-gray-600">
              <span className="capitalize">{analysisProgress.phase}</span>
              <span>{analysisProgress.percent}%</span>
            </div>
            <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-gray-200">
              <div
                className="h-full rounded-full bg-blue-500 transition-all duration-500"
                style={{ width: `${analysisProgress.percent}%` }}
              />
            </div>
          </div>
        )}

        {/* Summary counts */}
        {detail.has_results && detail.result_summary && (
          <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-2">
            <SummaryCard label="Missing in PDF" value={detail.result_summary.missing_count} variant="warn" />
            <SummaryCard label="Extra Pages" value={detail.result_summary.extra_count} variant="warn" />
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="overflow-hidden rounded-lg border bg-white shadow-sm">
        <div className="flex border-b bg-gray-50">
          <TabButton
            active={tab === 'order'}
            onClick={() => setTab('order')}
            label="Order Data"
            badge={detail.order_file_name ? '✓' : undefined}
          />
          <TabButton
            active={tab === 'pdfs'}
            onClick={() => setTab('pdfs')}
            label="Invoice PDFs"
            badge={detail.pdfs.length > 0 ? String(detail.pdfs.length) : undefined}
          />
          <TabButton
            active={tab === 'missing'}
            onClick={() => setTab('missing')}
            label="Missing Order IDs"
            disabled={!detail.has_results}
            badge={
              detail.has_results && detail.result_summary
                ? String(detail.result_summary.missing_count)
                : undefined
            }
          />
          <TabButton
            active={tab === 'extra'}
            onClick={() => setTab('extra')}
            label="Extra PDF Pages"
            disabled={!detail.has_results}
            badge={
              detail.has_results && detail.result_summary
                ? String(detail.result_summary.extra_count)
                : undefined
            }
          />
        </div>

        <div className="p-6">
          {/* Order Data Tab */}
          {tab === 'order' && (
            <div>
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-base font-medium">Order Data</h3>
                {detail.order_file_name && (
                  <button
                    type="button"
                    onClick={handleDownloadOrder}
                    className="text-sm text-blue-600 hover:text-blue-800"
                  >
                    Download Original File
                  </button>
                )}
              </div>

              {!detail.order_file_name && (
                <p className="text-sm text-gray-500">No order file uploaded yet.</p>
              )}

              {orderPreviewLoading && (
                <p className="text-sm text-gray-500">Loading preview…</p>
              )}

              {orderPreview && orderPreview.columns.length > 0 && (
                <div>
                  <p className="mb-2 text-xs text-gray-500">
                    Showing up to {orderPreview.preview_limit} of {orderPreview.total_rows} rows
                  </p>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b bg-gray-50">
                          {orderPreview.columns.map((col) => (
                            <th key={col} className="whitespace-nowrap px-3 py-2 font-medium text-gray-600">
                              {col}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y">
                        {orderPreview.rows.slice(0, 50).map((row, i) => (
                          <tr key={i} className="hover:bg-gray-50">
                            {orderPreview.columns.map((col) => (
                              <td key={col} className="whitespace-nowrap px-3 py-1.5 text-gray-700">
                                {String(row[col] ?? '')}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {orderPreview.total_rows > orderPreview.preview_limit && (
                    <p className="mt-2 text-xs text-gray-500">
                      … and {orderPreview.total_rows - orderPreview.preview_limit} more rows
                    </p>
                  )}
                </div>
              )}
            </div>
          )}

          {/* PDFs Tab */}
          {tab === 'pdfs' && (
            <div>
              <h3 className="mb-4 text-base font-medium">
                Invoice PDFs ({detail.pdfs.length})
              </h3>
              {detail.pdfs.length === 0 && (
                <p className="text-sm text-gray-500">No PDFs uploaded yet.</p>
              )}
              {detail.pdfs.length > 0 && (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                        <th className="px-3 py-2 font-medium">File Name</th>
                        <th className="px-3 py-2 font-medium">Pages</th>
                        <th className="px-3 py-2 font-medium">Uploaded</th>
                        <th className="px-3 py-2 font-medium" />
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {detail.pdfs.map((pdf) => (
                        <tr key={pdf.id} className="hover:bg-gray-50">
                          <td className="px-3 py-2 font-mono text-xs text-gray-700">
                            {pdf.file_name}
                          </td>
                          <td className="px-3 py-2 text-gray-600">
                            {pdf.page_count ?? '?'}
                          </td>
                          <td className="px-3 py-2 text-gray-500">
                            {new Date(pdf.created_at).toLocaleDateString()}
                          </td>
                          <td className="px-3 py-2">
                            <button
                              type="button"
                              onClick={() => handleDownloadPdf(pdf.id, pdf.file_name)}
                              disabled={pdfDownloading === pdf.id}
                              className="text-sm text-blue-600 hover:text-blue-800 disabled:opacity-50"
                            >
                              {pdfDownloading === pdf.id ? 'Downloading…' : 'Download'}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* Missing Tab */}
          {tab === 'missing' && (
            <div>
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-base font-medium">Missing Order IDs</h3>
                {detail.has_results && (
                  <button
                    type="button"
                    onClick={handleExportMissing}
                    className="text-sm text-blue-600 hover:text-blue-800"
                  >
                    Export CSV
                  </button>
                )}
              </div>

              {!detail.has_results && (
                <p className="text-sm text-gray-500">
                  Run analysis first to see results.
                </p>
              )}

              {resultsLoading && (
                <p className="text-sm text-gray-500">Loading results…</p>
              )}

              {missingResults && (
                <div>
                  <p className="mb-2 text-xs text-gray-500">
                    {missingResults.total} order ID(s) found in order file but not in any PDF
                  </p>
                  {missingResults.items.length === 0 ? (
                    <p className="text-sm text-green-600">
                      No missing order IDs — all orders matched!
                    </p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-sm">
                        <thead>
                          <tr className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                            <th className="px-3 py-2 font-medium">Order ID</th>
                            <th className="px-3 py-2 font-medium">Found At</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y font-mono text-xs">
                          {(missingResults.items as { order_id: string; created_at: string }[]).map(
                            (item, i) => (
                              <tr key={i} className="hover:bg-gray-50">
                                <td className="px-3 py-2 text-red-700">{item.order_id}</td>
                                <td className="px-3 py-2 text-gray-500">
                                  {new Date(item.created_at).toLocaleString()}
                                </td>
                              </tr>
                            )
                          )}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Extra Tab */}
          {tab === 'extra' && (
            <div>
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-base font-medium">Extra PDF Pages</h3>
                {detail.has_results && (
                  <button
                    type="button"
                    onClick={handleExportExtra}
                    className="text-sm text-blue-600 hover:text-blue-800"
                  >
                    Export ZIP
                  </button>
                )}
              </div>

              {!detail.has_results && (
                <p className="text-sm text-gray-500">
                  Run analysis first to see results.
                </p>
              )}

              {resultsLoading && (
                <p className="text-sm text-gray-500">Loading results…</p>
              )}

              {extraResults && (
                <div>
                  <p className="mb-2 text-xs text-gray-500">
                    {extraResults.total} PDF page(s) with order IDs not found in the order file
                  </p>
                  {extraResults.items.length === 0 ? (
                    <p className="text-sm text-green-600">
                      No extra pages — all PDF pages matched!
                    </p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-sm">
                        <thead>
                          <tr className="border-b bg-gray-50 text-xs uppercase text-gray-500">
                            <th className="px-3 py-2 font-medium">Order ID</th>
                            <th className="px-3 py-2 font-medium">File</th>
                            <th className="px-3 py-2 font-medium">Page</th>
                            <th className="px-3 py-2 font-medium">Found At</th>
                            <th className="px-3 py-2 font-medium">PDF</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y font-mono text-xs">
                          {(extraResults.items as {
                            order_id: string;
                            pdf_file_name: string;
                            page_number: number;
                            created_at: string;
                            pdf_page_id: string;
                          }[]).map((item, i) => {
                            const downloadUrl = `${process.env.NEXT_PUBLIC_API_URL || ''}/api/requests/${id}/export/extra/page/${item.pdf_page_id}`;
                            return (
                              <tr key={i} className="hover:bg-gray-50">
                                <td className="px-3 py-2 text-orange-700">{item.order_id}</td>
                                <td className="px-3 py-2 text-gray-700">{item.pdf_file_name}</td>
                                <td className="px-3 py-2 text-gray-600">{item.page_number}</td>
                                <td className="px-3 py-2 text-gray-500">
                                  {new Date(item.created_at).toLocaleString()}
                                </td>
                                <td className="px-3 py-2">
                                  <a
                                    href={downloadUrl}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="text-blue-600 hover:text-blue-800 hover:underline"
                                    onClick={(e) => {
                                      e.preventDefault();
                                      // Use token from auth context for auth header
                                      fetch(downloadUrl, {
                                        headers: { Authorization: `Bearer ${token}` },
                                      })
                                        .then((res) => {
                                          if (!res.ok) throw new Error('Download failed');
                                          return res.blob();
                                        })
                                        .then((blob) => {
                                          const url = URL.createObjectURL(blob);
                                          const a = document.createElement('a');
                                          a.href = url;
                                          a.download = `error_${item.order_id}.pdf`;
                                          document.body.appendChild(a);
                                          a.click();
                                          document.body.removeChild(a);
                                          URL.revokeObjectURL(url);
                                        })
                                        .catch((err) => {
                                          console.error('Download error', err);
                                        });
                                    }}
                                  >
                                    Download
                                  </a>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Delete confirmation */}
      <ConfirmModal
        open={showDelete}
        title="Delete Request"
        message={`Are you sure you want to delete this request? All associated data (order file, PDFs, and results) will be permanently removed.`}
        confirmLabel="Delete"
        variant="danger"
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setShowDelete(false)}
      />
    </div>
  );
}

// ── Sub-components ─────────────────────────────────────────────

function TabButton({
  active,
  onClick,
  label,
  badge,
  disabled,
}: {
  active: boolean;
  onClick: () => void;
  label: string;
  badge?: string;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors ${
        active
          ? 'border-b-2 border-blue-600 text-blue-600'
          : disabled
            ? 'cursor-not-allowed text-gray-400'
            : 'text-gray-600 hover:text-gray-900'
      }`}
    >
      {label}
      {badge !== undefined && (
        <span
          className={`rounded-full px-2 py-0.5 text-xs ${
            active ? 'bg-blue-100 text-blue-700' : 'bg-gray-200 text-gray-600'
          }`}
        >
          {badge}
        </span>
      )}
    </button>
  );
}

function SummaryCard({
  label,
  value,
  variant = 'default',
}: {
  label: string;
  value: number;
  variant?: 'default' | 'warn';
}) {
  return (
    <div className="rounded-lg border bg-white p-3">
      <p className="text-xs text-gray-500">{label}</p>
      <p
        className={`mt-1 text-2xl font-semibold ${
          variant === 'warn' && value > 0 ? 'text-red-600' : 'text-gray-900'
        }`}
      >
        {value}
      </p>
    </div>
  );
}
