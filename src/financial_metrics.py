from __future__ import annotations

from collections.abc import Iterable, Mapping


DEBT_KEYS = (
    "short_term_borrowings",
    "current_portion_long_term_debt",
    "current_lease_liabilities",
    "long_term_borrowings",
    "noncurrent_lease_liabilities",
)


def safe_divide(
    numerator: float | int | None,
    denominator: float | int | None,
) -> float | None:
    if numerator is None or denominator in (None, 0):
        return None
    return float(numerator) / float(denominator)


def revenue_growth(
    current_revenue: float | int | None,
    prior_revenue: float | int | None,
) -> float | None:
    ratio = safe_divide(current_revenue, prior_revenue)
    return None if ratio is None else ratio - 1.0


def gross_margin(
    gross_profit: float | int | None,
    revenue: float | int | None,
) -> float | None:
    return safe_divide(gross_profit, revenue)


def operating_margin(
    operating_profit: float | int | None,
    revenue: float | int | None,
) -> float | None:
    return safe_divide(operating_profit, revenue)


def effective_tax_rate(
    income_tax_expense: float | int | None,
    pretax_profit: float | int | None,
) -> float | None:
    return safe_divide(income_tax_expense, pretax_profit)


def nopat(
    operating_profit: float | int | None,
    tax_rate: float | None,
) -> float | None:
    if operating_profit is None or tax_rate is None:
        return None
    return float(operating_profit) * (1.0 - tax_rate)


def free_cash_flow(
    operating_cash_flow: float | int | None,
    capex_ppe_cashflow: float | int | None,
    capex_intangible_cashflow: float | int | None,
) -> float | None:
    if (
        operating_cash_flow is None
        or capex_ppe_cashflow is None
        or capex_intangible_cashflow is None
    ):
        return None
    return float(
        operating_cash_flow
        + capex_ppe_cashflow
        + capex_intangible_cashflow
    )


def interest_bearing_debt(balance: Mapping[str, float | int | None]) -> float | None:
    values = [balance.get(key) for key in DEBT_KEYS]
    if any(value is None for value in values):
        return None
    return float(sum(float(value) for value in values if value is not None))


def net_debt(balance: Mapping[str, float | int | None]) -> float | None:
    debt = interest_bearing_debt(balance)
    cash = balance.get("cash_and_equivalents")
    if debt is None or cash is None:
        return None
    return debt - float(cash)


def invested_capital(balance: Mapping[str, float | int | None]) -> float | None:
    debt = interest_bearing_debt(balance)
    equity = balance.get("total_equity")
    cash = balance.get("cash_and_equivalents")
    if debt is None or equity is None or cash is None:
        return None
    return float(equity) + debt - float(cash)


def roic(
    period_nopat: float | int | None,
    beginning_invested_capital: float | int | None,
    ending_invested_capital: float | int | None,
    annualization_factor: float = 1.0,
) -> float | None:
    if (
        period_nopat is None
        or beginning_invested_capital is None
        or ending_invested_capital is None
    ):
        return None
    average_capital = (
        float(beginning_invested_capital) + float(ending_invested_capital)
    ) / 2.0
    return safe_divide(float(period_nopat) * annualization_factor, average_capital)


def cash_conversion_rate(
    operating_cash_flow: float | int | None,
    net_income: float | int | None,
) -> float | None:
    return safe_divide(operating_cash_flow, net_income)


def ensure_single_scope(scopes: Iterable[str]) -> str:
    unique = {scope for scope in scopes if scope}
    if len(unique) != 1:
        raise ValueError(f"Expected exactly one reporting scope, found: {sorted(unique)}")
    return unique.pop()
