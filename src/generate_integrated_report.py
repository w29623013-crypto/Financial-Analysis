from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
COMPANY_DIR = ROOT / "companies" / "2415_錩新"
DATA_PATH = COMPANY_DIR / "data" / "output" / "2415_錩新_integrated_analysis.json"
REPORT_PATH = COMPANY_DIR / "reports" / "2415_錩新_財報分析報告.md"


def amount(value: float | int | None) -> str:
    if value is None:
        return "N/A"
    rounded = round(float(value))
    return f"({abs(rounded):,})" if rounded < 0 else f"{rounded:,}"


def pct(value: float | None, decimals: int = 1) -> str:
    return "N/A" if value is None else f"{value:.{decimals}%}"


def multiple(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.2f}x"


def per_share(value: float | None) -> str:
    return "N/A" if value is None else f"NT${value:.2f}"


def source_links(
    payload: dict[str, Any],
    period: str,
    metrics: set[str],
) -> str:
    refs = []
    seen = set()
    for row in payload["source_records"]:
        if row["period"] != period or row["metric_key"] not in metrics:
            continue
        key = (row["source_file"], row["pdf_page"])
        if key in seen:
            continue
        seen.add(key)
        refs.append(
            f'[{row["source_file"]} p.{row["pdf_page"]}]'
            f'(../source_pdfs/{row["source_file"]}#page={row["pdf_page"]})'
        )
    return "、".join(refs)


