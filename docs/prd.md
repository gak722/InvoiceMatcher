# Product Requirements Document (PRD)  
## Invoice-Order Reconciliation Platform  
### Version 1.0  

---

## 1. Overview

**Product Name:** *Invoice Matcher Pro*  
**Goal:** Build a full‑stack web application that allows users to upload order data (Excel/CSV) and invoice PDFs, link them via a request ID, visually browse the files, and run automated reconciliation. The system extracts order IDs from PDFs, compares them against the order list, flags discrepancies, and lets users view and export the results.

**Core Value:**  
- Eliminates manual cross‑checking of invoices against order records.  
- Provides a transparent, auditable trail of all uploads and matching results.  
- Offers a folder‑like explorer to manage files per request.  
- Enables easy identification of missing or extra invoices.

---

## 2. User Roles

| Role | Description |
|------|-------------|
| **Admin** | Full access: upload, delete, run analysis, export results, manage users (if needed). |
| **Analyst** | Can upload files, run analysis, view results, and export reports. |
| **Viewer** | Read‑only access to uploaded files and analysis results. |

*(Initial version will support a single admin user; multi‑user can be added later.)*

---

## 3. Functional Requirements

### 3.1 File Upload & Management
- **Upload Order File:**  
  - Accept `.xlsx`, `.xls`, and `.csv` formats.  
  - Validate file structure (must contain a column for order IDs).  
  - Assign a unique **request ID** (UUID) to the upload session.  
  - Store the file in cloud/object storage (e.g., AWS S3) with metadata linked to the request.

- **Upload Invoice PDFs:**  
  - Accept single or multiple PDF files (batch upload).  
  - Each PDF can contain multiple pages (invoices/parcel stickers).  
  - Associate all PDFs with the same request ID (user selects which request).  
  - Store the original PDF and also keep a copy for parsing.

- **Grouping by Request ID:**  
  - All files (one order file + multiple PDFs) belong to the same request.  
  - Each request has a unique ID, timestamp, user, and status (e.g., *Uploaded*, *Processing*, *Completed*, *Error*).

### 3.2 Data Import & Storage
- **Order Data Import:**  
  - Parse the Excel/CSV, extract relevant columns (order ID, customer, amount, etc.).  
  - Store each order row in a relational database (PostgreSQL) linked to the request ID.  
  - Handle large files (up to 50,000 rows) efficiently.

- **PDF Parsing & Extraction:**  
  - For each PDF page, extract text using `pdfplumber`.  
  - Apply a regex to capture the order ID (pattern: `(?:OD|0D)\d{18}`).  
  - Store the extracted order ID, page number, and PDF filename in the database.  
  - If an order ID cannot be extracted, flag the page for manual review.

### 3.3 Reconciliation / Matching Analysis
- **Run Analysis:**  
  - User clicks “Analyze” for a given request.  
  - System compares the set of order IDs from the Excel/CSV against the set extracted from all PDF pages.  
  - Two categories of mismatches are computed:
    - **Missing in PDF:** order IDs present in Excel but not found on any PDF page.
    - **Extra in PDF:** order IDs found on PDF pages but not present in Excel.
  - Store the mismatch results in the database (with page references).

- **Results Storage:**  
  - For each mismatch, store: request ID, order ID, status (`missing` or `extra`), PDF page number (if extra), and timestamp.

### 3.4 File Explorer – Folder‑Like Navigation
- **Request List View:**  
  - Show all requests as folders (by request ID or custom name).  
  - Display metadata: upload date, status, file count, analysis status.

- **Request Detail View (inside a request):**  
  - Show two sections:  
    - **Order File:** view the uploaded order file (link to download).  
    - **Invoice PDFs:** list all uploaded PDFs with their names, size, and upload date.  
  - Provide a button to **Run Analysis** for that request.

- **Result Explorer (after analysis):**  
  - Show a new folder/table: **Reconciliation Results**.  
  - Display two tabs:  
    - *Missing Order IDs* (list with export option).  
    - *Extra PDF Pages* (list with page numbers and a preview/download option for each page).  
  - Extra pages can be downloaded individually or as a combined PDF.

### 3.5 Export & Reporting
- **Export Missing IDs:**  
  - Download as CSV/Excel containing all missing order IDs and associated request metadata.
