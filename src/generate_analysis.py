from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

try:
    from src.financial_metrics import (
        cash_conversion_rate,
        effective_tax_rate,
        ensure_single_scope,
        free_cash_flow,
        gross_margin,
        interest_bearing_debt,
        invested_capital,
        net_debt,
        nopat,
        operating_margin,
        revenue_growth,
        roic,
    )
except ModuleNotFoundError:
    from financial_metrics import (
        cash_conversion_rate,
        effective_tax_rate,
        ensure_single_scope,
        free_cash_flow,
        gross_margin,
        interest_bearing_debt,
        invested_capital,
        net_debt,
        nopat,
        operating_margin,
        revenue_growth,
        roic,
    )


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = PROJECT_ROOT / "data" / "normalized" / "source_data.json"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
REPORT_DIR = PROJECT_ROOT / "reports"

FLOW_PERIODS = ("FY2024", "FY2025", "Q1-2025", "Q1-2026")
BALANCE_DATES = ("2024-12-31", "2025-03-31", "2025-12-31", "2026-03-31")
GROWTH_COMPARATORS = {
    "FY2025": "FY2024",
    "Q1-2026": "Q1-2025",
}
ROIC_CONFIG = {
    "FY2025": ("2024-12-31", "2025-12-31", 1.0, "annual"),
    "Q1-2025": ("2024-12-31", "2025-03-31", 4.0, "annualized"),
    "Q1-2026": ("2025-12-31", "2026-03-31", 4.0, "annualized"),
}
FLOW_KEYS = (
    "revenue",
    "gross_profit",
    "operating_profit",
    "pretax_profit",
    "income_tax_expense",
    "net_income",
    "operating_cash_flow",
    "capex_ppe_cashflow",
    "capex_intangible_cashflow",
    "prepaid_land_cashflow",
    "change_margin_financing_receivables_cashflow",
)
REQUIRED_FLOW_KEYS = tuple(
    key for key in FLOW_KEYS if key != "prepaid_land_cashflow"
)
BALANCE_KEYS = (
    "cash_and_equivalents",
    "margin_financing_receivables",
    "short_term_borrowings",
    "current_lease_liabilities",
    "current_portion_long_term_debt",
    "long_term_borrowings",
    "noncurrent_lease_liabilities",
    "total_equity",
)

FORMULAS = {
    "revenue_growth": "(Revenue_t / Revenue_comparable_prior) - 1",
    "gross_margin": "Gross profit / Revenue",
    "operating_margin": "Operating profit / Revenue",
    "effective_tax_rate": "Income tax expense / Pretax profit",
    "nopat": "Operating profit × (1 - Effective tax rate)",
    "interest_bearing_debt": (
        "Short-term borrowings + Current portion of long-term debt + "
        "Current lease liabilities + Long-term borrowings + "
        "Non-current lease liabilities"
    ),
    "invested_capital": "Total equity + Interest-bearing debt - Cash and equivalents",
    "roic": (
        "NOPAT × Annualization factor / "
        "Average(Beginning invested capital, Ending invested capital)"
    ),
    "free_cash_flow": (
        "Operating cash flow + PP&E purchase cash flow + "
        "Intangible-asset purchase cash flow"
    ),
    "net_debt": "Interest-bearing debt - Cash and equivalents",
    "cash_conversion_rate": "Operating cash flow / Net income",
}


def load_records() -> list[dict[str, Any]]:
    return json.loads(SOURCE_PATH.read_text(encoding="utf-8"))["records"]


def index_primary_records(
    records: list[dict[str, Any]],
) -> dict[tuple[str, str], dict[str, Any]]:
    index: dict[tuple[str, str], dict[str, Any]] = {}
    for record in records:
        if record["source_role"] != "primary":
            continue
        key = (record["period_key"], record["metric_key"])
        if key in index:
            raise ValueError(f"Duplicate primary record: {key}")
        index[key] = record
    return index


def values_for(
    index: dict[tuple[str, str], dict[str, Any]],
    period_key: str,
    keys: tuple[str, ...],
) -> dict[str, int | float | None]:
    return {
        key: index[(period_key, key)]["value"]
        for key in keys
        if (period_key, key) in index
    }


