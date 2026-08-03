from __future__ import annotations

from pathlib import Path

import pypdfium2 as pdfium


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "tmp" / "pdfs"
PAGE_SELECTIONS = {
    "202504_2415_AI1_20260727_184753.pdf": (8, 9, 13, 14),
    "202601_2415_AI1_20260727_184652.pdf": (5, 6, 9, 10),
}


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, page_numbers in PAGE_SELECTIONS.items():
        document = pdfium.PdfDocument(PROJECT_ROOT / filename)
        for page_number in page_numbers:
            page = document[page_number - 1]
            image = page.render(scale=2.0).to_pil()
            output_path = OUTPUT_DIR / f"{Path(filename).stem}-p{page_number:03d}.png"
            image.save(output_path)
            print(output_path.relative_to(PROJECT_ROOT).as_posix())


if __name__ == "__main__":
    main()
