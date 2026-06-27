"""Order file parsing service — CSV and Excel."""

import csv
import io
from pathlib import Path

import openpyxl


def parse_order_file(
    file_bytes: bytes,
    filename: str,
    order_id_column: str = "Order Id",
) -> tuple[list[dict], list[str], int]:
    """Parse an order file and return (rows, column_names, skipped_count).

    Each row is a dict {column_name: value}.
    Rows with empty order_id are counted in skipped_count.
    """
    ext = Path(filename).suffix.lower()

    if ext == ".csv":
        return _parse_csv(file_bytes, order_id_column)
    elif ext in (".xlsx", ".xls"):
        return _parse_excel(file_bytes, order_id_column)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _normalize_column(col: str) -> str:
    """Strip whitespace and lowercase for case-insensitive matching."""
    return col.strip().lower()


def _find_order_column(headers: list[str], order_id_column: str) -> int:
    """Find the index of the order ID column (case-insensitive)."""
    target = _normalize_column(order_id_column)
    for i, h in enumerate(headers):
        if _normalize_column(h) == target:
            return i
    raise ValueError(f"Column '{order_id_column}' not found. Available columns: {headers}")


def _sanitize_value(val: str | None) -> str:
    if val is None:
        return ""
    return val.strip()


def _parse_csv(file_bytes: bytes, order_id_column: str) -> tuple[list[dict], list[str], int]:
    text = file_bytes.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)

    if not rows:
        raise ValueError("File is empty")

    headers = [h.strip() for h in rows[0]]
    col_idx = _find_order_column(headers, order_id_column)

    result: list[dict] = []
    skipped = 0

    for row in rows[1:]:
        if not row or all(cell.strip() == "" for cell in row):
            continue
        # Pad row to match header length
        padded = row + [""] * (len(headers) - len(row))
        row_dict = {headers[i]: padded[i].strip() for i in range(len(headers))}
        order_id = _sanitize_value(padded[col_idx] if col_idx < len(padded) else "")
        if not order_id:
            skipped += 1
            continue
        row_dict["__order_id__"] = order_id
        result.append(row_dict)

    return result, headers, skipped


def _parse_excel(file_bytes: bytes, order_id_column: str) -> tuple[list[dict], list[str], int]:
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        raise ValueError("Excel file has no active sheet")

    rows_iter = ws.iter_rows(values_only=True)
    header_row = next(rows_iter, None)
    if header_row is None:
        raise ValueError("Excel file is empty")

    headers = [str(h).strip() if h is not None else "" for h in header_row]
    col_idx = _find_order_column(headers, order_id_column)

    result: list[dict] = []
    skipped = 0

    for row in rows_iter:
        padded = list(row) + [None] * (len(headers) - len(row))
        row_dict = {}
        for i in range(len(headers)):
            val = padded[i]
            row_dict[headers[i]] = str(val).strip() if val is not None else ""
        order_id = _sanitize_value(
            str(padded[col_idx]) if col_idx < len(padded) and padded[col_idx] is not None else ""
        )
        if not order_id:
            skipped += 1
            continue
        row_dict["__order_id__"] = order_id
        result.append(row_dict)

    wb.close()
    return result, headers, skipped