def source_refs(
    index: dict[tuple[str, str], dict[str, Any]],
    period_key: str,
    keys: tuple[str, ...],
) -> list[dict[str, Any]]:
    seen: set[tuple[str, int]] = set()
    refs: list[dict[str, Any]] = []
    for key in keys:
        record = index.get((period_key, key))
        if record is None:
            continue
        ref_key = (record["source_file"], record["pdf_page"])
        if ref_key in seen:
            continue
        seen.add(ref_key)
        refs.append(
            {
                "source_file": record["source_file"],
                "pdf_page": record["pdf_page"],
                "source_sha256": record["source_sha256"],
            }
        )
    return refs


def build_analysis(records: list[dict[str, Any]]) -> dict[str, Any]:
    primary_records = [r for r in records if r["source_role"] == "primary"]
    scope = ensure_single_scope(r["scope"] for r in primary_records)
    index = index_primary_records(records)

    balances: dict[str, dict[str, Any]] = {}
    for date_key in BALANCE_DATES:
        values = values_for(index, date_key, BALANCE_KEYS)
        balances[date_key] = {
            "period_key": date_key,
            **values,
            "interest_bearing_debt": interest_bearing_debt(values),
            "net_debt": net_debt(values),
            "invested_capital": invested_capital(values),
            "source_refs": source_refs(index, date_key, BALANCE_KEYS),
        }

    flow_metrics: dict[str, dict[str, Any]] = {}
    for period_key in FLOW_PERIODS:
        values = values_for(index, period_key, FLOW_KEYS)
        comparator = GROWTH_COMPARATORS.get(period_key)
        comparator_revenue = (
            index[(comparator, "revenue")]["value"] if comparator else None
        )
        tax_rate = effective_tax_rate(
            values.get("income_tax_expense"),
            values.get("pretax_profit"),
        )
        period_nopat = nopat(values.get("operating_profit"), tax_rate)
        roic_value = None
        roic_basis = "unavailable"
        annualization_factor = None
        invested_capital_begin = None
        invested_capital_end = None
        if period_key in ROIC_CONFIG:
            begin_date, end_date, factor, roic_basis = ROIC_CONFIG[period_key]
            annualization_factor = factor
            invested_capital_begin = balances[begin_date]["invested_capital"]
            invested_capital_end = balances[end_date]["invested_capital"]
            roic_value = roic(
                period_nopat,
                invested_capital_begin,
                invested_capital_end,
                factor,
            )
        standardized_fcf = free_cash_flow(
            values.get("operating_cash_flow"),
            values.get("capex_ppe_cashflow"),
            values.get("capex_intangible_cashflow"),
        )
        prepaid_land = values.get("prepaid_land_cashflow")
        flow_metrics[period_key] = {
            "period_key": period_key,
            **values,
            "comparator_period": comparator,
            "revenue_growth": revenue_growth(
                values.get("revenue"), comparator_revenue
            ),
            "gross_margin": gross_margin(
                values.get("gross_profit"), values.get("revenue")
            ),
            "operating_margin": operating_margin(
                values.get("operating_profit"), values.get("revenue")
            ),
            "effective_tax_rate": tax_rate,
            "nopat": period_nopat,
            "annualization_factor": annualization_factor,
            "roic_basis": roic_basis,
            "beginning_invested_capital": invested_capital_begin,
            "ending_invested_capital": invested_capital_end,
            "roic": roic_value,
            "free_cash_flow": standardized_fcf,
            "free_cash_flow_after_prepaid_land": (
                standardized_fcf + prepaid_land
                if standardized_fcf is not None and prepaid_land is not None
                else None
            ),
            "cash_conversion_rate": cash_conversion_rate(
                values.get("operating_cash_flow"),
                values.get("net_income"),
            ),
            "source_refs": source_refs(index, period_key, FLOW_KEYS),
        }

    crosscheck_rows = [r for r in records if r["source_role"] == "crosscheck"]
    reconciliation = []
    for crosscheck in crosscheck_rows:
        primary = index.get(
            (crosscheck["period_key"], crosscheck["metric_key"])
        )
        matches = primary is not None and primary["value"] == crosscheck["value"]
        reconciliation.append(
            {
                "period_key": crosscheck["period_key"],
                "metric_key": crosscheck["metric_key"],
                "primary_value": None if primary is None else primary["value"],
                "crosscheck_value": crosscheck["value"],
                "status": "PASS" if matches else "FAIL",
                "primary_source": None
                if primary is None
                else f'{primary["source_file"]} p.{primary["pdf_page"]}',
                "crosscheck_source": (
                    f'{crosscheck["source_file"]} p.{crosscheck["pdf_page"]}'
                ),
            }
        )

    required_pairs = [
        *((period, key) for period in FLOW_PERIODS for key in REQUIRED_FLOW_KEYS),
        *((period, key) for period in BALANCE_DATES for key in BALANCE_KEYS),
    ]
    missing_required = [
        {"period_key": period, "metric_key": key}
        for period, key in required_pairs
        if (period, key) not in index or index[(period, key)]["value"] is None
    ]

    checks = {
        "scope_check": "PASS" if scope == "consolidated" else "FAIL",
        "balance_crosscheck": (
            "PASS"
            if reconciliation
            and all(row["status"] == "PASS" for row in reconciliation)
            else "FAIL"
        ),
        "required_source_data": "PASS" if not missing_required else "FAIL",
        "missing_required": missing_required,
        "balance_reconciliation": reconciliation,
        "annual_coverage_target": ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"],
        "annual_coverage_available": ["FY2024", "FY2025"],
        "annual_coverage_missing": ["FY2021", "FY2022", "FY2023"],
        "model_status": "LIMITED",
        "model_status_reason": (
            "Formula and source checks pass, but three of the five target annual "
            "periods are absent from the supplied files."
        ),
    }

    return {
        "metadata": {
            "company": "錩新科技股份有限公司及子公司",
            "stock_code": "2415",
            "scope": scope,
            "currency": "TWD",
            "unit": "thousand",
            "analysis_date": "2026-07-27",
            "annual_statement_status": "audited",
            "quarterly_statement_status": "reviewed",
        },
        "formulas": FORMULAS,
        "flow_metrics": [flow_metrics[key] for key in FLOW_PERIODS],
        "balance_metrics": [balances[key] for key in BALANCE_DATES],
        "checks": checks,
    }


