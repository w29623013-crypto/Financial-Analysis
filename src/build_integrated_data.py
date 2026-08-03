from __future__ import annotations

import glob
import json
import math
import statistics
from datetime import date
from pathlib import Path
from typing import Any

try:
    from src.generic_diagnostics import build_generic_diagnostics
except ModuleNotFoundError:
    from generic_diagnostics import build_generic_diagnostics

try:
    from src.data_contract import validate_analysis_payload
except ModuleNotFoundError:
    from data_contract import validate_analysis_payload

try:
    from src.financial_metrics import (
        cash_conversion_rate,
        effective_tax_rate,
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


ROOT = Path(__file__).resolve().parents[1]
COMPANY_DIR = ROOT / "companies" / "2415_錩新"
EXTRACTED = COMPANY_DIR / "data" / "extracted"
MARKET_RAW = COMPANY_DIR / "data" / "market" / "raw"
OUTPUT = COMPANY_DIR / "data" / "output"

ANNUAL_SOURCES = {
    2021: {
        "file": "202204_2415_AI1.pdf",
        "income_pages": (10, 11),
        "cash_pages": (14, 15),
        "value_role": "comparative",
    },
    2022: {
        "file": "202204_2415_AI1.pdf",
        "income_pages": (10, 11),
        "cash_pages": (14, 15),
        "value_role": "primary",
    },
    2023: {
        "file": "202304_2415_AI1.pdf",
        "income_pages": (10, 11),
        "cash_pages": (14, 15),
        "value_role": "primary",
    },
    2024: {
        "file": "202504_2415_AI1_20260727_184753.pdf",
        "income_pages": (9, 10),
        "cash_pages": (13, 14),
        "value_role": "comparative",
    },
    2025: {
        "file": "202504_2415_AI1_20260727_184753.pdf",
        "income_pages": (9, 10),
        "cash_pages": (13, 14),
        "value_role": "primary",
    },
}

BALANCE_SOURCES = {
    2020: {
        "file": "202104_2415_AI1.pdf",
        "page": 9,
        "value_role": "comparative",
        "method": "manual visual transcription from scanned audited statement",
    },
    2021: {
        "file": "202204_2415_AI1.pdf",
        "page": 9,
        "value_role": "comparative",
        "method": "pdfplumber text extraction",
    },
    2022: {
        "file": "202204_2415_AI1.pdf",
        "page": 9,
        "value_role": "primary",
        "method": "pdfplumber text extraction",
    },
    2023: {
        "file": "202304_2415_AI1.pdf",
        "page": 9,
        "value_role": "primary",
        "method": "pdfplumber text extraction",
    },
    2024: {
        "file": "202504_2415_AI1_20260727_184753.pdf",
        "page": 8,
        "value_role": "comparative",
        "method": "pdfplumber text extraction",
    },
    2025: {
        "file": "202504_2415_AI1_20260727_184753.pdf",
        "page": 8,
        "value_role": "primary",
        "method": "pdfplumber text extraction",
    },
    "2026Q1": {
        "file": "202601_2415_AI1_20260727_184652.pdf",
        "page": 5,
        "value_role": "primary",
        "method": "pdfplumber text extraction",
    },
}

# Values are exact TWD thousands transcribed from the cited audited consolidated
# statements. 2021 values are the comparative column in the 2022 audited report.
ANNUAL_VALUES = {
    2021: {
        "revenue": 2_447_290,
        "gross_profit": 745_508,
        "operating_profit": 435_686,
        "pretax_profit": 428_203,
        "income_tax_expense": 119_753,
        "net_income": 308_450,
        "depreciation": 196_568,
        "amortization": 22_536,
        "operating_cash_flow": -1_892_028,
        "capex_ppe_cashflow": -118_662,
        "capex_intangible_cashflow": -3_979,
        "core_nwc_change_proxy": 415_583,
    },
    2022: {
        "revenue": 2_345_734,
        "gross_profit": 569_509,
        "operating_profit": 143_894,
        "pretax_profit": 56_682,
        "income_tax_expense": 18_076,
        "net_income": 38_606,
        "depreciation": 206_631,
        "amortization": 31_049,
        "operating_cash_flow": 1_841_993,
        "capex_ppe_cashflow": -101_868,
        "capex_intangible_cashflow": -6_912,
        "core_nwc_change_proxy": -317_531,
    },
    2023: {
        "revenue": 2_263_807,
        "gross_profit": 622_620,
        "operating_profit": 175_669,
        "pretax_profit": 20_120,
        "income_tax_expense": 9_859,
        "net_income": 10_261,
        "depreciation": 230_124,
        "amortization": 22_970,
        "operating_cash_flow": -448_434,
        "capex_ppe_cashflow": -51_734,
        "capex_intangible_cashflow": -2_740,
        "core_nwc_change_proxy": -258_653,
    },
    2024: {
        "revenue": 2_287_819,
        "gross_profit": 543_514,
        "operating_profit": 230_096,
        "pretax_profit": 154_248,
        "income_tax_expense": 53_505,
        "net_income": 100_743,
        "depreciation": 227_172,
        "amortization": 13_095,
        "operating_cash_flow": 483_817,
        "capex_ppe_cashflow": -74_955,
        "capex_intangible_cashflow": -14_602,
        "core_nwc_change_proxy": 75_669,
    },
    2025: {
        "revenue": 2_365_546,
        "gross_profit": 629_256,
        "operating_profit": 346_165,
        "pretax_profit": 317_530,
        "income_tax_expense": 100_736,
        "net_income": 216_794,
        "depreciation": 202_795,
        "amortization": 10_125,
        "operating_cash_flow": -1_031_491,
        "capex_ppe_cashflow": -72_878,
        "capex_intangible_cashflow": -3_763,
        "core_nwc_change_proxy": -52_271,
    },
}

Q1_VALUES = {
    "2025Q1": {
        "revenue": 538_704,
        "gross_profit": 132_317,
        "operating_profit": 51_874,
        "pretax_profit": 44_423,
        "income_tax_expense": 17_774,
        "net_income": 26_649,
        "operating_cash_flow": -769_216,
        "capex_ppe_cashflow": -5_440,
        "capex_intangible_cashflow": -852,
    },
    "2026Q1": {
        "revenue": 616_855,
        "gross_profit": 153_539,
        "operating_profit": 68_694,
        "pretax_profit": 63_743,
        "income_tax_expense": 21_189,
        "net_income": 42_554,
        "operating_cash_flow": -115_957,
        "capex_ppe_cashflow": -29_577,
        "capex_intangible_cashflow": -680,
    },
}

BALANCE_VALUES = {
    2020: {
        "cash_and_equivalents": 458_744,
        "fvpl_financial_assets_current": 74_599,
        "amortized_cost_financial_assets_current": 2_458_293,
        "short_term_borrowings": 1_610_779,
        "current_lease_liabilities": 22_489,
        "current_portion_long_term_debt": 45_847,
        "long_term_borrowings": 552_395,
        "noncurrent_lease_liabilities": 62_760,
        "total_equity": 2_080_241,
    },
    2021: {
        "cash_and_equivalents": 525_627,
        "fvpl_financial_assets_current": 85_879,
        "amortized_cost_financial_assets_current": 5_303_899,
        "short_term_borrowings": 3_803_605,
        "current_lease_liabilities": 39_644,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 625_774,
        "noncurrent_lease_liabilities": 107_058,
        "total_equity": 2_620_734,
    },
    2022: {
        "cash_and_equivalents": 1_251_746,
        "fvpl_financial_assets_current": 77_822,
        "amortized_cost_financial_assets_current": 3_669_624,
        "short_term_borrowings": 3_327_092,
        "current_lease_liabilities": 38_199,
        "current_portion_long_term_debt": 152_429,
        "long_term_borrowings": 480_072,
        "noncurrent_lease_liabilities": 83_920,
        "total_equity": 2_777_974,
    },
    2023: {
        "cash_and_equivalents": 452_742,
        "fvpl_financial_assets_current": 182_771,
        "amortized_cost_financial_assets_current": 924_871,
        "short_term_borrowings": 3_168_240,
        "current_lease_liabilities": 43_234,
        "current_portion_long_term_debt": 83_857,
        "long_term_borrowings": 546_214,
        "noncurrent_lease_liabilities": 67_838,
        "total_equity": 2_655_303,
    },
    2024: {
        "cash_and_equivalents": 477_489,
        "fvpl_financial_assets_current": 174_542,
        "amortized_cost_financial_assets_current": 958_375,
        "short_term_borrowings": 2_360_349,
        "current_lease_liabilities": 45_013,
        "current_portion_long_term_debt": 92_524,
        "long_term_borrowings": 713_690,
        "noncurrent_lease_liabilities": 41_098,
        "total_equity": 3_205_844,
    },
    2025: {
        "cash_and_equivalents": 541_755,
        "fvpl_financial_assets_current": 302_441,
        "amortized_cost_financial_assets_current": 813_859,
        "short_term_borrowings": 4_101_763,
        "current_lease_liabilities": 36_035,
        "current_portion_long_term_debt": 92_857,
        "long_term_borrowings": 620_833,
        "noncurrent_lease_liabilities": 17_796,
        "total_equity": 3_088_617,
    },
    "2026Q1": {
        "cash_and_equivalents": 670_954,
        "fvpl_financial_assets_current": 322_707,
        "amortized_cost_financial_assets_current": 791_249,
        "short_term_borrowings": 4_442_658,
        "current_lease_liabilities": 31_332,
        "current_portion_long_term_debt": 92_857,
        "long_term_borrowings": 608_333,
        "noncurrent_lease_liabilities": 14_273,
        "total_equity": 3_202_021,
    },
}

METRIC_CODES = {
    "revenue": "4000",
    "gross_profit": "5900",
    "operating_profit": "6900",
    "pretax_profit": "7900",
    "income_tax_expense": "7950",
    "net_income": "8200",
    "depreciation": "A20100",
    "amortization": "A20200",
    "operating_cash_flow": "AAAA",
    "capex_ppe_cashflow": "B02700",
    "capex_intangible_cashflow": "B04500",
    "cash_and_equivalents": "1100",
    "fvpl_financial_assets_current": "1110",
    "amortized_cost_financial_assets_current": "1136",
    "short_term_borrowings": "2100",
    "current_lease_liabilities": "2280",
    "current_portion_long_term_debt": "2320/2365",
    "long_term_borrowings": "2540",
    "noncurrent_lease_liabilities": "2580",
    "total_equity": "3XXX",
}

METRIC_LABELS = {
    "revenue": "營業收入合計",
    "gross_profit": "營業毛利",
    "operating_profit": "營業淨利",
    "pretax_profit": "稅前淨利",
    "income_tax_expense": "所得稅費用",
    "net_income": "本年度淨利",
    "depreciation": "折舊費用",
    "amortization": "攤銷費用",
    "operating_cash_flow": "營業活動之淨現金流入（出）",
    "capex_ppe_cashflow": "購置不動產、廠房及設備",
    "capex_intangible_cashflow": "購置無形資產",
    "core_nwc_change_proxy": "核心營運資金變動代理值",
    "cash_and_equivalents": "現金及約當現金",
    "fvpl_financial_assets_current": "流動透過損益按公允價值衡量金融資產",
    "amortized_cost_financial_assets_current": "流動按攤銷後成本衡量金融資產",
    "short_term_borrowings": "短期借款",
    "current_lease_liabilities": "流動租賃負債",
    "current_portion_long_term_debt": "一年內到期長期負債",
    "long_term_borrowings": "長期借款",
    "noncurrent_lease_liabilities": "非流動租賃負債",
    "total_equity": "權益總計",
}


def load_manifest_map() -> dict[str, dict[str, Any]]:
    payload = json.loads((EXTRACTED / "manifest.json").read_text(encoding="utf-8"))
    return {row["source_file"]: row for row in payload["documents"]}


def record(
    manifests: dict[str, dict[str, Any]],
    period: str,
    metric: str,
    value: int | float,
    source_file: str,
    page: int,
    source_role: str,
    method: str = "pdfplumber text extraction",
    formula: str | None = None,
) -> dict[str, Any]:
    return {
        "record_id": f"{period}:{metric}",
        "company": "錩新科技股份有限公司及子公司",
        "stock_code": "2415",
        "scope": "consolidated",
        "period": period,
        "metric_key": metric,
        "metric_label": METRIC_LABELS[metric],
        "line_code": METRIC_CODES.get(metric, "derived"),
        "value": value,
        "currency": "TWD",
        "unit": "thousand",
        "source_file": source_file,
        "source_sha256": manifests[source_file]["source_sha256"],
        "pdf_page": page,
        "source_role": source_role,
        "extraction_method": method,
        "formula": formula,
    }


def build_source_records() -> list[dict[str, Any]]:
    manifests = load_manifest_map()
    rows: list[dict[str, Any]] = []
    for year, values in ANNUAL_VALUES.items():
        source = ANNUAL_SOURCES[year]
        for metric, value in values.items():
            if metric == "core_nwc_change_proxy":
                page = source["cash_pages"][0]
                rows.append(
                    record(
                        manifests,
                        f"FY{year}",
                        metric,
                        value,
                        source["file"],
                        page,
                        source["value_role"],
                        formula=(
                            "-(cash-flow impacts of accounts receivable + inventory + "
                            "prepayments + other current assets + accounts payable + "
                            "other current liabilities); securities settlement/financing "
                            "and ambiguous other receivable/payable lines excluded"
                        ),
                    )
                )
                continue
            page = (
                source["income_pages"][0]
                if metric in {"revenue", "gross_profit", "operating_profit"}
                else source["income_pages"][1]
                if metric in {"pretax_profit", "income_tax_expense", "net_income"}
                else source["cash_pages"][0]
                if metric in {"depreciation", "amortization"}
                else source["cash_pages"][1]
            )
            rows.append(
                record(
                    manifests,
                    f"FY{year}",
                    metric,
                    value,
                    source["file"],
                    page,
                    source["value_role"],
                )
            )

    quarter_source = "202601_2415_AI1_20260727_184652.pdf"
    for period, values in Q1_VALUES.items():
        for metric, value in values.items():
            page = (
                6
                if metric in {
                    "revenue",
                    "gross_profit",
                    "operating_profit",
                    "pretax_profit",
                    "income_tax_expense",
                }
                else 7
                if metric == "net_income"
                else 10
            )
            rows.append(
                record(
                    manifests,
                    period,
                    metric,
                    value,
                    quarter_source,
                    page,
                    "primary" if period == "2026Q1" else "comparative",
                )
            )

    for period_key, values in BALANCE_VALUES.items():
        source = BALANCE_SOURCES[period_key]
        period = f"{period_key}-12-31" if isinstance(period_key, int) else "2026-03-31"
        for metric, value in values.items():
            rows.append(
                record(
                    manifests,
                    period,
                    metric,
                    value,
                    source["file"],
                    source["page"],
                    source["value_role"],
                    method=source["method"],
                )
            )
    return rows


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * pct
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def parse_valuation_history() -> dict[str, Any]:
    observations: list[dict[str, Any]] = []
    for path_text in sorted(glob.glob(str(MARKET_RAW / "BWIBBU_2415_20*.json"))):
        payload = json.loads(Path(path_text).read_text(encoding="utf-8"))
        for row in payload.get("data", []):
            def numeric(index: int) -> float | None:
                try:
                    return float(row[index])
                except (ValueError, TypeError, IndexError):
                    return None

            observations.append(
                {
                    "date": row[0],
                    "dividend_yield": numeric(1),
                    "pe": numeric(3),
                    "pb": numeric(4),
                    "source_url": (
                        "https://www.twse.com.tw/zh/trading/historical/"
                        "bwibbu-day.html"
                    ),
                }
            )
    deduped = {row["date"]: row for row in observations}
    observations = [deduped[key] for key in sorted(deduped)]

    def stats(key: str) -> dict[str, float | int | None]:
        values = [row[key] for row in observations if row[key] is not None]
        return {
            "count": len(values),
            "min": percentile(values, 0.0),
            "p05": percentile(values, 0.05),
            "p25": percentile(values, 0.25),
            "median": percentile(values, 0.50),
            "p75": percentile(values, 0.75),
            "p95": percentile(values, 0.95),
            "max": percentile(values, 1.0),
        }

    return {
        "period": "2020-07 through 2026-07 (trading-day observations)",
        "observations": observations,
        "pe_stats": stats("pe"),
        "pb_stats": stats("pb"),
        "dividend_yield_stats": stats("dividend_yield"),
    }


def load_latest_market() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    prices = json.loads(
        (MARKET_RAW / "STOCK_DAY_ALL_latest.json").read_text(encoding="utf-8")
    )
    valuations = json.loads(
        (MARKET_RAW / "BWIBBU_ALL_latest.json").read_text(encoding="utf-8")
    )
    price_row = next(row for row in prices if row["Code"] == "2415")
    val_map = {row["Code"]: row for row in valuations}
    peer_codes = ["2415", "2439", "4915", "5225"]
    peer_rows = []
    for code in peer_codes:
        row = val_map[code]
        peer_rows.append(
            {
                "code": code,
                "name": row["Name"],
                "pe": float(row["PEratio"]) if row["PEratio"] else None,
                "pb": float(row["PBratio"]) if row["PBratio"] else None,
                "dividend_yield": (
                    float(row["DividendYield"]) / 100
                    if row["DividendYield"]
                    else None
                ),
                "as_of": row["Date"],
                "source_url": (
                    "https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL"
                ),
            }
        )
    market = {
        "as_of": price_row["Date"],
        "closing_price": float(price_row["ClosingPrice"]),
        "shares_outstanding_thousand": 90_000,
        "market_cap_twd_thousand": (
            float(price_row["ClosingPrice"]) * 90_000
        ),
        "source_url": (
            "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
        ),
    }
    return market, peer_rows


def build_balance_metrics() -> list[dict[str, Any]]:
    rows = []
    for period_key, values in BALANCE_VALUES.items():
        debt = interest_bearing_debt(values)
        strict_net_debt = net_debt(values)
        liquid_financial_assets = (
            values["fvpl_financial_assets_current"]
            + values["amortized_cost_financial_assets_current"]
        )
        rows.append(
            {
                "period": (
                    f"{period_key}-12-31"
                    if isinstance(period_key, int)
                    else "2026-03-31"
                ),
                **values,
                "interest_bearing_debt": debt,
                "strict_net_debt": strict_net_debt,
                "liquid_financial_assets": liquid_financial_assets,
                "adjusted_net_debt": (
                    strict_net_debt - liquid_financial_assets
                    if strict_net_debt is not None
                    else None
                ),
                "invested_capital": invested_capital(values),
            }
        )
    return rows


def build_financial_metrics(
    balance_metrics: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    balances = {row["period"]: row for row in balance_metrics}
    annual = []
    prior_revenue = None
    for year, values in ANNUAL_VALUES.items():
        tax_rate = effective_tax_rate(
            values["income_tax_expense"], values["pretax_profit"]
        )
        period_nopat = nopat(values["operating_profit"], tax_rate)
        capex = -(
            values["capex_ppe_cashflow"]
            + values["capex_intangible_cashflow"]
        )
        da = values["depreciation"] + values["amortization"]
        row = {
            "period": f"FY{year}",
            **values,
            "revenue_growth": revenue_growth(values["revenue"], prior_revenue),
            "gross_margin": gross_margin(
                values["gross_profit"], values["revenue"]
            ),
            "operating_margin": operating_margin(
                values["operating_profit"], values["revenue"]
            ),
            "effective_tax_rate": tax_rate,
            "nopat": period_nopat,
            "depreciation_amortization": da,
            "capex": capex,
            "reported_free_cash_flow": free_cash_flow(
                values["operating_cash_flow"],
                values["capex_ppe_cashflow"],
                values["capex_intangible_cashflow"],
            ),
            "core_fcff_proxy": (
                period_nopat
                + da
                - capex
                - values["core_nwc_change_proxy"]
            ),
            "cash_conversion_rate": cash_conversion_rate(
                values["operating_cash_flow"], values["net_income"]
            ),
            "roic": roic(
                period_nopat,
                balances[f"{year - 1}-12-31"]["invested_capital"],
                balances[f"{year}-12-31"]["invested_capital"],
            ),
        }
        annual.append(row)
        prior_revenue = values["revenue"]

    quarters = []
    for period, values in Q1_VALUES.items():
        tax_rate = effective_tax_rate(
            values["income_tax_expense"], values["pretax_profit"]
        )
        quarters.append(
            {
                "period": period,
                **values,
                "revenue_growth": (
                    revenue_growth(
                        values["revenue"], Q1_VALUES["2025Q1"]["revenue"]
                    )
                    if period == "2026Q1"
                    else None
                ),
                "gross_margin": gross_margin(
                    values["gross_profit"], values["revenue"]
                ),
                "operating_margin": operating_margin(
                    values["operating_profit"], values["revenue"]
                ),
                "effective_tax_rate": tax_rate,
                "reported_free_cash_flow": free_cash_flow(
                    values["operating_cash_flow"],
                    values["capex_ppe_cashflow"],
                    values["capex_intangible_cashflow"],
                ),
                "cash_conversion_rate": cash_conversion_rate(
                    values["operating_cash_flow"], values["net_income"]
                ),
            }
        )
    return annual, quarters


def dcf_case(
    starting_revenue: float,
    adjusted_net_debt: float,
    shares_thousand: float,
    tax_rate: float,
    case: dict[str, Any],
) -> dict[str, Any]:
    revenue = starting_revenue
    forecasts = []
    pv_fcff = 0.0
    for year_index, (growth, margin) in enumerate(
        zip(case["revenue_growth"], case["operating_margin"], strict=True),
        start=1,
    ):
        prior_revenue = revenue
        revenue *= 1 + growth
        ebit = revenue * margin
        nopat_value = ebit * (1 - tax_rate)
        da = revenue * case["da_pct_revenue"]
        capex = revenue * case["capex_pct_revenue"]
        change_nwc = (
            (revenue - prior_revenue) * case["nwc_pct_incremental_revenue"]
        )
        fcff = nopat_value + da - capex - change_nwc
        discount_factor = 1 / ((1 + case["wacc"]) ** year_index)
        pv = fcff * discount_factor
        pv_fcff += pv
        forecasts.append(
            {
                "year": 2025 + year_index,
                "revenue_growth": growth,
                "revenue": revenue,
                "operating_margin": margin,
                "ebit": ebit,
                "nopat": nopat_value,
                "da": da,
                "capex": capex,
                "change_nwc": change_nwc,
                "fcff": fcff,
                "discount_factor": discount_factor,
                "pv_fcff": pv,
            }
        )
    terminal_fcff = forecasts[-1]["fcff"] * (1 + case["terminal_growth"])
    terminal_value = terminal_fcff / (case["wacc"] - case["terminal_growth"])
    pv_terminal = terminal_value * forecasts[-1]["discount_factor"]
    enterprise_value = pv_fcff + pv_terminal
    equity_value = enterprise_value - adjusted_net_debt
    return {
        **case,
        "forecasts": forecasts,
        "pv_forecast_fcff": pv_fcff,
        "terminal_value": terminal_value,
        "pv_terminal_value": pv_terminal,
        "enterprise_value": enterprise_value,
        "adjusted_net_debt": adjusted_net_debt,
        "equity_value": equity_value,
        "value_per_share": equity_value / shares_thousand,
    }


def build_valuation(
    annual: list[dict[str, Any]],
    balances: list[dict[str, Any]],
    market: dict[str, Any],
) -> dict[str, Any]:
    tax_rate = statistics.median(
        row["effective_tax_rate"] for row in annual
    )
    latest_balance = next(row for row in balances if row["period"] == "2026-03-31")
    common = {
        "da_pct_revenue": 0.09,
        "capex_pct_revenue": 0.04,
        "nwc_pct_incremental_revenue": 0.05,
    }
    cases = {
        "Bear": {
            **common,
            "revenue_growth": [0.04, 0.04, 0.03, 0.03, 0.02],
            "operating_margin": [0.09, 0.09, 0.095, 0.10, 0.10],
            "wacc": 0.09,
            "terminal_growth": 0.01,
        },
        "Base": {
            **common,
            "revenue_growth": [0.10, 0.08, 0.06, 0.05, 0.04],
            "operating_margin": [0.12, 0.125, 0.13, 0.135, 0.14],
            "wacc": 0.075,
            "terminal_growth": 0.02,
        },
        "Bull": {
            **common,
            "revenue_growth": [0.14, 0.12, 0.10, 0.08, 0.06],
            "operating_margin": [0.14, 0.15, 0.16, 0.165, 0.17],
            "wacc": 0.065,
            "terminal_growth": 0.03,
        },
    }
    results = {
        name: dcf_case(
            annual[-1]["revenue"],
            latest_balance["adjusted_net_debt"],
            market["shares_outstanding_thousand"],
            tax_rate,
            case,
        )
        for name, case in cases.items()
    }

    sensitivity = []
    base = cases["Base"]
    for wacc in [0.065, 0.075, 0.085, 0.095, 0.105]:
        row = {"wacc": wacc, "values": []}
        for terminal_growth in [0.01, 0.015, 0.02, 0.025, 0.03]:
            case = {**base, "wacc": wacc, "terminal_growth": terminal_growth}
            row["values"].append(
                dcf_case(
                    annual[-1]["revenue"],
                    latest_balance["adjusted_net_debt"],
                    market["shares_outstanding_thousand"],
                    tax_rate,
                    case,
                )["value_per_share"]
            )
        sensitivity.append(row)

    reverse_growth = []
    for step in range(0, 41):
        growth = step * 0.005
        case = {
            **base,
            "revenue_growth": [growth] * 5,
        }
        result = dcf_case(
            annual[-1]["revenue"],
            latest_balance["adjusted_net_debt"],
            market["shares_outstanding_thousand"],
            tax_rate,
            case,
        )
        reverse_growth.append(
            {
                "growth": growth,
                "value_per_share": result["value_per_share"],
                "absolute_gap": abs(
                    result["value_per_share"] - market["closing_price"]
                ),
            }
        )

    reverse_margin = []
    for step in range(0, 25):
        margin = 0.08 + step * 0.005
        case = {
            **base,
            "operating_margin": [margin] * 5,
        }
        result = dcf_case(
            annual[-1]["revenue"],
            latest_balance["adjusted_net_debt"],
            market["shares_outstanding_thousand"],
            tax_rate,
            case,
        )
        reverse_margin.append(
            {
                "operating_margin": margin,
                "value_per_share": result["value_per_share"],
                "absolute_gap": abs(
                    result["value_per_share"] - market["closing_price"]
                ),
            }
        )

    return {
        "valuation_date": "2026-07-24",
        "tax_rate": tax_rate,
        "risk_free_rate": 0.01748,
        "risk_free_source": (
            "https://www.cbc.gov.tw/tw/cp-302-191359-e1fa5-1.html"
        ),
        "erp_assumption": 0.06,
        "beta_assumption": 1.0,
        "size_liquidity_premium_assumption": 0.02,
        "base_wacc_selected": 0.075,
        "wacc_note": (
            "Base WACC is an explicit analyst assumption. It is set above a "
            "mechanical CAPM result to reflect small-cap liquidity and the "
            "hybrid manufacturing/securities subsidiary structure."
        ),
        "cases": results,
        "sensitivity_terminal_growth": [0.01, 0.015, 0.02, 0.025, 0.03],
        "sensitivity": sensitivity,
        "reverse_growth_grid": reverse_growth,
        "reverse_growth_implied": min(
            reverse_growth, key=lambda row: row["absolute_gap"]
        ),
        "reverse_margin_grid": reverse_margin,
        "reverse_margin_implied": min(
            reverse_margin, key=lambda row: row["absolute_gap"]
        ),
        "limitations": [
            "Consolidated statements include manufacturing and securities-related "
            "working-capital items; a conventional industrial FCFF DCF is therefore "
            "an analytical approximation, not a precise sum-of-the-parts valuation.",
            "Adjusted net debt subtracts cash and current financial assets but does "
            "not subtract securities-financing receivables because those are treated "
            "as operating assets of the financial subsidiary.",
            "Forecast growth, margins, WACC and terminal growth are explicit model "
            "assumptions, not reported company guidance.",
        ],
    }


def build_improvement_summary(
    annual: list[dict[str, Any]], balances: list[dict[str, Any]]
) -> dict[str, Any]:
    first, last = annual[0], annual[-1]
    b2021 = next(row for row in balances if row["period"] == "2021-12-31")
    b2025 = next(row for row in balances if row["period"] == "2025-12-31")
    return {
        "revenue_cagr_2021_2025": (last["revenue"] / first["revenue"]) ** 0.25 - 1,
        "gross_margin_change": last["gross_margin"] - first["gross_margin"],
        "operating_margin_change": (
            last["operating_margin"] - first["operating_margin"]
        ),
        "roic_change": last["roic"] - first["roic"],
        "core_fcff_change": (
            last["core_fcff_proxy"] - first["core_fcff_proxy"]
        ),
        "reported_fcf_change": (
            last["reported_free_cash_flow"]
            - first["reported_free_cash_flow"]
        ),
        "strict_net_debt_change": (
            b2025["strict_net_debt"] - b2021["strict_net_debt"]
        ),
        "conclusion": (
            "整體屬於混合但近期改善：2025 年獲利能力與核心 FCFF 已明顯脫離 "
            "2022-2023 年低谷，但五年營收、利潤率、ROIC 與資產負債表槓桿仍未全面優於 2021 年。"
        ),
    }


def main() -> None:
    source_records = build_source_records()
    balance_metrics = build_balance_metrics()
    annual_metrics, quarter_metrics = build_financial_metrics(balance_metrics)
    market, peer_comps = load_latest_market()
    valuation_history = parse_valuation_history()
    valuation = build_valuation(
        annual_metrics, balance_metrics, market
    )
    improvement = build_improvement_summary(annual_metrics, balance_metrics)
    peer_only = [row for row in peer_comps if row["code"] != "2415"]
    peer_medians = {
        "pe": statistics.median(row["pe"] for row in peer_only if row["pe"]),
        "pb": statistics.median(row["pb"] for row in peer_only if row["pb"]),
        "dividend_yield": statistics.median(
            row["dividend_yield"]
            for row in peer_only
            if row["dividend_yield"] is not None
        ),
    }
    target = next(row for row in peer_comps if row["code"] == "2415")
    current_eps = market["closing_price"] / target["pe"]
    current_bvps = market["closing_price"] / target["pb"]
    peer_valuation = {
        "rows": peer_comps,
        "peer_medians": peer_medians,
        "target_eps_implied_by_twse_pe": current_eps,
        "target_bvps_implied_by_twse_pb": current_bvps,
        "implied_price_peer_median_pe": current_eps * peer_medians["pe"],
        "implied_price_peer_median_pb": current_bvps * peer_medians["pb"],
        "selection_note": (
            "美律、致伸與東科-KY為聲學零組件、消費電子零組件或音訊產品 "
            "業務相近的上市公司；規模、產品組合與證券子公司差異仍須折價看待。"
        ),
    }
    metadata = {
        "company": "錩新科技股份有限公司及子公司",
        "company_short_name": "錩新",
        "stock_code": "2415",
        "company_folder": "2415_錩新",
        "scope": "consolidated only",
        "currency": "TWD",
        "unit": "thousand",
        "analysis_date": date.today().isoformat(),
        "market_data_as_of": "2026-07-24",
    }
    diagnostics = build_generic_diagnostics(
        metadata,
        annual_metrics,
        quarter_metrics,
        balance_metrics,
        valuation,
    )
    payload = {
        "metadata": metadata,
        "source_records": source_records,
        "annual_metrics": annual_metrics,
        "quarter_metrics": quarter_metrics,
        "balance_metrics": balance_metrics,
        "improvement_summary": improvement,
        "generic_diagnostics": diagnostics,
        "market": market,
        "valuation_history": valuation_history,
        "peer_valuation": peer_valuation,
        "dcf": valuation,
        "formulas": {
            "revenue_growth": "Revenue_t / Revenue_(t-1) - 1",
            "gross_margin": "Gross profit / Revenue",
            "operating_margin": "Operating profit / Revenue",
            "nopat": "Operating profit * (1 - Effective tax rate)",
            "roic": "NOPAT / Average(beginning invested capital, ending invested capital)",
            "reported_fcf": "Operating cash flow + PP&E purchases + intangible purchases",
            "core_fcff_proxy": "NOPAT + D&A - Capex - core NWC change proxy",
            "strict_net_debt": "Interest-bearing debt - Cash and cash equivalents",
            "adjusted_net_debt": "Strict net debt - current FVPL financial assets - current amortized-cost financial assets",
            "dcf_fcff": "NOPAT + D&A - Capex - Change in NWC",
            "terminal_value": "FCFF_(n+1) / (WACC - terminal growth)",
            "equity_value": "Enterprise value - Adjusted net debt",
        },
    }
    payload["validation"] = validate_analysis_payload(payload, COMPANY_DIR)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT / "2415_錩新_integrated_analysis.json"
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"annual={len(annual_metrics)} balances={len(balance_metrics)} "
        f"history={len(valuation_history['observations'])} "
        f"base_dcf={valuation['cases']['Base']['value_per_share']:.2f}"
    )


if __name__ == "__main__":
    main()
