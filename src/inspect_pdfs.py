from __future__ import annotations

from pathlib import Path

import pdfplumber


KEYWORDS = (
    "合併資產負債表",
    "合併綜合損益表",
    "合併損益表",
    "合併現金流量表",
    "個體資產負債表",
    "個體綜合損益表",
    "個體現金流量表",
    "單位：新台幣",
    "民國",
)


def main() -> None:
    for path in sorted(Path.cwd().glob("*.pdf")):
        print(f"FILE\t{path.name}")
        with pdfplumber.open(path) as pdf:
            print(f"PAGES\t{len(pdf.pages)}")
            for page_number, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                hits = [keyword for keyword in KEYWORDS if keyword in text]
                if not hits:
                    continue
                preview = " ".join(text.split())[:360]
                print(
                    f"PAGE\t{page_number}\tHITS\t{'|'.join(hits)}\t{preview}"
                )


if __name__ == "__main__":
    main()