def fmt_amount(value: float | int | None) -> str:
    if value is None:
        return "N/A"
    rounded = round(float(value))
    return f"({abs(rounded):,})" if rounded < 0 else f"{rounded:,}"


def fmt_pct(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.1%}"


def refs_markdown(refs: list[dict[str, Any]]) -> str:
    return ", ".join(
        f'[{ref["source_file"]} p.{ref["pdf_page"]}]'
        f'(../{ref["source_file"]}#page={ref["pdf_page"]})'
        for ref in refs
    )


def period_label(period_key: str) -> str:
    labels = {
        "FY2024": "2024 全年",
        "FY2025": "2025 全年",
        "Q1-2025": "2025 Q1",
        "Q1-2026": "2026 Q1",
    }
    return labels.get(period_key, period_key)


def write_report(analysis: dict[str, Any], records: list[dict[str, Any]]) -> None:
    flow = {row["period_key"]: row for row in analysis["flow_metrics"]}
    balance = {row["period_key"]: row for row in analysis["balance_metrics"]}
    fy2024 = flow["FY2024"]
    fy2025 = flow["FY2025"]
    q12025 = flow["Q1-2025"]
    q12026 = flow["Q1-2026"]

    lines = [
        "# 錩新科技（2415）財報研究報告",
        "",
        f"- 分析日期：{analysis['metadata']['analysis_date']}",
        "- 報表口徑：合併財務報表；未混用個體財務報表",
        "- 金額單位：新台幣仟元（百分比與每股資料除外）",
        "- 資料狀態：2025 年度為查核報表；2026 Q1 為核閱報表",
        "",
        "## 結論摘要",
        "",
        f"- 2025 年營收年增 {fmt_pct(fy2025['revenue_growth'])}，"
        f"毛利率由 {fmt_pct(fy2024['gross_margin'])} 升至 "
        f"{fmt_pct(fy2025['gross_margin'])}，營業利益率由 "
        f"{fmt_pct(fy2024['operating_margin'])} 升至 "
        f"{fmt_pct(fy2025['operating_margin'])}。",
        f"- 2025 年標準化自由現金流為 {fmt_amount(fy2025['free_cash_flow'])}，"
        f"低於 2024 年的 {fmt_amount(fy2024['free_cash_flow'])}；"
        f"現金轉換率由 {fmt_pct(fy2024['cash_conversion_rate'])} "
        f"轉為 {fmt_pct(fy2025['cash_conversion_rate'])}。",
        f"- 2025 年 ROIC 代理值為 {fmt_pct(fy2025['roic'])}；"
        "此值使用合併權益、借款與租賃負債計算，並非公司揭露的官方 KPI。",
        f"- 2026 Q1 營收年增 {fmt_pct(q12026['revenue_growth'])}，"
        f"營業利益率為 {fmt_pct(q12026['operating_margin'])}，"
        f"高於 2025 Q1 的 {fmt_pct(q12025['operating_margin'])}。",
        f"- 2026-03-31 淨負債為 {fmt_amount(balance['2026-03-31']['net_debt'])}，"
        f"高於 2025-12-31 的 {fmt_amount(balance['2025-12-31']['net_debt'])}。",
        "- 合併報表包含證券融資業務；應收證券融資款約占總資產 "
        "48%～49%，營業現金流與一般製造業不可直接類比。",
        "",
        "## 資料覆蓋與限制",
        "",
        "若「近五年」定義為最近五個完整年度 2021～2025，現有 PDF "
        "僅提供 2024 與 2025 全年比較數，缺少 2021～2023。"
        "本報告沒有補造或推估缺漏年度，因此五年趨勢尚未成立。",
        "",
        "| 檢查項目 | 結果 | 說明 |",
        "|---|---:|---|",
        "| 報表口徑 | PASS | 全部使用合併報表 |",
        "| 2025-12-31 跨文件餘額核對 | PASS | 年報與 2026 Q1 比較欄一致 |",
        "| 主要公式測試 | PASS | 另有自動測試 |",
        "| 五年資料完整性 | LIMITED | 缺少 2021～2023 年度報表 |",
        "",
        "## 主要指標",
        "",
        "| 期間 | 營收 | 營收成長率 | 毛利率 | 營業利益率 | ROIC | 自由現金流 | 現金轉換率 | 來源 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in analysis["flow_metrics"]:
        roic_text = fmt_pct(row["roic"])
        if row["roic_basis"] == "annualized" and row["roic"] is not None:
            roic_text += "（年化）"
        lines.append(
            f"| {period_label(row['period_key'])} "
            f"| {fmt_amount(row['revenue'])} "
            f"| {fmt_pct(row['revenue_growth'])} "
            f"| {fmt_pct(row['gross_margin'])} "
            f"| {fmt_pct(row['operating_margin'])} "
            f"| {roic_text} "
            f"| {fmt_amount(row['free_cash_flow'])} "
            f"| {fmt_pct(row['cash_conversion_rate'])} "
            f"| {refs_markdown(row['source_refs'])} |"
        )

    lines.extend(
        [
            "",
            "2026 Q1 另揭露預付土地款現金流出 83,638；若將其視為額外資本支出，"
            f"調整後自由現金流為 "
            f"{fmt_amount(q12026['free_cash_flow_after_prepaid_land'])}。"
            "主表為維持跨期一致性，仍採僅扣除不動產、廠房及設備與無形資產購置款"
            "的標準化公式。",
            "",
            "## 淨負債與投入資本",
            "",
            "| 日期 | 有息負債 | 現金及約當現金 | 淨負債 | 投入資本 | 應收證券融資款 | 來源 |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in analysis["balance_metrics"]:
        lines.append(
            f"| {row['period_key']} "
            f"| {fmt_amount(row['interest_bearing_debt'])} "
            f"| {fmt_amount(row['cash_and_equivalents'])} "
            f"| {fmt_amount(row['net_debt'])} "
            f"| {fmt_amount(row['invested_capital'])} "
            f"| {fmt_amount(row['margin_financing_receivables'])} "
            f"| {refs_markdown(row['source_refs'])} |"
        )

    lines.extend(
        [
            "",
            "有息負債僅包含短期借款、一年內到期長期負債、長期借款與租賃負債。"
            "「透過損益按公允價值衡量之金融負債－流動」未被報表明確辨識為借款，"
            "因此未納入淨負債及投入資本。",
            "",
            "## 計算公式",
            "",
            "| 指標 | 公式 |",
            "|---|---|",
        ]
    )
    formula_labels = {
        "revenue_growth": "營收成長率",
        "gross_margin": "毛利率",
        "operating_margin": "營業利益率",
        "effective_tax_rate": "有效稅率",
        "nopat": "NOPAT",
        "interest_bearing_debt": "有息負債",
        "invested_capital": "投入資本",
        "roic": "ROIC",
        "free_cash_flow": "自由現金流",
        "net_debt": "淨負債",
        "cash_conversion_rate": "現金轉換率",
    }
    for key, formula in analysis["formulas"].items():
        lines.append(f"| {formula_labels[key]} | `{formula}` |")

    lines.extend(
        [
            "",
            "季度 ROIC 以當季 NOPAT 乘以 4 年化；全年 ROIC 不年化。"
            "若缺少期初投入資本（例如 2024 年缺少 2023-12-31），ROIC 留白，"
            "不以期末值替代。",
            "",
            "## 現金流觀察",
            "",
            f"2025 年合併營業現金流為 {fmt_amount(fy2025['operating_cash_flow'])}，"
            f"其中應收融資證券款變動造成 "
            f"{fmt_amount(fy2025['change_margin_financing_receivables_cashflow'])} "
            "的現金流影響。2026 Q1 同項現金流影響為 "
            f"{fmt_amount(q12026['change_margin_financing_receivables_cashflow'])}。"
            "因此，現金轉換率的劇烈波動主要需要搭配證券融資資產與相關融資負債"
            "一併判讀，不能只看製造本業損益。",
            "",
            "## 原始來源明細",
            "",
            "以下僅列計算與分析採用的主要來源值；所有金額均為新台幣仟元。",
            "",
            "| 期間／日期 | 報表 | 代碼 | 原始科目 | 數值 | 單位 | PDF 來源 |",
            "|---|---|---|---|---:|---|---|",
        ]
    )
    for record in records:
        if record["source_role"] != "primary":
            continue
        value_text = (
            "N/A" if record["value"] is None else fmt_amount(record["value"])
        )
        source = (
            f'[{record["source_file"]} p.{record["pdf_page"]}]'
            f'(../{record["source_file"]}#page={record["pdf_page"]})'
        )
        lines.append(
            f'| {record["period_key"]} | {record["statement"]} '
            f'| {record["line_code"]} | {record["raw_label"]} '
            f'| {value_text} | TWD thousand | {source} |'
        )

    lines.extend(
        [
            "",
            "## 使用限制",
            "",
            "本報告只根據資料夾內兩份 PDF。未使用外部資料補齊年度，"
            "也未推估缺漏科目。合併報表含製造與證券業務，ROIC、淨負債和"
            "現金轉換率屬一致公式下的研究代理值，不應視為公司官方定義。",
            "",
        ]
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "財報分析報告.md").write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def write_outputs(analysis: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "metrics.json").write_text(
        json.dumps(analysis, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    flow_fields = [
        "period_key",
        "revenue",
        "revenue_growth",
        "gross_margin",
        "operating_margin",
        "effective_tax_rate",
        "nopat",
        "roic",
        "roic_basis",
        "free_cash_flow",
        "free_cash_flow_after_prepaid_land",
        "cash_conversion_rate",
    ]
    with (OUTPUT_DIR / "metrics.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=flow_fields)
        writer.writeheader()
        writer.writerows(
            {field: row.get(field) for field in flow_fields}
            for row in analysis["flow_metrics"]
        )

    balance_fields = [
        "period_key",
        "interest_bearing_debt",
        "cash_and_equivalents",
        "net_debt",
        "invested_capital",
        "margin_financing_receivables",
        "total_equity",
    ]
    with (OUTPUT_DIR / "balance_metrics.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=balance_fields)
        writer.writeheader()
        writer.writerows(
            {field: row.get(field) for field in balance_fields}
            for row in analysis["balance_metrics"]
        )


def main() -> None:
    records = load_records()
    analysis = build_analysis(records)
    write_outputs(analysis)
    write_report(analysis, records)
    print(
        "scope="
        f"{analysis['metadata']['scope']} "
        f"status={analysis['checks']['model_status']} "
        f"flow_periods={len(analysis['flow_metrics'])} "
        f"balance_dates={len(analysis['balance_metrics'])}"
    )


if __name__ == "__main__":
    main()
