/** Lazy-load PDF.js in the browser only (avoids SSR DOMMatrix errors). */

export async function loadPdfDocument(data: ArrayBuffer) {
  const pdfjs = await import('pdfjs-dist');
  if (typeof window !== 'undefined' && !pdfjs.GlobalWorkerOptions.workerSrc) {
    pdfjs.GlobalWorkerOptions.workerSrc = '/pdf.worker.min.mjs';
  }
  return pdfjs.getDocument({ data }).promise;
}