- **Export Extra Pages:**  
  - Download a ZIP file containing all extra PDF pages (each saved as `error_<OrderID>.pdf`), or a single PDF with all extra pages.

### 3.6 User Interface
- **Web‑based UI** (React / Next.js) with a clean dashboard.  
- **Drag‑and‑drop** file upload for ease.  
- **Progress indicators** for file uploads and analysis.  
- **Notification** when analysis completes.

### 3.7 PDF Sticker Grid Imposition
- **Purpose:** Convert a one-sticker-per-page PDF into a print-ready grid on A4/Letter/Legal pages for efficient label printing.  
- **Crop selection:** User draws a rectangle on the first page (PDF.js); the same crop applies to every source page. Stickers are **never scaled**.  
- **Layout options:** Page size, margins (mm), horizontal/vertical gap (mm), horizontal alignment (left/center/right).  
- **Live preview:** SVG layout driven by the backend layout algorithm (preview matches output).  
- **Output:** New PDF with stickers imposed in a calculated grid; vector quality preserved.  
- **Persistence:** Last-used layout settings stored in browser localStorage.  
- **Spec:** See [sticker-grid-imposition.md](./specs/sticker-grid-imposition.md).

---

## 4. Non‑Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Performance** | Handle up to 100 MB PDF and 50k rows Excel/CSV. Analysis should complete within 5 minutes for typical loads. |
| **Scalability** | Support horizontal scaling of backend services (containerized). |
| **Security** | HTTPS only; file access controlled by request ID; no public access. Input validation & sanitisation to prevent injection attacks. |
| **Reliability** | Implement retries for failed PDF parsing; store raw files for reprocessing. |
| **Auditability** | Log all user actions (upload, delete, analysis). |
| **Availability** | Target 99.5% uptime during business hours (US‑India timezone). |
| **Maintainability** | Code should be modular, with clear separation between frontend, backend, and storage. |

---

## 5. User Stories

1. As an **Analyst**, I want to upload an Excel order list and multiple PDF invoices so that I can centralise my reconciliation workflow.
2. As an **Analyst**, I want all files for a single reconciliation batch to be grouped under one request ID so that I can manage them together.
3. As an **Analyst**, I want to click a button to run the matching analysis and receive a notification when it’s done.
4. As an **Analyst**, I want to see which orders are missing from the PDFs and which PDF pages are extra, so I can take corrective action.
5. As an **Analyst**, I want to download the list of missing orders and the extra pages as files, so I can share them with the finance team.
6. As an **Admin**, I want to delete a request and all its associated files if they are no longer needed.

---

## 6. System Architecture (High‑Level)

```
[Web Browser]  
     │  
     ▼  
[Frontend: React/Next.js]  
     │  
     ▼  
[API Gateway / Backend: Node.js + Express or Python FastAPI]  
     │  
     ├── [Database: PostgreSQL] – stores metadata, order data, extraction results  
     ├── [File Storage: S3 / Local Disk] – stores uploaded files  
     └── [Background Worker: Celery / Bull] – handles heavy PDF parsing & analysis  
```

**Explanation:**  
- **Frontend** communicates with the backend via REST APIs.  
- **Backend** handles file uploads, saves metadata, triggers async tasks.  
- **Worker** processes PDF extraction and reconciliation in the background.  
- **Database** stores all structured data.  
- **Storage** keeps the original files and generated extra PDF pages.

---

## 7. Data Model

### `users` (optional)
| Column | Type |
|--------|------|
| id | UUID |
| email | string |
| password_hash | string |
| role | enum |

### `requests`
| Column | Type |
|--------|------|
| id | UUID (PK) |
| created_by | UUID (FK to users) |
| name | string (optional user‑friendly name) |
| order_file_name | string |
| order_file_path | string (S3 key) |
| status | enum: `uploaded`, `processing`, `completed`, `error` |
| created_at | timestamp |
| updated_at | timestamp |

### `order_rows`
| Column | Type |
|--------|------|
| id | UUID (PK) |
| request_id | UUID (FK) |
| order_id | string (the extracted ID) |
| raw_data | JSONB (all columns from the file) |
| row_number | integer |

