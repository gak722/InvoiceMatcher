/** PDF points ↔ millimetres (display). */

const MM_PER_INCH = 25.4;
const PT_PER_INCH = 72;

export function ptToMm(pt: number): number {
  return (pt * MM_PER_INCH) / PT_PER_INCH;
}

export function mmToPt(mm: number): number {
  return (mm * PT_PER_INCH) / MM_PER_INCH;
}

/** Convert screen pixel rect to PDF-point crop (top-left origin). */
export function screenRectToPdfCrop(
  rect: { x: number; y: number; width: number; height: number },
  scale: number
): { left: number; top: number; width: number; height: number } {
  return {
    left: rect.x / scale,
    top: rect.y / scale,
    width: rect.width / scale,
    height: rect.height / scale,
  };
}

/** Convert PDF-point crop to screen pixels for overlay. */
export function pdfCropToScreenRect(
  crop: { left: number; top: number; width: number; height: number },
  scale: number
): { x: number; y: number; width: number; height: number } {
  return {
    x: crop.left * scale,
    y: crop.top * scale,
    width: crop.width * scale,
    height: crop.height * scale,
  };
}
