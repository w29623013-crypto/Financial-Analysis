from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPANIES = ROOT / "companies"
DELIVERY = ROOT / "財報中心"


def zip_company(
    archive_path: Path,
    report_path: Path,
    workbook_path: Path,
    source_pdfs: list[Path],
) -> None:
    with zipfile.ZipFile(
        archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as archive:
        archive.write(report_path, report_path.name)
        archive.write(workbook_path, workbook_path.name)
        for pdf_path in source_pdfs:
            archive.write(pdf_path, f"原始合併財報/{pdf_path.name}")


def publish_company(company_dir: Path) -> Path:
    company_id = company_dir.name
    report_source = company_dir / "reports" / f"{company_id}_財報分析報告.md"
    workbook_source = company_dir / "outputs" / f"{company_id}_財報研究明細.xlsx"
    source_pdfs = sorted((company_dir / "source_pdfs").glob("*.pdf"))

    missing = [
        str(path)
        for path in (report_source, workbook_source)
        if not path.exists()
    ]
    if missing:
        raise FileNotFoundError("Missing deliverables: " + ", ".join(missing))
    if not source_pdfs:
        raise FileNotFoundError(f"No source PDFs found for {company_id}")

    DELIVERY.mkdir(parents=True, exist_ok=True)
    company_target = DELIVERY / company_id
    company_target.mkdir(parents=True, exist_ok=True)
    raw_target = company_target / "原始財報"
    raw_target.mkdir(parents=True, exist_ok=True)

    report_target = company_target / report_source.name
    workbook_target = company_target / workbook_source.name
    shutil.copy2(report_source, report_target)
    shutil.copy2(workbook_source, workbook_target)
    for pdf_path in source_pdfs:
        shutil.copy2(pdf_path, raw_target / pdf_path.name)

    mobile_archive = company_target / f"{company_id}_手機下載包.zip"
    zip_company(
        mobile_archive,
        report_target,
        workbook_target,
        source_pdfs,
    )

    # Remove only the known legacy duplicates after the new company folder is complete.
    for legacy_file in (
        DELIVERY / report_source.name,
        DELIVERY / workbook_source.name,
        DELIVERY / f"{company_id}_手機下載包.zip",
    ):
        if legacy_file.is_file():
            legacy_file.unlink()

    legacy_raw = DELIVERY / "原始財報" / company_id
    if legacy_raw.is_dir():
        for legacy_pdf in legacy_raw.glob("*.pdf"):
            legacy_pdf.unlink()
        try:
            legacy_raw.rmdir()
        except OSError:
            pass
    legacy_raw_root = DELIVERY / "原始財報"
    if legacy_raw_root.is_dir():
        try:
            legacy_raw_root.rmdir()
        except OSError:
            pass
    return mobile_archive


def write_readme() -> None:
    company_folders = sorted(
        path.name
        for path in DELIVERY.iterdir()
        if path.is_dir() and path.name[:1].isdigit()
    )
    company_lines = "\n".join(f"- [{name}]({name}/)" for name in company_folders)
    text = f"""# 財報中心

這個資料夾是使用者入口，不需要再進入 `companies/data/output`。

- 每檔股票使用一個 `股票代號_公司名稱/` 資料夾。
- 公司資料夾第一層直接放 Markdown、Excel 與手機下載 ZIP。
- 公司資料夾內的 `原始財報/` 保存該公司的原始合併財報 PDF。
- 手機若不在同一台電腦上，仍需將 ZIP 上傳到私人雲端或受控網站；本工具不會自行公開資料。

## 公司清單

{company_lines}
"""
    (DELIVERY / "00_使用說明.md").write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stock-code")
    args = parser.parse_args()

    company_dirs = sorted(
        path
        for path in COMPANIES.iterdir()
        if path.is_dir()
        and (not args.stock_code or path.name.startswith(f"{args.stock_code}_"))
    )
    if len(company_dirs) != 1 and args.stock_code:
        raise SystemExit(
            f"Expected one company folder for {args.stock_code}, "
            f"found {len(company_dirs)}."
        )
    if not company_dirs:
        raise SystemExit("No company folders found.")

    archives = [publish_company(company_dir) for company_dir in company_dirs]
    write_readme()
    for archive in archives:
        print(archive)


if __name__ == "__main__":
    main()
