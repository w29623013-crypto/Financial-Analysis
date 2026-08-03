from __future__ import annotations

import statistics
import json
from pathlib import Path
from typing import Any


RULES_PATH = Path(__file__).resolve().parents[1] / "config" / "financial_rules.json"


def load_diagnostic_rules() -> dict[str, Any]:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))["diagnostics"]


def safe_growth(current: float | None, prior: float | None) -> float | None:
    if current is None or prior in (None, 0):
        return None
    return current / prior - 1


def safe_average(values: list[float | None]) -> float | None:
    available = [value for value in values if value is not None]
    return statistics.mean(available) if available else None


def _profitability_state(
    revenue_growth: float | None,
    operating_profit_growth: float | None,
    margin_change: float | None,
) -> str:
    if revenue_growth is None or operating_profit_growth is None:
        return "資料不足"
    if revenue_growth > 0 and operating_profit_growth > revenue_growth:
        return "營運槓桿改善"
    if revenue_growth > 0 and operating_profit_growth < 0:
        return "低品質成長"
    if revenue_growth < 0 and margin_change is not None and margin_change > 0:
        return "成本重整或產品組合改善"
    if revenue_growth < 0 and operating_profit_growth < 0:
        return "本業衰退"
    return "營收與利益大致同步"


def _overall_grade(
    revenue_growth: float | None,
    margin_change: float | None,
    fcf_latest: float | None,
    fcf_change: float | None,
    net_debt_change: float | None,
    roic_change: float | None,
) -> tuple[str, str]:
    required = [
        revenue_growth,
        margin_change,
        fcf_latest,
        fcf_change,
        net_debt_change,
        roic_change,
    ]
    if any(value is None for value in required):
        return "未分級", "必要資料不足，不進行推測"
    if (
        revenue_growth > 0
        and margin_change > 0
        and fcf_latest > 0
        and net_debt_change <= 0
        and roic_change > 0
    ):
        return "A", "高品質成長"
    if revenue_growth > 0:
        return "B", "營收成長，但獲利或現金流仍待驗證"
    if margin_change > 0 and fcf_change > 0:
        return "C", "轉機初期或收縮改善"
    if revenue_growth < 0 and margin_change < 0 and fcf_change < 0:
        return "D", "財務全面惡化"
    return "混合", "多項指標方向不一致"