### `pdf_files`
| Column | Type |
|--------|------|
| id | UUID (PK) |
| request_id | UUID (FK) |
| file_name | string |
| file_path | string (S3 key) |
| page_count | integer |

### `pdf_pages`
| Column | Type |
|--------|------|
| id | UUID (PK) |
| pdf_file_id | UUID (FK) |
| page_number | integer |
| extracted_order_id | string (nullable) |
| is_parsed | boolean |

### `reconciliation_results`
| Column | Type |
|--------|------|
| id | UUID (PK) |
| request_id | UUID (FK) |
| order_id | string |
| mismatch_type | enum: `missing_in_pdf`, `extra_in_pdf` |
| pdf_page_id | UUID (FK, nullable) – only for `extra_in_pdf` |
| created_at | timestamp |

---

## 8. API Endpoints (REST)

### File Upload
- `POST /api/requests` – create a new request (returns request ID).  
- `POST /api/requests/{requestId}/orders` – upload order file (multipart/form‑data).  
- `POST /api/requests/{requestId}/pdfs` – upload one or more PDF files.  

### Data & Files
- `GET /api/requests` – list all requests (with metadata).  
- `GET /api/requests/{requestId}` – get request details, including file list and analysis status.  
- `GET /api/requests/{requestId}/orders` – download order file.  
- `GET /api/requests/{requestId}/pdfs` – list PDF files with metadata.  

### Analysis
- `POST /api/requests/{requestId}/analyze` – trigger analysis (asynchronous).  
- `GET /api/requests/{requestId}/analysis-status` – check progress.  
- `GET /api/requests/{requestId}/results` – get reconciliation results (paged).  

### Export
- `GET /api/requests/{requestId}/export/missing` – download missing IDs as CSV.  
- `GET /api/requests/{requestId}/export/extra` – download extra pages as ZIP or PDF.  

### Admin
- `DELETE /api/requests/{requestId}` – delete request and all associated files/data.

---

## 9. UI/UX Features (File Explorer Style)

- **Dashboard:**  
  - Displays all requests in a grid/list with folder icons.  
  - Each item shows: request ID, date, status badge, and a “View” button.

- **Request Detail View:**  
  - Left panel: tree‑like hierarchy:  
    - `📁 Request #123`  
      - `📄 Order Data`  
      - `📄 Invoice PDFs`  
      - `📊 Analysis Results`  
  - Right panel: content area where the selected item’s details are shown.  
    - For order data: display a table preview (first 100 rows) and download link.  
    - For PDFs: list of file names with size, and option to preview/download each.  
    - For analysis results: show two sub‑folders:  
      - `❌ Missing Orders` – table list, export button.  
      - `📄 Extra Pages` – list of page thumbnails with download option.

- **Action Buttons:**  
  - “Run Analysis” (big, prominent).  
  - “Delete Request” (with confirmation).  
  - “Export Results” dropdown with two options.

---

## 10. Workflow / User Journey

1. **Upload**  
   - User clicks “New Request”.  
   - Uploads order Excel/CSV.  
   - Then uploads one or more invoice PDFs (drag‑and‑drop).  
   - System groups all under a new request ID.

2. **Browse**  
   - User can view the request, see the list of files, and download them.

3. **Analyse**  
   - User clicks “Run Analysis”.  
   - System enqueues a background job:  
     - Extract order IDs from all PDF pages using `pdfplumber`.  
     - Compare with order IDs from the CSV/Excel.  
     - Compute missing and extra sets.  
     - Save results to database.

4. **Review Results**  
   - User opens the request and goes to the “Analysis Results” folder.  
   - Sees the missing orders list and extra pages list.  
   - Can preview extra pages (or open them).

5. **Export**  
   - User exports missing orders as CSV and/or extra pages as PDF/ZIP.

6. **Clean‑up**  
   - Admin can delete the entire request (files and data) when no longer needed.

---

## 11. Development Phases

### Phase 1: MVP (Core Functionality)
- Backend with file upload (single CSV/Excel and multiple PDFs).  
- Store files on disk (local or S3).  
- Basic DB schema for requests, order rows, PDF metadata.  
- Run analysis synchronously (simple script).  
- Simple UI (e.g., Flask + Jinja or a minimal React frontend) with file explorer.  
- Export missing IDs as CSV, extra pages as ZIP.  
- *Timeline: 4‑6 weeks.*

