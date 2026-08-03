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
        nopat,
        operating_margin,
        revenue_growth,
        roic,
    )


ROOT = Path(__file__).resolve().parents[1]
COMPANY_DIR = ROOT / "companies" / "3706_神達"
EXTRACTED = COMPANY_DIR / "data" / "extracted"
MARKET_RAW = COMPANY_DIR / "data" / "market" / "raw"
OUTPUT = COMPANY_DIR / "data" / "output"

COMPANY = "神達控股股份有限公司及子公司"
STOCK_CODE = "3706"

ANNUAL_SOURCES = {
    2021: {
        "file": "202204_3706_AI1.pdf",
        "income_pages": (11, 12),
        "cash_pages": (14, 15),
        "value_role": "comparative",
    },
    2022: {
        "file": "202204_3706_AI1.pdf",
        "income_pages": (11, 12),
        "cash_pages": (14, 15),
        "value_role": "primary",
    },
    2023: {
        "file": "202304_3706_AI1.pdf",
        "income_pages": (11, 12),
        "cash_pages": (14, 15),
        "value_role": "primary",
    },
    2024: {
        "file": "202504_3706_AI1.pdf",
        "income_pages": (11, 12),
        "cash_pages": (14, 15),
        "value_role": "comparative",
    },
    2025: {
        "file": "202504_3706_AI1.pdf",
        "income_pages": (11, 12),
        "cash_pages": (14, 15),
        "value_role": "primary",
    },
}

BALANCE_SOURCES = {
    2020: {
        "file": "202104_3706_AI1.pdf",
        "pages": (9, 10),
        "value_role": "comparative",
    },
    2021: {
        "file": "202204_3706_AI1.pdf",
        "pages": (9, 10),
        "value_role": "comparative",
    },
    2022: {
        "file": "202204_3706_AI1.pdf",
        "pages": (9, 10),
        "value_role": "primary",
    },
    2023: {
        "file": "202304_3706_AI1.pdf",
        "pages": (9, 10),
        "value_role": "primary",
    },
    2024: {
        "file": "202504_3706_AI1.pdf",
        "pages": (9, 10),
        "value_role": "comparative",
    },
    2025: {
        "file": "202504_3706_AI1.pdf",
        "pages": (9, 10),
        "value_role": "primary",
    },
    "2026Q1": {
        "file": "202601_3706_AI1.pdf",
        "pages": (5, 6),
        "value_role": "primary",
    },
}

# Exact TWD-thousand values transcribed from the cited audited consolidated
# statements. FY2021 is the comparative column in the FY2022 audited report.
ANNUAL_VALUES = {
    2021: {
        "revenue": 42_185_771,
        "gross_profit": 4_361_894,
        "operating_profit": 41_783,
        "pretax_profit": 18_702_622,
        "income_tax_expense": 6_741_141,
        "net_income": 11_961_481,
        "depreciation": 948_418,
        "amortization": 95_654,
        "operating_cash_flow": -144_683,
        "capex_ppe_cashflow": -1_005_772,
        "capex_intangible_cashflow": -85_968,
        "core_nwc_change_proxy": 0,
    },
    2022: {
        "revenue": 47_832_957,
        "gross_profit": 3_835_818,
        "operating_profit": -1_188_690,
        "pretax_profit": 11_338_116,
        "income_tax_expense": 2_041_225,
        "net_income": 9_296_891,
        "depreciation": 1_063_120,
        "amortization": 99_497,
        "operating_cash_flow": 1_751_934,
        "capex_ppe_cashflow": -857_955,
        "capex_intangible_cashflow": -147_092,
        "core_nwc_change_proxy": 0,
    },
    2023: {
        "revenue": 35_536_013,
        "gross_profit": 4_489_808,
        "operating_profit": 67_705,
        "pretax_profit": 2_001_260,
        "income_tax_expense": 213_815,
        "net_income": 1_787_445,
        "depreciation": 1_033_192,
        "amortization": 106_195,
        "operating_cash_flow": 4_708_320,
        "capex_ppe_cashflow": -472_764,
        "capex_intangible_cashflow": -95_574,
        "core_nwc_change_proxy": 0,
    },
    2024: {
        "revenue": 61_359_852,
        "gross_profit": 7_368_404,
        "operating_profit": 1_783_608,
        "pretax_profit": 4_563_476,
        "income_tax_expense": 589_667,
        "net_income": 3_973_809,
        "depreciation": 957_715,
        "amortization": 116_937,
        "operating_cash_flow": 1_479_428,
        "capex_ppe_cashflow": -621_107,
        "capex_intangible_cashflow": -118_780,
        "core_nwc_change_proxy": 0,
    },
    2025: {
        "revenue": 105_577_033,
        "gross_profit": 11_979_972,
        "operating_profit": 5_373_978,
        "pretax_profit": 8_024_615,
        "income_tax_expense": 917_701,
        "net_income": 7_106_914,
        "depreciation": 1_195_265,
        "amortization": 140_810,
        "operating_cash_flow": 418_736,
        "capex_ppe_cashflow": -1_923_692,
        "capex_intangible_cashflow": -133_948,
        "core_nwc_change_proxy": 0,
    },
}

