from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber
from markitdown import MarkItDown


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXTRACTED_ROOT = PROJECT_ROOT / "data" / "extracted"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_document(path: Path) -> dict[str, object]:
    document_dir = EXTRACTED_ROOT / path.stem
    pages_dir = document_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    source_hash = sha256_file(path)
    converted = MarkItDown(enable_plugins=False).convert_local(path)
    (document_dir / "document.md").write_text(
        converted.text_content,
        encoding="utf-8",
    )

    page_rows: list[dict[str, object]] = []
    with pdfplumber.open(path) as pdf:
        metadata = dict(pdf.metadata or {})
        for page_number, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            header = (
                f"# PDF page {page_number}\n\n"
                f"- Source file: `{path.name}`\n"
                f"- Source SHA-256: `{source_hash}`\n"
                f"- PDF page: {page_number}\n"
                f"- Extraction method: `pdfplumber text`\n\n"
                "---\n\n"
            )
            page_path = pages_dir / f"page-{page_number:03d}.md"
            page_path.write_text(header + text.rstrip() + "\n", encoding="utf-8")
            page_rows.append(
                {
                    "source_file": path.name,
                    "source_sha256": source_hash,
                    "pdf_page": page_number,
                    "page_file": page_path.relative_to(PROJECT_ROOT).as_posix(),
                    "character_count": len(text),
                    "has_text": bool(text.strip()),
                }
            )

    manifest = {
        "source_file": path.name,
        "source_sha256": source_hash,
        "page_count": len(page_rows),
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "full_document_file": (document_dir / "document.md")
        .relative_to(PROJECT_ROOT)
        .as_posix(),
        "page_directory": pages_dir.relative_to(PROJECT_ROOT).as_posix(),
        "pdf_metadata": metadata,
    }
    (document_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {"manifest": manifest, "pages": page_rows}


def main() -> None:
    EXTRACTED_ROOT.mkdir(parents=True, exist_ok=True)
    all_pages: list[dict[str, object]] = []
    manifests: list[dict[str, object]] = []

    for pdf_path in sorted(PROJECT_ROOT.glob("*.pdf")):
        result = extract_document(pdf_path)
        manifests.append(result["manifest"])
        all_pages.extend(result["pages"])

    with (EXTRACTED_ROOT / "page_index.csv").open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "source_file",
                "source_sha256",
                "pdf_page",
                "page_file",
                "character_count",
                "has_text",
            ],
        )
        writer.writeheader()
        writer.writerows(all_pages)

    (EXTRACTED_ROOT / "manifest.json").write_text(
        json.dumps({"documents": manifests}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"documents={len(manifests)} pages={len(all_pages)}")


if __name__ == "__main__":
    main()