def main() -> None:
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    annual = payload["annual_metrics"]
    quarters = payload["quarter_metrics"]
    balances = payload["balance_metrics"]
    history = payload["valuation_history"]
    peers = payload["peer_valuation"]
    dcf = payload["dcf"]
    market = payload["market"]
    improvement = payload["improvement_summary"]
    diagnostics = payload["generic_diagnostics"]

    lines = [
        "# 錩新科技（2415）五年財報與估值分析",
        "",
        f"- 分析日期：{payload['metadata']['analysis_date']}",
        f"- 市場資料日：{payload['metadata']['market_data_as_of']}",
        "- 報表範圍：錩新科技股份有限公司及子公司之合併財務報表；未混用個體報表",
        "- 財務金額單位：新台幣仟元；股價與每股價值單位為新台幣元",
        "- 本報告為研究模型，不構成投資建議",
        "",
        "## 結論：近期改善，但五年並未全面變好",
        "",
        improvement["conclusion"],
        "",
        f"- FY2021 至 FY2025 營收 CAGR 為 {pct(improvement['revenue_cagr_2021_2025'])}；"
        f"FY2025 營收為 {amount(annual[-1]['revenue'])}，仍略低於 FY2021 的 "
        f"{amount(annual[0]['revenue'])}。",
        f"- 毛利率由 FY2021 的 {pct(annual[0]['gross_margin'])} 降至 FY2025 的 "
        f"{pct(annual[-1]['gross_margin'])}；營業利益率由 "
        f"{pct(annual[0]['operating_margin'])} 降至 {pct(annual[-1]['operating_margin'])}。"
        "不過 FY2025 已明顯高於 FY2022-FY2024。",
        f"- ROIC 由 FY2021 的 {pct(annual[0]['roic'])} 降至 FY2025 的 "
        f"{pct(annual[-1]['roic'])}，說明資本效率尚未回到 2021 水準。",
        f"- 報表口徑 FCF 在 FY2025 為 {amount(annual[-1]['reported_free_cash_flow'])}，"
        "主要受到證券融資／交割相關營運資金波動影響；排除相關項目的核心 FCFF 代理值則為 "
        f"{amount(annual[-1]['core_fcff_proxy'])}，較 FY2024 的 "
        f"{amount(annual[-2]['core_fcff_proxy'])} 改善。",
        f"- 2026 Q1 營收年增 {pct(quarters[-1]['revenue_growth'])}，營業利益率 "
        f"{pct(quarters[-1]['operating_margin'])}，高於 2025 Q1 的 "
        f"{pct(quarters[0]['operating_margin'])}，短期營運動能仍偏正向。",
        "",
        "## 通用財務診斷",
        "",
        f"> {diagnostics['one_sentence_diagnosis']}",
        "",
        "| 模組 | 判斷 | 主要證據 |",
        "|---|---|---|",
        f"| 綜合分級 | {diagnostics['overall_grade']}：{diagnostics['overall_state']} | "
        f"FY2025 營收成長 {pct(diagnostics['revenue']['latest_annual_growth'])} |",
        f"| 獲利品質 | {diagnostics['profitability']['state']} | "
        f"營業利益增速－營收增速 "
        f"{pct(diagnostics['profitability']['operating_profit_growth_minus_revenue_growth'])} |",
        f"| 現金流 | 近三年 FCF 正數 {diagnostics['cash_flow']['positive_fcf_years_last_three']} 年 | "
        f"三年平均現金轉換率 "
        f"{pct(diagnostics['cash_flow']['three_year_average_cash_conversion'])} |",
        f"| 資本效率 | ROIC－WACC "
        f"{pct(diagnostics['capital_efficiency']['roic_minus_wacc'])} | "
        f"最新 ROIC {pct(diagnostics['capital_efficiency']['latest_roic'])} |",
        f"| 估值方法 | {diagnostics['valuation_suitability']['primary_method']} | "
        f"DCF 適用度：{diagnostics['valuation_suitability']['dcf_suitability']}；"
        f"{diagnostics['valuation_suitability']['reason']} |",
        f"| 轉型階段 | {diagnostics['transformation_stage']} | "
        "依營收、獲利與現金流交叉判斷 |",
        "",
        "尚未取得、因此未猜測的模組："
        + "、".join(diagnostics["unavailable_without_additional_sources"])
        + "。",
        "",
        "## 五年財務比較",
        "",
        "| 期間 | 營收 | 成長率 | 毛利率 | 營業利益率 | ROIC | 報表 FCF | 核心 FCFF 代理值 | 現金轉換率 | 原始來源 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    flow_metrics = {
        "revenue",
        "gross_profit",
        "operating_profit",
        "pretax_profit",
        "income_tax_expense",
        "net_income",
        "depreciation",
        "amortization",
        "operating_cash_flow",
        "capex_ppe_cashflow",
        "capex_intangible_cashflow",
        "core_nwc_change_proxy",
    }
    for row in annual:
        lines.append(
            f"| {row['period']} | {amount(row['revenue'])} | "
            f"{pct(row['revenue_growth'])} | {pct(row['gross_margin'])} | "
            f"{pct(row['operating_margin'])} | {pct(row['roic'])} | "
            f"{amount(row['reported_free_cash_flow'])} | "
            f"{amount(row['core_fcff_proxy'])} | "
            f"{pct(row['cash_conversion_rate'])} | "
            f"{source_links(payload, row['period'], flow_metrics)} |"
        )

    lines.extend(
        [
            "",
            "### 最新季度",
            "",
            "| 期間 | 營收 | 年增率 | 毛利率 | 營業利益率 | 報表 FCF | 現金轉換率 | 原始來源 |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in quarters:
        lines.append(
            f"| {row['period']} | {amount(row['revenue'])} | "
            f"{pct(row['revenue_growth'])} | {pct(row['gross_margin'])} | "
            f"{pct(row['operating_margin'])} | "
            f"{amount(row['reported_free_cash_flow'])} | "
            f"{pct(row['cash_conversion_rate'])} | "
            f"{source_links(payload, row['period'], flow_metrics)} |"
        )

    lines.extend(
        [
            "",
            "## 淨負債與資本結構",
            "",
            "| 日期 | 有息負債 | 現金 | 嚴格淨負債 | 流動金融資產 | 調整淨負債 | 投入資本 | 原始來源 |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    balance_metrics = {
        "cash_and_equivalents",
        "fvpl_financial_assets_current",
        "amortized_cost_financial_assets_current",
        "short_term_borrowings",
        "current_lease_liabilities",
        "current_portion_long_term_debt",
        "long_term_borrowings",
        "noncurrent_lease_liabilities",
        "total_equity",
    }
    for row in balances:
        lines.append(
            f"| {row['period']} | {amount(row['interest_bearing_debt'])} | "
            f"{amount(row['cash_and_equivalents'])} | "
            f"{amount(row['strict_net_debt'])} | "
            f"{amount(row['liquid_financial_assets'])} | "
            f"{amount(row['adjusted_net_debt'])} | "
            f"{amount(row['invested_capital'])} | "
            f"{source_links(payload, row['period'], balance_metrics)} |"
        )

    lines.extend(
        [
            "",
            "- 嚴格淨負債 = 有息負債 - 現金及約當現金。",
            "- 調整淨負債 = 嚴格淨負債 - 流動 FVPL 金融資產 - 流動按攤銷後成本金融資產。",
            "- 調整淨負債未扣除證券融資應收款，因其在本模型中視為金融子公司的營運資產。",
            "",
            "## 歷史估值區間",
            "",
            f"資料期間為 {history['period']}，共 {history['pb_stats']['count']} 個交易日 P/B 觀察值。"
            "P/E 在 2023 等低獲利期間會被放大或無法計算，因此需與 P/B 一起判讀。"
            f"資料來源：[TWSE 個股日本益比、殖利率及股價淨值比]"
            "(https://www.twse.com.tw/zh/trading/historical/bwibbu-day.html)。",
            "",
            "| 倍數 | P05 | P25 | 中位數 | P75 | P95 | 目前 |",
            "|---|---:|---:|---:|---:|---:|---:|",
            f"| P/E | {multiple(history['pe_stats']['p05'])} | "
            f"{multiple(history['pe_stats']['p25'])} | "
            f"{multiple(history['pe_stats']['median'])} | "
            f"{multiple(history['pe_stats']['p75'])} | "
            f"{multiple(history['pe_stats']['p95'])} | "
            f"{multiple(peers['rows'][0]['pe'])} |",
            f"| P/B | {multiple(history['pb_stats']['p05'])} | "
            f"{multiple(history['pb_stats']['p25'])} | "
            f"{multiple(history['pb_stats']['median'])} | "
            f"{multiple(history['pb_stats']['p75'])} | "
            f"{multiple(history['pb_stats']['p95'])} | "
            f"{multiple(peers['rows'][0]['pb'])} |",
            "",
            f"目前 P/E {multiple(peers['rows'][0]['pe'])} 接近歷史 P25 "
            f"{multiple(history['pe_stats']['p25'])}；目前 P/B "
            f"{multiple(peers['rows'][0]['pb'])} 高於歷史中位數 "
            f"{multiple(history['pb_stats']['median'])}、低於 P75 "
            f"{multiple(history['pb_stats']['p75'])}。兩個指標給出的訊號並不一致。",
            "",
            "## DCF",
            "",
            f"估值基準日為 {dcf['valuation_date']}，市場收盤價 "
            f"{per_share(market['closing_price'])}。股價來源："
            f"[TWSE STOCK_DAY_ALL]({market['source_url']})。",
            "",
            "### Base Case 主要假設",
            "",
            "| 假設 | 數值 | 性質／來源 |",
            "|---|---:|---|",
            f"| 2026E-2030E 營收成長 | "
            f"{' / '.join(pct(x) for x in dcf['cases']['Base']['revenue_growth'])} | "
            "分析假設；2026E 參考 2026 Q1 的 14.5% 年增後保守下修 |",
            f"| 2026E-2030E EBIT margin | "
            f"{' / '.join(pct(x) for x in dcf['cases']['Base']['operating_margin'])} | "
            "分析假設；介於 2026 Q1 的 11.1% 與 FY2025 的 14.6% 之間 |",
            f"| 標準化稅率 | {pct(dcf['tax_rate'])} | FY2021-FY2025 有效稅率中位數 |",
            f"| D&A / Revenue | {pct(dcf['cases']['Base']['da_pct_revenue'])} | 分析假設；接近五年歷史水準 |",
            f"| Capex / Revenue | {pct(dcf['cases']['Base']['capex_pct_revenue'])} | 分析假設；接近五年歷史水準 |",
            f"| Core NWC / 增量營收 | {pct(dcf['cases']['Base']['nwc_pct_incremental_revenue'])} | "
            "分析假設；排除證券融資／交割 |",
            f"| WACC | {pct(dcf['cases']['Base']['wacc'])} | 分析假設；"
            f"無風險利率採台灣 10 年公債 {pct(dcf['risk_free_rate'], 3)}，"
            f"[中央銀行來源]({dcf['risk_free_source']}) |",
            f"| 終值成長率 | {pct(dcf['cases']['Base']['terminal_growth'])} | 分析假設 |",
            "",
            "DCF 公式：`FCFF = NOPAT + D&A - Capex - Change in NWC`；"
            "`Terminal Value = FCFF(n+1) / (WACC - g)`；"
            "`Equity Value = Enterprise Value - Adjusted Net Debt`。",
            "",
            "### 情境結果",
            "",
            "| 情境 | WACC | 終值成長率 | EV | Equity Value | 每股價值 | 相對市價 |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for name in ("Bear", "Base", "Bull"):
        row = dcf["cases"][name]
        lines.append(
            f"| {name} | {pct(row['wacc'])} | {pct(row['terminal_growth'])} | "
            f"{amount(row['enterprise_value'])} | {amount(row['equity_value'])} | "
            f"{per_share(row['value_per_share'])} | "
            f"{pct(row['value_per_share'] / market['closing_price'] - 1)} |"
        )

    lines.extend(
        [
            "",
            "Base Case 每股價值高於市價，但 Bear 與 Bull 的分布極寬，代表結果主要受到長期利潤率、"
            "資本成本與混合業務的資產負債調整影響，不能把 Base Case 當成單一目標價。",
            "",
            "## 反向 DCF",
            "",
            f"在 Base WACC {pct(dcf['cases']['Base']['wacc'])}、終值成長率 "
            f"{pct(dcf['cases']['Base']['terminal_growth'])} 與 Base 利潤率路徑下，"
            f"目前股價約隱含未來五年固定營收成長率 "
            f"{pct(dcf['reverse_growth_implied']['growth'])}。",
            "",
            f"若維持 Base 營收成長路徑，目前股價約隱含固定營業利益率 "
            f"{pct(dcf['reverse_margin_implied']['operating_margin'])}。"
            "這兩個反向結果是獨立求解，不能同時視為市場唯一假設。",
            "",
            "## DCF 敏感度",
            "",
            "| WACC \\ TGR | "
            + " | ".join(pct(x) for x in dcf["sensitivity_terminal_growth"])
            + " |",
            "|---|" + "---:|" * len(dcf["sensitivity_terminal_growth"]),
        ]
    )
    for row in dcf["sensitivity"]:
        lines.append(
            f"| {pct(row['wacc'])} | "
            + " | ".join(per_share(value) for value in row["values"])
            + " |"
        )

    lines.extend(
        [
            "",
            "## 同業估值比較",
            "",
            f"來源：[TWSE BWIBBU_ALL]"
            f"({peers['rows'][0]['source_url']})，資料日 2026-07-24。",
            "",
            "| 公司 | P/E | P/B | 殖利率 |",
            "|---|---:|---:|---:|",
        ]
    )
    for row in peers["rows"]:
        lines.append(
            f"| {row['code']} {row['name']} | {multiple(row['pe'])} | "
            f"{multiple(row['pb'])} | {pct(row['dividend_yield'])} |"
        )
    lines.extend(
        [
            f"| 同業中位數（不含錩新） | {multiple(peers['peer_medians']['pe'])} | "
            f"{multiple(peers['peer_medians']['pb'])} | "
            f"{pct(peers['peer_medians']['dividend_yield'])} |",
            "",
            f"- 同業中位數 P/E 隱含價格：{per_share(peers['implied_price_peer_median_pe'])}。",
            f"- 同業中位數 P/B 隱含價格：{per_share(peers['implied_price_peer_median_pb'])}。",
            f"- 目前股價：{per_share(market['closing_price'])}。目前錩新 P/E 與 P/B 均高於選定同業中位數。",
            f"- 同業選擇說明：{peers['selection_note']}",
            "",
            "## 主要公式與口徑",
            "",
            "| 指標 | 公式 |",
            "|---|---|",
        ]
    )
    formula_labels = {
        "revenue_growth": "營收成長率",
        "gross_margin": "毛利率",
        "operating_margin": "營業利益率",
        "nopat": "NOPAT",
        "roic": "ROIC",
        "reported_fcf": "報表口徑自由現金流",
        "core_fcff_proxy": "核心 FCFF 代理值",
        "strict_net_debt": "嚴格淨負債",
        "adjusted_net_debt": "調整淨負債",
        "dcf_fcff": "DCF FCFF",
        "terminal_value": "終值",
        "equity_value": "股權價值",
    }
    for key, formula in payload["formulas"].items():
        lines.append(f"| {formula_labels[key]} | `{formula}` |")

    validation = payload["validation"]
    lines.extend(
        [
            "",
            "## 產出驗證",
            "",
            f"- 資料契約：**{validation['status']}**（版本 {validation['schema_version']}）。",
            f"- 已驗證來源紀錄：{validation['source_record_count']} 筆，"
            f"來源檔案：{validation['source_file_count']} 份。",
            f"- 報表口徑：`{validation['reporting_scope']}`。",
            "- 驗證範圍：來源可追溯性、檔案雜湊、報表口徑、期間、幣別與單位、"
            "行情時效、必要公式及財務公式重算。",
        ]
    )

    lines.extend(
        [
            "",
            "## 資料限制",
            "",
            "1. FY2021 數字取自 2022 年查核報告的比較欄；2020 年末資產負債表取自掃描版 "
            "2021 年查核報告第 9 頁，已明確標示為人工視覺轉錄。其餘主要報表數字使用逐頁文字擷取。",
            "2. 合併報表包含製造業及越南富鑫證券相關資產、負債與營運資金；傳統製造業 DCF "
            "不是精確的 SOTP。",
            "3. DCF 的成長、利潤率、WACC、終值成長與核心 NWC 比例均為明確標示的分析假設，"
            "不是缺漏財務數據的猜測，也不是公司指引。",
            "4. 同業公司的規模、產品組合、地區與證券子公司結構不同，相對估值需保留折價或溢價判斷。",
            "",
        ]
    )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(REPORT_PATH)


if __name__ == "__main__":
    main()
