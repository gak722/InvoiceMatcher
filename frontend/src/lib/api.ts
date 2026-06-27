/**
 * API client module.
 *
 * All backend calls go through this module so that base URL, auth headers
 * (Phase 2), and error handling are centralised.
 */

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export class ApiError extends Error {
  status: number;
  code?: string;
  requestId?: string;

  constructor(status: number, body: Record<string, unknown>) {
    const message =
      (body?.detail as string) ??
      (body?.error as Record<string, unknown>)?.message as string ??
      `HTTP ${status}`;
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = (body?.error as Record<string, unknown>)?.code as string;
    this.requestId = (body?.error as Record<string, unknown>)
      ?.request_id as string;
  }
}

export async function api<T = unknown>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!res.ok) {
    let body: Record<string, unknown> = {};
    try {
      body = (await res.json()) as Record<string, unknown>;
    } catch {
      // ignore parse errors on non-JSON responses
    }
    throw new ApiError(res.status, body);
  }

  return res.json() as Promise<T>;
}

export async function apiBlob(
  path: string,
  options?: RequestInit
): Promise<Blob> {
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      ...options?.headers,
    },
  });

  if (!res.ok) {
    let body: Record<string, unknown> = {};
    try {
      body = (await res.json()) as Record<string, unknown>;
    } catch {
      // ignore parse errors on non-JSON responses
    }
    throw new ApiError(res.status, body);
  }

  return res.blob();
}

// ── Health ──────────────────────────────────────────────────────

export interface HealthResponse {
  status: string;
  version: string;
  database: string;
}

export function getHealth(): Promise<HealthResponse> {
  return api<HealthResponse>('/api/health');
}

// ── Requests ────────────────────────────────────────────────────

export interface RequestCreate {
  name?: string | null;
}

export interface RequestResponse {
  id: string;
  name: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface RequestListItem {
  id: string;
  name: string | null;
  status: string;
  order_file_name: string | null;
  pdf_count: number;
  has_results: boolean;
  created_at: string;
  updated_at: string;
}

export interface RequestListResponse {
  items: RequestListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface PDFItem {
  id: string;
  file_name: string;
  page_count: number | null;
  created_at: string;
}

export interface RequestResultSummary {
  missing_count: number;
  extra_count: number;
}

export interface RequestDetailResponse {
  id: string;
  name: string | null;
  status: string;
  order_file_name: string | null;
  order_file_path: string | null;
  error_message: string | null;
  pdfs: PDFItem[];
  has_results: boolean;
  result_summary: RequestResultSummary | null;
  created_at: string;
  updated_at: string;
}

export function createRequest(data?: RequestCreate): Promise<RequestResponse> {
  return api<RequestResponse>('/api/requests', {
    method: 'POST',
    body: JSON.stringify(data ?? {}),
  });
}

export function listRequests(
  page = 1,
  pageSize = 20
): Promise<RequestListResponse> {
  return api<RequestListResponse>(
    `/api/requests?page=${page}&page_size=${pageSize}`
  );
}

export function getRequestDetail(
  id: string
): Promise<RequestDetailResponse> {
  return api<RequestDetailResponse>(`/api/requests/${id}`);
}

export function deleteRequest(id: string): Promise<void> {
  return api<void>(`/api/requests/${id}`, { method: 'DELETE' });
}

// ── Orders ──────────────────────────────────────────────────────

export interface OrderUploadResponse {
  request_id: string;
  order_file_name: string;
  row_count: number;
  columns: string[];
}

export interface OrderPreviewResponse {
  columns: string[];
  rows: Record<string, unknown>[];
  total_rows: number;
  preview_limit: number;
}

export function uploadOrderFile(
  requestId: string,
  file: File,
  orderIdColumn = 'Order Id',
  onProgress?: (pct: number) => void
): Promise<OrderUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('order_id_column', orderIdColumn);

