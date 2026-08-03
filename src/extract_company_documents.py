from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber
from markitdown import MarkItDown


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_document(
    path: Path, company_dir: Path, extracted_root: Path
) -> dict[str, object]:
    document_dir = extracted_root / path.stem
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
                    "page_file": page_path.relative_to(company_dir).as_posix(),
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
        .relative_to(company_dir)
        .as_posix(),
        "page_directory": pages_dir.relative_to(company_dir).as_posix(),
        "pdf_metadata": metadata,
        "scope": "IFRSs consolidated (AI1)",
    }
    (document_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {"manifest": manifest, "pages": page_rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--company-dir",
        required=True,
        help="Company folder relative to the project root, e.g. companies/3706_神達",
    )
    args = parser.parse_args()

    company_dir = (PROJECT_ROOT / args.company_dir).resolve()
    if PROJECT_ROOT not in company_dir.parents:
        raise ValueError("Company directory must remain inside the project root")

    source_root = company_dir / "source_pdfs"
    extracted_root = company_dir / "data" / "extracted"
    pdf_paths = sorted(source_root.glob("*_AI1.pdf"))
    if not pdf_paths:
        raise FileNotFoundError(f"No AI1 PDFs found in {source_root}")

    extracted_root.mkdir(parents=True, exist_ok=True)
    all_pages: list[dict[str, object]] = []
    manifests: list[dict[str, object]] = []
    for pdf_path in pdf_paths:
        result = extract_document(pdf_path, company_dir, extracted_root)
        manifests.append(result["manifest"])
        all_pages.extend(result["pages"])

    with (extracted_root / "page_index.csv").open(
        "w", encoding="utf-8-sig", newline=""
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

    (extracted_root / "manifest.json").write_text(
        json.dumps(
            {
                "company_directory": company_dir.name,
                "scope": "IFRSs consolidated (AI1)",
                "documents": manifests,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"company={company_dir.name} documents={len(manifests)} pages={len(all_pages)}")


if __name__ == "__main__":
    main()