Q1_VALUES = {
    "2025Q1": {
        "revenue": 23_665_159,
        "gross_profit": 2_779_488,
        "operating_profit": 1_239_732,
        "pretax_profit": 1_802_419,
        "income_tax_expense": 410_528,
        "net_income": 1_391_891,
        "operating_cash_flow": -4_616_527,
        "capex_ppe_cashflow": -319_585,
        "capex_intangible_cashflow": -23_881,
    },
    "2026Q1": {
        "revenue": 31_863_922,
        "gross_profit": 2_934_046,
        "operating_profit": 1_186_173,
        "pretax_profit": 1_645_175,
        "income_tax_expense": 108_264,
        "net_income": 1_536_911,
        "operating_cash_flow": -14_002_470,
        "capex_ppe_cashflow": -1_474_104,
        "capex_intangible_cashflow": -37_395,
    },
}

# Financial assets and equity-method investments are retained separately because
# operating DCF excludes their income and adds them back in the equity bridge.
BALANCE_VALUES = {
    2020: {
        "cash_and_equivalents": 5_805_297,
        "fvpl_financial_assets_current": 6_107,
        "fvoci_financial_assets_current": 1_232_843,
        "amortized_cost_financial_assets_current": 8_754,
        "fvoci_financial_assets_noncurrent": 6_065_749,
        "amortized_cost_financial_assets_noncurrent": 35_253,
        "equity_method_investments": 19_071_689,
        "short_term_borrowings": 1_443_851,
        "current_lease_liabilities": 36_760,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 863_366,
        "noncurrent_lease_liabilities": 194_448,
        "total_equity": 42_761_495,
    },
    2021: {
        "cash_and_equivalents": 6_651_448,
        "fvpl_financial_assets_current": 157_269,
        "fvoci_financial_assets_current": 1_686_541,
        "amortized_cost_financial_assets_current": 661_205,
        "fvoci_financial_assets_noncurrent": 24_902_268,
        "amortized_cost_financial_assets_noncurrent": 56_841,
        "equity_method_investments": 13_804_797,
        "short_term_borrowings": 3_215_724,
        "current_lease_liabilities": 37_842,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 643_147,
        "noncurrent_lease_liabilities": 157_180,
        "total_equity": 52_606_365,
    },
    2022: {
        "cash_and_equivalents": 7_801_360,
        "fvpl_financial_assets_current": 154_069,
        "fvoci_financial_assets_current": 1_093_658,
        "amortized_cost_financial_assets_current": 280_400,
        "fvoci_financial_assets_noncurrent": 40_920_994,
        "amortized_cost_financial_assets_noncurrent": 69_901,
        "equity_method_investments": 7_499_596,
        "short_term_borrowings": 3_623_778,
        "current_lease_liabilities": 41_731,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 437_694,
        "noncurrent_lease_liabilities": 127_358,
        "total_equity": 60_692_731,
    },
    2023: {
        "cash_and_equivalents": 8_321_029,
        "fvpl_financial_assets_current": 143_879,
        "fvoci_financial_assets_current": 1_739_825,
        "amortized_cost_financial_assets_current": 895_873,
        "fvoci_financial_assets_noncurrent": 39_190_794,
        "amortized_cost_financial_assets_noncurrent": 502_603,
        "equity_method_investments": 7_886_588,
        "short_term_borrowings": 861_073,
        "current_lease_liabilities": 29_040,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 581_665,
        "noncurrent_lease_liabilities": 103_154,
        "total_equity": 61_427_831,
    },
    2024: {
        "cash_and_equivalents": 8_115_965,
        "fvpl_financial_assets_current": 2_994,
        "fvoci_financial_assets_current": 1_729_898,
        "amortized_cost_financial_assets_current": 1_125_980,
        "fvoci_financial_assets_noncurrent": 34_926_478,
        "amortized_cost_financial_assets_noncurrent": 541_574,
        "equity_method_investments": 8_535_919,
        "short_term_borrowings": 2_168_670,
        "current_lease_liabilities": 90_987,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 453_557,
        "noncurrent_lease_liabilities": 301_454,
        "total_equity": 60_486_167,
    },
    2025: {
        "cash_and_equivalents": 18_794_091,
        "fvpl_financial_assets_current": 35,
        "fvoci_financial_assets_current": 1_748_805,
        "amortized_cost_financial_assets_current": 1_097_640,
        "fvoci_financial_assets_noncurrent": 32_316_300,
        "amortized_cost_financial_assets_noncurrent": 593_468,
        "equity_method_investments": 8_920_724,
        "short_term_borrowings": 1_804_240,
        "current_lease_liabilities": 557_579,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 6_187_500,
        "noncurrent_lease_liabilities": 2_260_995,
        "total_equity": 69_643_112,
    },
    "2026Q1": {
        "cash_and_equivalents": 9_782_105,
        "fvpl_financial_assets_current": 6_000,
        "fvoci_financial_assets_current": 1_780_321,
        "amortized_cost_financial_assets_current": 1_303_280,
        "fvoci_financial_assets_noncurrent": 27_177_868,
        "amortized_cost_financial_assets_noncurrent": 622_520,
        "equity_method_investments": 8_141_026,
        "short_term_borrowings": 1_879_510,
        "current_lease_liabilities": 662_028,
        "current_portion_long_term_debt": 0,
        "long_term_borrowings": 7_968_750,
        "noncurrent_lease_liabilities": 2_743_580,
        "total_equity": 67_632_734,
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
    "fvoci_financial_assets_current": "1120",
    "amortized_cost_financial_assets_current": "1136",
    "fvoci_financial_assets_noncurrent": "1517",
    "amortized_cost_financial_assets_noncurrent": "1535",
    "equity_method_investments": "1550",
    "short_term_borrowings": "2100",
    "current_lease_liabilities": "2280",
    "current_portion_long_term_debt": "2320/2365",
    "long_term_borrowings": "2540",
    "noncurrent_lease_liabilities": "2580",
    "total_equity": "3XXX",
}

METRIC_LABELS = {
    "revenue": "營業收入",
    "gross_profit": "營業毛利",
    "operating_profit": "營業利益（損失）",
    "pretax_profit": "稅前淨利",
    "income_tax_expense": "所得稅費用",
    "net_income": "本期淨利",
    "depreciation": "折舊費用",
    "amortization": "攤銷費用",
    "operating_cash_flow": "營業活動之淨現金流入（出）",
    "capex_ppe_cashflow": "取得不動產、廠房及設備",
    "capex_intangible_cashflow": "取得無形資產",
    "core_nwc_change_proxy": "營運資金前 FCFF 之營運資金調整",
    "cash_and_equivalents": "現金及約當現金",
    "fvpl_financial_assets_current": "流動 FVPL 金融資產",
    "fvoci_financial_assets_current": "流動 FVOCI 金融資產",
    "amortized_cost_financial_assets_current": "流動按攤銷後成本金融資產",
    "fvoci_financial_assets_noncurrent": "非流動 FVOCI 金融資產",
    "amortized_cost_financial_assets_noncurrent": "非流動按攤銷後成本金融資產",
    "equity_method_investments": "採用權益法之投資",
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
    formula: str | None = None,
) -> dict[str, Any]:
    return {
        "record_id": f"{period}:{metric}",
        "company": COMPANY,
        "stock_code": STOCK_CODE,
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
        "extraction_method": "pdfplumber text extraction",
        "formula": formula,
    }


def build_source_records() -> list[dict[str, Any]]:
    manifests = load_manifest_map()
    rows: list[dict[str, Any]] = []
    for year, values in ANNUAL_VALUES.items():
        source = ANNUAL_SOURCES[year]
        for metric, value in values.items():
            if metric == "core_nwc_change_proxy":
                rows.append(
                    record(
                        manifests,
                        f"FY{year}",
                        metric,
                        value,
                        source["file"],
                        source["cash_pages"][0],
                        source["value_role"],
                        formula=(
                            "Set to zero only for the separately labelled pre-working-"
                            "capital FCFF diagnostic; reported FCF retains actual OCF."
                        ),
                    )
                )
                continue
            page = (
                source["income_pages"][0]
                if metric in {
                    "revenue",
                    "gross_profit",
                    "operating_profit",
                    "pretax_profit",
                    "income_tax_expense",
                    "net_income",
                }
                else source["cash_pages"][0]
                if metric in {"depreciation", "amortization", "operating_cash_flow"}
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

    quarter_source = "202601_3706_AI1.pdf"
    for period, values in Q1_VALUES.items():
        for metric, value in values.items():
            page = (
                7
                if metric
                in {
                    "revenue",
                    "gross_profit",
                    "operating_profit",
                    "pretax_profit",
                    "income_tax_expense",
                    "net_income",
                }
                else 10
                if metric == "operating_cash_flow"
                else 11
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

    asset_metrics = {
        "cash_and_equivalents",
        "fvpl_financial_assets_current",
        "fvoci_financial_assets_current",
        "amortized_cost_financial_assets_current",
        "fvoci_financial_assets_noncurrent",
        "amortized_cost_financial_assets_noncurrent",
        "equity_method_investments",
    }
    for period_key, values in BALANCE_VALUES.items():
        source = BALANCE_SOURCES[period_key]
        period = (
            f"{period_key}-12-31"
            if isinstance(period_key, int)
            else "2026-03-31"
        )
        for metric, value in values.items():
            rows.append(
                record(
                    manifests,
                    period,
                    metric,
                    value,
                    source["file"],
                    source["pages"][0 if metric in asset_metrics else 1],
                    source["value_role"],
                )
            )
    return rows


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * pct
    low, high = math.floor(position), math.ceil(position)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def parse_valuation_history() -> dict[str, Any]:
    observations: list[dict[str, Any]] = []
    for path_text in sorted(
        glob.glob(str(MARKET_RAW / "BWIBBU_3706_20*.json"))
    ):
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
    observations = list({row["date"]: row for row in observations}.values())
    observations.sort(key=lambda row: row["date"])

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
        "period": "2021-07 至 2026-07（交易日觀察值）",
        "observations": observations,
        "pe_stats": stats("pe"),
        "pb_stats": stats("pb"),
        "dividend_yield_stats": stats("dividend_yield"),
    }


def load_latest_market() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    prices = json.loads(
        (MARKET_RAW / "STOCK_DAY_ALL_20260729.json").read_text(encoding="utf-8")
    )
    valuations = json.loads(
        (MARKET_RAW / "BWIBBU_ALL_20260729.json").read_text(encoding="utf-8")
    )
    price_row = next(row for row in prices if row["Code"] == STOCK_CODE)
    val_map = {row["Code"]: row for row in valuations}
    peer_codes = [STOCK_CODE, "2356", "2382", "3231", "6669"]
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
    shares_thousand = 1_327_212.5
    market = {
        "as_of": "2026-07-29",
        "closing_price": float(price_row["ClosingPrice"]),
        "shares_outstanding_thousand": shares_thousand,
        "market_cap_twd_thousand": (
            float(price_row["ClosingPrice"]) * shares_thousand
        ),
        "source_url": (
            "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
        ),
    }
    return market, peer_rows


def build_balance_metrics() -> list[dict[str, Any]]:
    rows = []
    for period_key, values in BALANCE_VALUES.items():
        debt = sum(
            values[key]
            for key in (
                "short_term_borrowings",
                "current_lease_liabilities",
                "current_portion_long_term_debt",
                "long_term_borrowings",
                "noncurrent_lease_liabilities",
            )
        )
        financial_assets = sum(
            values[key]
            for key in (
                "fvpl_financial_assets_current",
                "fvoci_financial_assets_current",
                "amortized_cost_financial_assets_current",
                "fvoci_financial_assets_noncurrent",
                "amortized_cost_financial_assets_noncurrent",
            )
        )
        nonoperating_assets = financial_assets + values["equity_method_investments"]
        strict_net_debt = debt - values["cash_and_equivalents"]
        adjusted_net_debt = strict_net_debt - nonoperating_assets
        operating_invested_capital = (
            debt
            + values["total_equity"]
            - values["cash_and_equivalents"]
            - nonoperating_assets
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
                "liquid_financial_assets": financial_assets,
                "nonoperating_assets": nonoperating_assets,
                "adjusted_net_debt": adjusted_net_debt,
                "invested_capital": operating_invested_capital,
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
        capex = -(values["capex_ppe_cashflow"] + values["capex_intangible_cashflow"])
        da = values["depreciation"] + values["amortization"]
        annual.append(
            {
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
                "core_fcff_proxy": period_nopat + da - capex,
                "cash_conversion_rate": cash_conversion_rate(
                    values["operating_cash_flow"], values["net_income"]
                ),
                "roic": roic(
                    period_nopat,
                    balances[f"{year - 1}-12-31"]["invested_capital"],
                    balances[f"{year}-12-31"]["invested_capital"],
                ),
            }
        )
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
                    revenue_growth(values["revenue"], Q1_VALUES["2025Q1"]["revenue"])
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
    tax_rate = 0.15
    latest_balance = next(row for row in balances if row["period"] == "2026-03-31")
    common = {
        "da_pct_revenue": 0.013,
        "capex_pct_revenue": 0.018,
        "nwc_pct_incremental_revenue": 0.15,
    }
    cases = {
        "Bear": {
            **common,
            "revenue_growth": [0.10, 0.06, 0.04, 0.03, 0.02],
            "operating_margin": [0.030, 0.032, 0.034, 0.035, 0.035],
            "wacc": 0.10,
            "terminal_growth": 0.01,
        },
        "Base": {
            **common,
            "revenue_growth": [0.25, 0.15, 0.10, 0.08, 0.06],
            "operating_margin": [0.040, 0.045, 0.050, 0.053, 0.055],
            "wacc": 0.085,
            "terminal_growth": 0.02,
        },
        "Bull": {
            **common,
            "revenue_growth": [0.35, 0.22, 0.15, 0.10, 0.08],
            "operating_margin": [0.045, 0.052, 0.060, 0.065, 0.068],
            "wacc": 0.075,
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

    sensitivity_terminal_growth = [0.01, 0.015, 0.02, 0.025, 0.03]
    sensitivity = []
    base = cases["Base"]
    for wacc in [0.07, 0.08, 0.085, 0.09, 0.10]:
        row = {"wacc": wacc, "values": []}
        for terminal_growth in sensitivity_terminal_growth:
            row["values"].append(
                dcf_case(
                    annual[-1]["revenue"],
                    latest_balance["adjusted_net_debt"],
                    market["shares_outstanding_thousand"],
                    tax_rate,
                    {**base, "wacc": wacc, "terminal_growth": terminal_growth},
                )["value_per_share"]
            )
        sensitivity.append(row)

    reverse_growth = []
    for step in range(-10, 81):
        growth = step * 0.005
        result = dcf_case(
            annual[-1]["revenue"],
            latest_balance["adjusted_net_debt"],
            market["shares_outstanding_thousand"],
            tax_rate,
            {**base, "revenue_growth": [growth] * 5},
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
    for step in range(0, 81):
        margin = 0.02 + step * 0.001
        result = dcf_case(
            annual[-1]["revenue"],
            latest_balance["adjusted_net_debt"],
            market["shares_outstanding_thousand"],
            tax_rate,
            {**base, "operating_margin": [margin] * 5},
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
        "valuation_date": "2026-07-29",
        "tax_rate": tax_rate,
        "risk_free_rate": 0.01748,
        "risk_free_source": (
            "https://www.cbc.gov.tw/tw/cp-302-191359-e1fa5-1.html"
        ),
        "erp_assumption": 0.06,
        "beta_assumption": 1.15,
        "size_liquidity_premium_assumption": 0.01,
        "base_wacc_selected": 0.085,
        "wacc_note": (
            "Base WACC is an explicit analyst assumption reflecting AI-server "
            "cycle risk, customer concentration, working-capital intensity and "
            "the holding-company structure."
        ),
        "cases": results,
        "sensitivity_terminal_growth": sensitivity_terminal_growth,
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
            "神達為控股公司；營業 DCF 排除權益法收益，並在股權價值橋接中 "
            "以最近一期帳面金額加回金融資產與權益法投資，因此不是逐項市價 SOTP。",
            "2025 與 2026 Q1 的高速成長伴隨存貨與營運資金大幅增加，DCF 對 "
            "營運資金假設高度敏感。",
            "成長、利潤率、WACC、終值成長率與營運資金比例均為明確標示的 "
            "分析假設，不是公司指引或缺漏財務數據的補造。",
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
        "core_fcff_change": last["core_fcff_proxy"] - first["core_fcff_proxy"],
        "reported_fcf_change": (
            last["reported_free_cash_flow"] - first["reported_free_cash_flow"]
        ),
        "strict_net_debt_change": (
            b2025["strict_net_debt"] - b2021["strict_net_debt"]
        ),
        "conclusion": (
            "財務明顯改善但現金流風險升高：2025 年營收、營業利益與營業 "
            "ROIC 均顯著優於 2021-2024，主要受雲端與 AI 伺服器需求帶動；"
            "但 2025 報表 FCF 轉負，2026 Q1 更因存貨與營運資金擴張出現大額"
            "現金流出，成長品質仍需用庫存去化與現金轉換驗證。"
        ),
    }


def main() -> None:
    source_records = build_source_records()
    balance_metrics = build_balance_metrics()
    annual_metrics, quarter_metrics = build_financial_metrics(balance_metrics)
    market, peer_comps = load_latest_market()
    valuation_history = parse_valuation_history()
    valuation = build_valuation(annual_metrics, balance_metrics, market)
    improvement = build_improvement_summary(annual_metrics, balance_metrics)

    peer_only = [row for row in peer_comps if row["code"] != STOCK_CODE]
    peer_medians = {
        "pe": statistics.median(row["pe"] for row in peer_only if row["pe"]),
        "pb": statistics.median(row["pb"] for row in peer_only if row["pb"]),
        "dividend_yield": statistics.median(
            row["dividend_yield"]
            for row in peer_only
            if row["dividend_yield"] is not None
        ),
    }
    target = next(row for row in peer_comps if row["code"] == STOCK_CODE)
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
            "英業達、廣達、緯創與緯穎均具有伺服器或雲端資料中心硬體業務；"
            "規模、客戶組合、產品毛利與神達的投控資產結構不同，相對估值僅作參考。"
        ),
    }

    metadata = {
        "company": COMPANY,
        "company_short_name": "神達",
        "stock_code": STOCK_CODE,
        "company_folder": "3706_神達",
        "scope": "consolidated only",
        "currency": "TWD",
        "unit": "thousand",
        "analysis_date": date.today().isoformat(),
        "market_data_as_of": "2026-07-29",
        "fcff_proxy_label": "營運資金前 FCFF 診斷值",
        "valuation_bridge_label": "投控調整淨負債",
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
            "roic": (
                "NOPAT / Average(beginning, ending operating invested capital); "
                "operating invested capital excludes cash, financial assets and "
                "equity-method investments"
            ),
            "reported_fcf": (
                "Operating cash flow + PP&E purchases + intangible purchases"
            ),
            "core_fcff_proxy": (
                "NOPAT + D&A - Capex; diagnostic before working-capital changes"
            ),
            "strict_net_debt": (
                "Interest-bearing debt - Cash and cash equivalents"
            ),
            "adjusted_net_debt": (
                "Strict net debt - financial assets - equity-method investments"
            ),
            "dcf_fcff": "NOPAT + D&A - Capex - Change in NWC",
            "terminal_value": "FCFF_(n+1) / (WACC - terminal growth)",
            "equity_value": (
                "Enterprise value - Adjusted net debt; negative adjusted net "
                "debt adds non-operating assets"
            ),
        },
    }
    payload["validation"] = validate_analysis_payload(payload, COMPANY_DIR)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT / "3706_神達_integrated_analysis.json"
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
