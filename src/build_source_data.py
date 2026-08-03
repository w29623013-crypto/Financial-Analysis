from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXTRACTED_ROOT = PROJECT_ROOT / "data" / "extracted"
NORMALIZED_ROOT = PROJECT_ROOT / "data" / "normalized"
ANNUAL_STEM = "202504_2415_AI1_20260727_184753"
QUARTER_STEM = "202601_2415_AI1_20260727_184652"

NUMBER_PATTERN = re.compile(
    r"\(\s*\$?\s*([\d,]+)\s*\)|\$?\s*([\d,]+)|(?<!\S)-(?!\S)"
)

PERIODS: dict[str, dict[str, str]] = {
    "FY2024": {
        "period_type": "FY",
        "period_start": "2024-01-01",
        "period_end": "2024-12-31",
        "as_of_date": "",
    },
    "FY2025": {
        "period_type": "FY",
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "as_of_date": "",
    },
    "Q1-2025": {
        "period_type": "Q1",
        "period_start": "2025-01-01",
        "period_end": "2025-03-31",
        "as_of_date": "",
    },
    "Q1-2026": {
        "period_type": "Q1",
        "period_start": "2026-01-01",
        "period_end": "2026-03-31",
        "as_of_date": "",
    },
    "2024-12-31": {
        "period_type": "instant",
        "period_start": "",
        "period_end": "",
        "as_of_date": "2024-12-31",
    },
    "2025-03-31": {
        "period_type": "instant",
        "period_start": "",
        "period_end": "",
        "as_of_date": "2025-03-31",
    },
    "2025-12-31": {
        "period_type": "instant",
        "period_start": "",
        "period_end": "",
        "as_of_date": "2025-12-31",
    },
    "2026-03-31": {
        "period_type": "instant",
        "period_start": "",
        "period_end": "",
        "as_of_date": "2026-03-31",
    },
}

FLOW_SPECS = (
    {
        "stem": ANNUAL_STEM,
        "page": 9,
        "periods": ("FY2025", "FY2024"),
        "value_indexes": (0, 2),
        "statement": "合併綜合損益表",
        "items": (
            ("revenue", "4000", "營業收入合計"),
            ("gross_profit", "5900", "營業毛利"),
            ("operating_profit", "6900", "營業淨利"),
        ),
    },
    {
        "stem": ANNUAL_STEM,
        "page": 10,
        "periods": ("FY2025", "FY2024"),
        "value_indexes": (0, 2),
        "statement": "合併綜合損益表",
        "items": (
            ("pretax_profit", "7900", "稅前淨利"),
            ("income_tax_expense", "7950", "所得稅費用"),
            ("net_income", "8200", "本年度淨利"),
        ),
    },
    {
        "stem": ANNUAL_STEM,
        "page": 13,
        "periods": ("FY2025", "FY2024"),
        "value_indexes": (0, 1),
        "statement": "合併現金流量表",
        "items": (
            (
                "change_margin_financing_receivables_cashflow",
                "A31250",
                "應收融資證券款",
            ),
        ),
    },
    {
        "stem": ANNUAL_STEM,
        "page": 14,
        "periods": ("FY2025", "FY2024"),
        "value_indexes": (0, 1),
        "statement": "合併現金流量表",
        "items": (
            ("operating_cash_flow", "AAAA", "營業活動之淨現金流（出）入"),
            ("capex_ppe_cashflow", "B02700", "購置不動產、廠房及設備"),
            ("capex_intangible_cashflow", "B04500", "購置無形資產"),
        ),
    },
    {
        "stem": QUARTER_STEM,
        "page": 6,
        "periods": ("Q1-2026", "Q1-2025"),
        "value_indexes": (0, 2),
        "statement": "合併綜合損益表",
        "items": (
            ("revenue", "4000", "營業收入合計"),
            ("gross_profit", "5900", "營業毛利"),
            ("operating_profit", "6900", "營業淨利"),
            ("pretax_profit", "7900", "稅前淨利"),
            ("income_tax_expense", "7950", "所得稅費用"),
        ),
    },
    {
        "stem": QUARTER_STEM,
        "page": 7,
        "periods": ("Q1-2026", "Q1-2025"),
        "value_indexes": (0, 2),
        "statement": "合併綜合損益表",
        "items": (("net_income", "8200", "本期淨利"),),
    },
    {
        "stem": QUARTER_STEM,
        "page": 9,
        "periods": ("Q1-2026", "Q1-2025"),
        "value_indexes": (0, 1),
        "statement": "合併現金流量表",
        "items": (
            (
                "change_margin_financing_receivables_cashflow",
                "A31250",
                "應收融資證券款",
            ),
        ),
    },
    {
        "stem": QUARTER_STEM,
        "page": 10,
        "periods": ("Q1-2026", "Q1-2025"),
        "value_indexes": (0, 1),
        "statement": "合併現金流量表",
        "items": (
            ("prepaid_land_cashflow", "B07100", "預付土地款"),
            ("operating_cash_flow", "AAAA", "營業活動之淨現金流出"),
            ("capex_ppe_cashflow", "B02700", "購置不動產、廠房及設備"),
            ("capex_intangible_cashflow", "B04500", "購置無形資產"),
        ),
    },
)

