"""Verify Kannada ottakshara PDF rendering and font embedding using WeasyPrint + pypdf."""

from pathlib import Path
import sys

from pypdf import PdfReader
from weasyprint import HTML

REPO_ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = REPO_ROOT / "backend" / "assets" / "fonts"
REGULAR_FONT = FONT_DIR / "NotoSansKannada-Regular.ttf"
BOLD_FONT = FONT_DIR / "NotoSansKannada-Bold.ttf"
OUTPUT_PDF = REPO_ROOT / "verify_kannada_test.pdf"

KANNADA_VERIFICATION_STRING = (
    "ಪ್ರಧಾನ ಮಂತ್ರಿ ಮುದ್ರಾ ಯೋಜನೆ - ಕಿಶೋರ್ ಸಾಲ ₹3,00,000, "
    "ಅಡಮಾನ ರಹಿತ ಹಕ್ಕು (RBI/2025-26/206), "
    "ಮತ್ತು ಮಾಸಿಕ ಕಂತು (EMI) ₹9,822."
)

HTML_TEMPLATE = f"""<!DOCTYPE html>
<html lang="kn">
<head>
  <meta charset="utf-8" />
  <style>
    @font-face {{
      font-family: "NotoSansKannada";
      src: url("{REGULAR_FONT.as_uri()}") format("truetype");
      font-weight: 400;
      font-style: normal;
    }}
    @font-face {{
      font-family: "NotoSansKannada";
      src: url("{BOLD_FONT.as_uri()}") format("truetype");
      font-weight: 700;
      font-style: normal;
    }}
    @page {{
      size: A4;
      margin: 20mm;
    }}
    body {{
      font-family: "NotoSansKannada", sans-serif;
      color: #111827;
      line-height: 1.6;
    }}
    .watermark {{
      border: 1px solid #b45309;
      background: #fef3c7;
      color: #92400e;
      padding: 8px 12px;
      font-size: 11px;
      font-weight: 700;
      margin-bottom: 18px;
      letter-spacing: 0.4px;
    }}
    .sample {{
      font-size: 16px;
      margin-bottom: 14px;
    }}
    .bold {{
      font-weight: 700;
    }}
  </style>
</head>
<body>
  <div class="watermark">ILLUSTRATIVE PROTOTYPE KFS — NOT AN ACTUAL LOAN SANCTION</div>
  <p class="sample">{KANNADA_VERIFICATION_STRING}</p>
  <p class="sample bold">{KANNADA_VERIFICATION_STRING}</p>
</body>
</html>
"""


def main() -> int:
    for font_path in (REGULAR_FONT, BOLD_FONT):
        if not font_path.is_file():
            print(f"FAIL: Missing font file: {font_path}")
            return 1

    HTML(string=HTML_TEMPLATE, base_url=str(REPO_ROOT)).write_pdf(str(OUTPUT_PDF))

    if not OUTPUT_PDF.is_file():
        print(f"FAIL: Output PDF not created at {OUTPUT_PDF}")
        return 1

    size_bytes = OUTPUT_PDF.stat().st_size
    if size_bytes <= 10 * 1024:
        print(f"FAIL: PDF too small ({size_bytes} bytes <= 10240 bytes)")
        return 1

    reader = PdfReader(str(OUTPUT_PDF))
    page_count = len(reader.pages)
    if page_count != 1:
        print(f"FAIL: Expected 1 page, found {page_count}")
        return 1

    resources = reader.pages[0].get("/Resources") or {}
    fonts = resources.get("/Font") or {}
    font_names = []
    for font_ref in fonts.values():
        font_obj = font_ref.get_object()
        base_font = str(font_obj.get("/BaseFont", ""))
        font_names.append(base_font)

    if not any("NotoSansKannada" in name for name in font_names):
        print(f"FAIL: NotoSansKannada not found in embedded fonts: {font_names}")
        return 1

    print(
        f"PASS: {OUTPUT_PDF.name} generated "
        f"(size={size_bytes} bytes, pages={page_count}, fonts={font_names})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