def build_generic_diagnostics(
    metadata: dict[str, Any],
    annual_metrics: list[dict[str, Any]],
    quarter_metrics: list[dict[str, Any]],
    balance_metrics: list[dict[str, Any]],
    dcf: dict[str, Any] | None = None,
    rules: dict[str, Any] | None = None,
) -> dict[str, Any]:
    active_rules = rules or load_diagnostic_rules()
    asset_heavy_threshold = float(
        active_rules["asset_heavy_nonoperating_assets_to_equity"]
    )
    stable_margin_threshold = float(
        active_rules["stable_operating_margin_volatility"]
    )
    dcf_positive_fcf_threshold = int(
        active_rules["dcf_high_minimum_positive_fcf_years"]
    )

    if len(annual_metrics) < 2:
        raise ValueError("At least two annual periods are required.")
    if len(balance_metrics) < 2:
        raise ValueError("At least two balance-sheet periods are required.")

    latest = annual_metrics[-1]
    prior = annual_metrics[-2]
    latest_balance = balance_metrics[-1]
    prior_balance = balance_metrics[-2]

    revenue_growth = latest.get("revenue_growth")
    previous_revenue_growth = prior.get("revenue_growth")
    revenue_acceleration = (
        revenue_growth - previous_revenue_growth
        if revenue_growth is not None and previous_revenue_growth is not None
        else None
    )
    operating_profit_growth = safe_growth(
        latest.get("operating_profit"), prior.get("operating_profit")
    )
    operating_growth_spread = (
        operating_profit_growth - revenue_growth
        if operating_profit_growth is not None and revenue_growth is not None
        else None
    )
    margin_change = (
        latest.get("operating_margin") - prior.get("operating_margin")
        if latest.get("operating_margin") is not None
        and prior.get("operating_margin") is not None
        else None
    )
    gross_margin_change = (
        latest.get("gross_margin") - prior.get("gross_margin")
        if latest.get("gross_margin") is not None
        and prior.get("gross_margin") is not None
        else None
    )
    fcf_latest = latest.get("reported_free_cash_flow")
    fcf_change = (
        fcf_latest - prior.get("reported_free_cash_flow")
        if fcf_latest is not None and prior.get("reported_free_cash_flow") is not None
        else None
    )
    three_years = annual_metrics[-3:]
    cash_conversion_3y = safe_average(
        [row.get("cash_conversion_rate") for row in three_years]
    )
    fcf_positive_years = sum(
        1 for row in three_years if (row.get("reported_free_cash_flow") or 0) > 0
    )
    net_debt_change = (
        latest_balance.get("strict_net_debt")
        - prior_balance.get("strict_net_debt")
        if latest_balance.get("strict_net_debt") is not None
        and prior_balance.get("strict_net_debt") is not None
        else None
    )
    roic_change = (
        latest.get("roic") - prior.get("roic")
        if latest.get("roic") is not None and prior.get("roic") is not None
        else None
    )
    base_wacc = dcf.get("base_wacc_selected") if dcf else None
    roic_wacc_spread = (
        latest.get("roic") - base_wacc
        if latest.get("roic") is not None and base_wacc is not None
        else None
    )

    quarter_latest = quarter_metrics[-1] if quarter_metrics else {}
    quarter_prior = quarter_metrics[-2] if len(quarter_metrics) >= 2 else {}
    quarter_margin_change = (
        quarter_latest.get("operating_margin")
        - quarter_prior.get("operating_margin")
        if quarter_latest.get("operating_margin") is not None
        and quarter_prior.get("operating_margin") is not None
        else None
    )

    grade, grade_label = _overall_grade(
        revenue_growth,
        margin_change,
        fcf_latest,
        fcf_change,
        net_debt_change,
        roic_change,
    )
    profitability_state = _profitability_state(
        revenue_growth, operating_profit_growth, margin_change
    )

    op_margins = [
        row.get("operating_margin")
        for row in three_years
        if row.get("operating_margin") is not None
    ]
    margin_volatility = statistics.pstdev(op_margins) if len(op_margins) >= 2 else None
    company_name = str(metadata.get("company", ""))
    nonoperating_assets = latest_balance.get("nonoperating_assets")
    total_equity = latest_balance.get("total_equity")
    nonoperating_to_equity = (
        nonoperating_assets / total_equity
        if nonoperating_assets is not None and total_equity not in (None, 0)
        else None
    )
    holding_structure = "控股" in company_name or (
        nonoperating_to_equity is not None
        and nonoperating_to_equity >= asset_heavy_threshold
    )

    if holding_structure:
        primary_method = "SOTP／資產估值"
        dcf_suitability = "中"
        suitability_reason = "非營運資產占比較高；營運 DCF 應搭配逐項資產橋接"
    elif (
        fcf_positive_years >= dcf_positive_fcf_threshold
        and margin_volatility is not None
        and margin_volatility <= stable_margin_threshold
    ):
        primary_method = "DCF＋相對估值"
        dcf_suitability = "高"
        suitability_reason = "近三年現金流與營業利益率相對可預測"
    elif fcf_positive_years >= 1:
        primary_method = "相對估值＋情境 DCF"
        dcf_suitability = "中"
        suitability_reason = "現金流波動，需要情境與倍數交叉驗證"
    else:
        primary_method = "相對估值／情境估值"
        dcf_suitability = "低"
        suitability_reason = "近三年自由現金流缺乏穩定性"

    if revenue_growth is not None and revenue_growth > 0:
        if margin_change is not None and margin_change > 0 and fcf_latest is not None:
            transformation_stage = (
                "獲利與現金流驗證"
                if fcf_latest > 0
                else "獲利驗證、現金流待驗證"
            )
        else:
            transformation_stage = "營收驗證、獲利待驗證"
    elif margin_change is not None and margin_change > 0:
        transformation_stage = "轉機初期"
    else:
        transformation_stage = "尚未驗證"

    missing_modules = [
        "月營收與3個月平均年增率",
        "DSO／DIO／DPO／CCC",
        "淨負債／EBITDA與利息保障倍數",
        "增量ROIC",
        "股本稀釋",
        "市場相對強度",
    ]

    one_sentence = (
        f"{grade_label}；{profitability_state}，"
        f"目前估值主方法建議採{primary_method}。"
    )

    return {
        "framework_version": "1.1",
        "overall_grade": grade,
        "overall_state": grade_label,
        "one_sentence_diagnosis": one_sentence,
        "revenue": {
            "latest_annual_growth": revenue_growth,
            "previous_annual_growth": previous_revenue_growth,
            "annual_acceleration": revenue_acceleration,
            "latest_quarter_growth": quarter_latest.get("revenue_growth"),
            "latest_quarter_period": quarter_latest.get("period"),
        },
        "profitability": {
            "state": profitability_state,
            "gross_margin_change": gross_margin_change,
            "operating_margin_change": margin_change,
            "latest_quarter_margin_change": quarter_margin_change,
            "operating_profit_growth": operating_profit_growth,
            "operating_profit_growth_minus_revenue_growth": operating_growth_spread,
        },
        "cash_flow": {
            "latest_fcf": fcf_latest,
            "fcf_change": fcf_change,
            "latest_cash_conversion": latest.get("cash_conversion_rate"),
            "three_year_average_cash_conversion": cash_conversion_3y,
            "positive_fcf_years_last_three": fcf_positive_years,
        },
        "leverage": {
            "latest_strict_net_debt": latest_balance.get("strict_net_debt"),
            "strict_net_debt_change": net_debt_change,
        },
        "capital_efficiency": {
            "latest_roic": latest.get("roic"),
            "roic_change": roic_change,
            "wacc": base_wacc,
            "roic_minus_wacc": roic_wacc_spread,
        },
        "valuation_suitability": {
            "primary_method": primary_method,
            "dcf_suitability": dcf_suitability,
            "reason": suitability_reason,
            "holding_or_asset_heavy_flag": holding_structure,
            "nonoperating_assets_to_equity": nonoperating_to_equity,
        },
        "transformation_stage": transformation_stage,
        "unavailable_without_additional_sources": missing_modules,
    }