### Phase 2: Asynchronous Processing & Scalability
- Move PDF parsing & analysis to background workers (Celery + Redis).  
- Add progress tracking and notifications.  
- Support large files (chunked uploads if needed).  
- Add user authentication & roles.  
- *Timeline: 3‑4 weeks.*

### Phase 3: Enhanced UX & Reporting
- Add PDF preview thumbnails.  
- Allow manual correction of extracted order IDs.  
- Generate a comprehensive reconciliation report (PDF or HTML).  
- Add audit logs and analytics dashboard.  
- *Timeline: 3‑4 weeks.*

---

## 12. Implementation Details – Parsing Logic (Included)

### PDF Extraction Function (used in backend worker)
```python
import re
import pdfplumber

ORDER_ID_PATTERN = re.compile(r'(?:OD|0D)\d{18}')

def extract_order_ids_from_pdf(pdf_path: str) -> dict:
    """Returns {page_number (0-based): order_id} for each page."""
    page_to_id = {}
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                matches = ORDER_ID_PATTERN.findall(text)
                if matches:
                    page_to_id[i] = matches[0]  # take first match
    return page_to_id
```

### Reconciliation Logic (worker)
```python
def reconcile(request_id):
    excel_ids = get_order_ids_from_db(request_id)  # set of strings
    pdf_ids_per_page = extract_all_pages_for_request(request_id)  # dict {page_id: order_id}
    
    pdf_ids_set = set(pdf_ids_per_page.values())
    
    missing = excel_ids - pdf_ids_set
    extra_pages = {page_id: oid for page_id, oid in pdf_ids_per_page.items() 
                   if oid not in excel_ids}
    
    # Save results to DB
    save_missing(request_id, missing)
    save_extra(request_id, extra_pages)
```

### File Storage
- Use `boto3` for S3 or `pathlib` for local storage.  
- Store files with paths like: `requests/{request_id}/orders/order.csv` and `requests/{request_id}/pdfs/{filename}.pdf`.  
- For extra pages, generate PDFs using `pypdf` and store them in `requests/{request_id}/extra_pages/`.

---

## 13. Assumptions & Constraints

- **Order ID Format:** Flipkart’s pattern is assumed to be `OD` or `0D` followed by exactly 18 digits. If other formats appear, the regex can be updated via configuration.
- **PDF Types:** PDFs are text‑based (not scanned images). For scanned PDFs, OCR would be required (future enhancement).
- **Excel/CSV Structure:** The order file must contain a column named `Order Id` (case‑insensitive). The user can specify a custom column name via UI.
- **File Size Limits:** We assume PDFs up to 50 MB, CSV/Excel up to 10 MB. For larger files, chunked uploads will be added later.
- **Security:** Only authenticated users can access files. Requests and their data are isolated by user/team (if multi‑tenant is added).

---

## 14. Success Metrics

- **Accuracy:** > 99% of order IDs correctly extracted from PDFs.  
- **Performance:** Analysis of 1000 PDF pages completes in < 2 minutes.  
- **User Satisfaction:** Reduction in manual reconciliation time by at least 80%.  
- **Adoption:** At least 5 teams using the tool within 3 months of release.

---

## 15. Future Enhancements

- OCR support for scanned PDFs.  
- Auto‑matching based on additional fields (e.g., invoice number, date).  
- Integration with ERP systems (SAP, Oracle).  
- Multi‑tenant support (organisations).  
- Notifications via email/webhook on analysis completion.

---

## Appendix: Sample API Payloads

### Create Request
`POST /api/requests`
```json
{
  "name": "June 2026 Invoices"
}
```
Response:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "created"
}
```

### Upload Order File
`POST /api/requests/{id}/orders` (multipart)
- Field: `file` (the CSV/Excel)

### Run Analysis
`POST /api/requests/{id}/analyze`
Response:
```json
{
  "message": "Analysis started",
  "job_id": "abc123"
}
```

---

This PRD serves as the blueprint for building the full‑stack Invoice Matcher Pro application. It incorporates the parsing logic from the final script and outlines a clear path from MVP to a robust enterprise solution.