  // Use XMLHttpRequest for progress tracking
  if (onProgress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', `${BASE}/api/requests/${requestId}/orders`);
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100));
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText));
        } else {
          let body: Record<string, unknown> = {};
          try { body = JSON.parse(xhr.responseText); } catch { /* ignore */ }
          reject(new ApiError(xhr.status, body));
        }
      };
      xhr.onerror = () => reject(new Error('Network error'));
      xhr.send(formData);
    });
  }

  // No progress needed — use standard fetch
  return api<OrderUploadResponse>(`/api/requests/${requestId}/orders`, {
    method: 'POST',
    body: formData,
    headers: {}, // Let fetch set content-type for FormData
  });
}

export function downloadOrderFile(requestId: string): Promise<Blob> {
  return apiBlob(`/api/requests/${requestId}/orders`);
}

export function previewOrderData(
  requestId: string
): Promise<OrderPreviewResponse> {
  return api<OrderPreviewResponse>(`/api/requests/${requestId}/orders/preview`);
}

// ── PDFs ────────────────────────────────────────────────────────

export interface PDFUploadItem {
  id: string;
  file_name: string;
  page_count: number;
  file_path: string;
  created_at: string;
}

export interface PDFUploadFailed {
  file_name: string;
  reason: string;
}

export interface PDFUploadResponse {
  uploaded: PDFUploadItem[];
  failed: PDFUploadFailed[];
}

export interface PDFListItem {
  id: string;
  file_name: string;
  page_count: number | null;
  size_bytes: number | null;
  created_at: string;
}

export interface PDFListResponse {
  items: PDFListItem[];
}

export function uploadPDFs(
  requestId: string,
  files: File[],
  onProgress?: (pct: number) => void
): Promise<PDFUploadResponse> {
  const formData = new FormData();
  files.forEach((f) => formData.append('files', f));

  if (onProgress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', `${BASE}/api/requests/${requestId}/pdfs`);
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100));
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText));
        } else {
          let body: Record<string, unknown> = {};
          try { body = JSON.parse(xhr.responseText); } catch { /* ignore */ }
          reject(new ApiError(xhr.status, body));
        }
      };
      xhr.onerror = () => reject(new Error('Network error'));
      xhr.send(formData);
    });
  }

  return api<PDFUploadResponse>(`/api/requests/${requestId}/pdfs`, {
    method: 'POST',
    body: formData,
    headers: {},
  });
}

export function listPDFs(requestId: string): Promise<PDFListResponse> {
  return api<PDFListResponse>(`/api/requests/${requestId}/pdfs`);
}

export function downloadPDF(
  requestId: string,
  pdfId: string
): Promise<Blob> {
  return apiBlob(`/api/requests/${requestId}/pdfs/${pdfId}/download`);
}

// ── Analysis ────────────────────────────────────────────────────

export interface AnalysisSummary {
  order_count: number;
  pdf_page_count: number;
  matched_count: number;
  missing_count: number;
  extra_count: number;
  unparsed_pages: number;
}

export interface AnalysisResponse {
  request_id: string;
  status: string;
  summary: AnalysisSummary;
  duration_ms: number;
}

export interface MissingResultItem {
  order_id: string;
  created_at: string;
}

export interface ExtraResultItem {
  order_id: string;
  pdf_file_name: string;
  page_number: number;
  pdf_page_id: string;
  created_at: string;
}

export interface ResultsResponse {
  type: 'missing_in_pdf' | 'extra_in_pdf';
  items: MissingResultItem[] | ExtraResultItem[];
  total: number;
  page: number;
  page_size: number;
}

export function runAnalysis(requestId: string): Promise<AnalysisResponse> {
  return api<AnalysisResponse>(`/api/requests/${requestId}/analyze`, {
    method: 'POST',
  });
}

export function getResults(
  requestId: string,
  type: 'missing_in_pdf' | 'extra_in_pdf',
  page = 1,
  pageSize = 50
): Promise<ResultsResponse> {
  return api<ResultsResponse>(
    `/api/requests/${requestId}/results?type=${type}&page=${page}&page_size=${pageSize}`
  );
}

// ── Export ──────────────────────────────────────────────────────

export function exportMissingCsv(requestId: string): Promise<Blob> {
  return apiBlob(`/api/requests/${requestId}/export/missing`);
}

export function exportExtraZip(requestId: string): Promise<Blob> {
  return apiBlob(`/api/requests/${requestId}/export/extra`);
}