BALANCE_ITEMS = (
    ("cash_and_equivalents", "1100", "現金及約當現金"),
    ("margin_financing_receivables", "1206", "應收證券融資款"),
    ("short_term_borrowings", "2100", "短期借款"),
    (
        "other_fvpl_financial_liability",
        "2120",
        "透過損益按公允價值衡量之金融負債－流動",
    ),
    ("current_lease_liabilities", "2280", "租賃負債－流動"),
    ("current_portion_long_term_debt", "2320", "一年內到期之長期負債"),
    ("long_term_borrowings", "2540", "長期借款"),
    ("noncurrent_lease_liabilities", "2580", "租賃負債－非流動"),
    ("total_equity", "3XXX", "權益總計"),
)

BALANCE_SPECS = (
    {
        "stem": ANNUAL_STEM,
        "page": 8,
        "periods": ("2025-12-31", "2024-12-31"),
        "roles": ("primary", "primary"),
        "value_indexes": (0, 2),
    },
    {
        "stem": QUARTER_STEM,
        "page": 5,
        "periods": ("2026-03-31", "2025-12-31", "2025-03-31"),
        "roles": ("primary", "crosscheck", "primary"),
        "value_indexes": (0, 2, 4),
    },
)


def load_manifests() -> dict[str, dict[str, Any]]:
    payload = json.loads(
        (EXTRACTED_ROOT / "manifest.json").read_text(encoding="utf-8")
    )
    return {
        Path(document["source_file"]).stem: document
        for document in payload["documents"]
    }


def source_line(stem: str, page: int, code: str, label: str) -> tuple[str, str]:
    page_file = (
        EXTRACTED_ROOT / stem / "pages" / f"page-{page:03d}.md"
    )
    for line in page_file.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{code} {label}"):
            return line, page_file.relative_to(PROJECT_ROOT).as_posix()
    raise ValueError(f"Source line not found: {stem} page {page} {code} {label}")


def parse_values(line: str, code: str, label: str) -> list[int | None]:
    tail = line[len(f"{code} {label}") :].strip()
    values: list[int | None] = []
    for match in NUMBER_PATTERN.finditer(tail):
        if match.group(1) is not None:
            values.append(-int(match.group(1).replace(",", "")))
        elif match.group(2) is not None:
            values.append(int(match.group(2).replace(",", "")))
        else:
            values.append(None)
    return values


def base_record(
    manifest: dict[str, Any],
    page: int,
    page_file: str,
    statement: str,
    metric_key: str,
    line_code: str,
    raw_label: str,
    period_key: str,
    value: int | None,
    source_role: str,
) -> dict[str, Any]:
    note = ""
    if metric_key == "other_fvpl_financial_liability":
        note = (
            "Not included in interest-bearing debt because the supplied "
            "statement does not identify this line as borrowing or lease debt."
        )
    return {
        "record_id": f"{period_key}:{metric_key}:{source_role}",
        "company": "錩新科技股份有限公司及子公司",
        "stock_code": "2415",
        "scope": "consolidated",
        "statement": statement,
        "metric_key": metric_key,
        "line_code": line_code,
        "raw_label": raw_label,
        "period_key": period_key,
        **PERIODS[period_key],
        "value": value,
        "currency": "TWD",
        "unit": "thousand",
        "source_role": source_role,
        "source_file": manifest["source_file"],
        "source_sha256": manifest["source_sha256"],
        "pdf_page": page,
        "source_page_file": page_file,
        "notes": note,
    }


def build_records() -> list[dict[str, Any]]:
    manifests = load_manifests()
    records: list[dict[str, Any]] = []

    for spec in FLOW_SPECS:
        manifest = manifests[spec["stem"]]
        for metric_key, code, label in spec["items"]:
            line, page_file = source_line(
                spec["stem"], spec["page"], code, label
            )
            values = parse_values(line, code, label)
            for period_key, value_index in zip(
                spec["periods"], spec["value_indexes"], strict=True
            ):
                records.append(
                    base_record(
                        manifest=manifest,
                        page=spec["page"],
                        page_file=page_file,
                        statement=spec["statement"],
                        metric_key=metric_key,
                        line_code=code,
                        raw_label=label,
                        period_key=period_key,
                        value=values[value_index],
                        source_role="primary",
                    )
                )

    for spec in BALANCE_SPECS:
        manifest = manifests[spec["stem"]]
        for metric_key, code, label in BALANCE_ITEMS:
            line, page_file = source_line(
                spec["stem"], spec["page"], code, label
            )
            values = parse_values(line, code, label)
            for period_key, role, value_index in zip(
                spec["periods"],
                spec["roles"],
                spec["value_indexes"],
                strict=True,
            ):
                records.append(
                    base_record(
                        manifest=manifest,
                        page=spec["page"],
                        page_file=page_file,
                        statement="合併資產負債表",
                        metric_key=metric_key,
                        line_code=code,
                        raw_label=label,
                        period_key=period_key,
                        value=values[value_index],
                        source_role=role,
                    )
                )
    return records


def main() -> None:
    records = build_records()
    NORMALIZED_ROOT.mkdir(parents=True, exist_ok=True)
    (NORMALIZED_ROOT / "source_data.json").write_text(
        json.dumps({"records": records}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    with (NORMALIZED_ROOT / "source_data.csv").open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)

    print(f"records={len(records)}")


if __name__ == "__main__":
    main()
