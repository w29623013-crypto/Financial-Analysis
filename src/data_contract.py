from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RULES_PATH = ROOT / "config" / "financial_rules.json"
PERIOD_PATTERN = re.compile(
    r"^(FY\d{4}|Q[1-4]-\d{4}|\d{4}Q[1-4]|\d{4}-\d{2}-\d{2})$"
)
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_FORMULAS = {
    "revenue_growth",
    "gross_margin",
    "operating_margin",
    "nopat",
    "roic",
    "reported_fcf",
    "strict_net_debt",
    "dcf_fcff",
    "terminal_value",
    "equity_value",
}
REQUIRED_RECORD_FIELDS = {
    "record_id",
    "company",
    "stock_code",
    "scope",
    "period",
    "metric_key",
    "metric_label",
    "line_code",
    "value",
    "currency",
    "unit",
    "source_file",
    "source_sha256",
    "pdf_page",
    "source_role",
    "extraction_method",
    "formula",
}


class DataContractError(ValueError):
    """Raised when a financial payload cannot be traced or reconciled."""


def load_rules(path: Path | None = None) -> dict[str, Any]:
    rules_path = path or DEFAULT_RULES_PATH
    return json.loads(rules_path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _close(left: float | int, right: float | int) -> bool:
    return math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=1e-6)


def _expected_scope(metadata_scope: str) -> str:
    normalized = metadata_scope.strip().lower()
    if normalized in {"consolidated", "consolidated only"}:
        return "consolidated"
    if normalized in {"standalone", "standalone only"}:
        return "standalone"
    raise DataContractError(f"Unsupported metadata scope: {metadata_scope!r}")


def _validate_records(
    payload: dict[str, Any], company_dir: Path, rules: dict[str, Any]
) -> None:
    metadata = payload["metadata"]
    records = payload.get("source_records")
    if not isinstance(records, list) or not records:
        raise DataContractError("source_records must be a non-empty list")

    contract = rules["source_contract"]
    expected_scope = _expected_scope(metadata["scope"])
    seen_ids: set[str] = set()
    verified_files: dict[str, str] = {}
    errors: list[str] = []

    for index, record in enumerate(records):
        prefix = f"source_records[{index}]"
        missing_fields = sorted(REQUIRED_RECORD_FIELDS - set(record))
        if missing_fields:
            errors.append(f"{prefix}: missing fields {missing_fields}")
            continue

        record_id = str(record["record_id"])
        if record_id in seen_ids:
            errors.append(f"{prefix}: duplicate record_id {record_id}")
        seen_ids.add(record_id)

        if record["scope"] not in contract["allowed_scopes"]:
            errors.append(f"{prefix}: unsupported scope {record['scope']!r}")
        if record["scope"] != expected_scope:
            errors.append(
                f"{prefix}: scope {record['scope']!r} does not match "
                f"metadata scope {expected_scope!r}"
            )
        if str(record["stock_code"]) != str(metadata["stock_code"]):
            errors.append(f"{prefix}: stock_code does not match metadata")
        if record["company"] != metadata["company"]:
            errors.append(f"{prefix}: company does not match metadata")
        if record["currency"] != metadata["currency"]:
            errors.append(f"{prefix}: currency does not match metadata")
        if record["unit"] != metadata["unit"]:
            errors.append(f"{prefix}: unit does not match metadata")
        if record["currency"] not in contract["allowed_currencies"]:
            errors.append(f"{prefix}: unsupported currency {record['currency']!r}")
        if record["unit"] not in contract["allowed_units"]:
            errors.append(f"{prefix}: unsupported unit {record['unit']!r}")
        if not PERIOD_PATTERN.fullmatch(str(record["period"])):
            errors.append(f"{prefix}: invalid period {record['period']!r}")
        if not str(record["metric_key"]).strip():
            errors.append(f"{prefix}: metric_key is empty")
        if not str(record["metric_label"]).strip():
            errors.append(f"{prefix}: metric_label is empty")
        if contract["require_line_code"] and not str(record["line_code"]).strip():
            errors.append(f"{prefix}: line_code is required")
        if (
            contract["require_extraction_method"]
            and not str(record["extraction_method"]).strip()
        ):
            errors.append(f"{prefix}: extraction_method is required")
        if record["value"] is None and contract["require_missing_reason_for_null"]:
            if not str(record.get("missing_reason") or "").strip():
                errors.append(f"{prefix}: null value requires missing_reason")

        page = record["pdf_page"]
        if contract["require_pdf_page"] and (
            not isinstance(page, int) or isinstance(page, bool) or page <= 0
        ):
            errors.append(f"{prefix}: pdf_page must be a positive integer")

        source_file = str(record["source_file"])
        source_path = company_dir / "source_pdfs" / source_file
        if contract["require_source_file"] and not source_path.is_file():
            errors.append(f"{prefix}: source file not found: {source_path}")
            continue
        source_hash = str(record["source_sha256"])
        if contract["require_source_hash"] and not SHA256_PATTERN.fullmatch(source_hash):
            errors.append(f"{prefix}: source_sha256 is not a lowercase SHA-256")
            continue
        if source_file not in verified_files:
            verified_files[source_file] = _sha256(source_path)
        if verified_files[source_file] != source_hash:
            errors.append(f"{prefix}: source_sha256 does not match source PDF")

    if errors:
        raise DataContractError("\n".join(errors))


def _validate_freshness(payload: dict[str, Any], rules: dict[str, Any]) -> None:
    metadata = payload["metadata"]
    analysis_date = date.fromisoformat(metadata["analysis_date"])
    market_date = date.fromisoformat(metadata["market_data_as_of"])
    age_days = (analysis_date - market_date).days
    maximum = int(rules["freshness"]["maximum_market_data_age_days"])
    if age_days < 0:
        raise DataContractError("market_data_as_of cannot be after analysis_date")
    if age_days > maximum:
        raise DataContractError(
            f"Market data is {age_days} days old; maximum allowed is {maximum} days"
        )


def _validate_formulas(payload: dict[str, Any]) -> None:
    formulas = payload.get("formulas")
    if not isinstance(formulas, dict):
        raise DataContractError("formulas must be an object")
    missing = sorted(REQUIRED_FORMULAS - set(formulas))
    if missing:
        raise DataContractError(f"Missing required formulas: {missing}")
    empty = sorted(key for key, value in formulas.items() if not str(value).strip())
    if empty:
        raise DataContractError(f"Empty formula descriptions: {empty}")


def _validate_financial_math(payload: dict[str, Any]) -> None:
    errors: list[str] = []
    annual_rows = payload.get("annual_metrics", [])
    previous_revenue: float | int | None = None
    for row in annual_rows:
        period = row.get("period", "unknown")
        revenue = row.get("revenue")
        if revenue not in (None, 0):
            expected_gross_margin = row["gross_profit"] / revenue
            expected_operating_margin = row["operating_profit"] / revenue
            if not _close(row["gross_margin"], expected_gross_margin):
                errors.append(f"{period}: gross_margin formula mismatch")
            if not _close(row["operating_margin"], expected_operating_margin):
                errors.append(f"{period}: operating_margin formula mismatch")
        if previous_revenue not in (None, 0) and revenue is not None:
            expected_growth = revenue / previous_revenue - 1
            if not _close(row["revenue_growth"], expected_growth):
                errors.append(f"{period}: revenue_growth formula mismatch")
        expected_fcf = (
            row["operating_cash_flow"]
            + row["capex_ppe_cashflow"]
            + row["capex_intangible_cashflow"]
        )
        if not _close(row["reported_free_cash_flow"], expected_fcf):
            errors.append(f"{period}: reported_free_cash_flow formula mismatch")
        previous_revenue = revenue

    for row in payload.get("balance_metrics", []):
        period = row.get("period", "unknown")
        expected_net_debt = row["interest_bearing_debt"] - row["cash_and_equivalents"]
        if not _close(row["strict_net_debt"], expected_net_debt):
            errors.append(f"{period}: strict_net_debt formula mismatch")

    for name, case in payload.get("dcf", {}).get("cases", {}).items():
        expected_ev = case["pv_forecast_fcff"] + case["pv_terminal_value"]
        expected_equity = expected_ev - case["adjusted_net_debt"]
        if not _close(case["enterprise_value"], expected_ev):
            errors.append(f"DCF {name}: enterprise value bridge mismatch")
        if not _close(case["equity_value"], expected_equity):
            errors.append(f"DCF {name}: equity value bridge mismatch")

    if errors:
        raise DataContractError("\n".join(errors))


def validate_analysis_payload(
    payload: dict[str, Any], company_dir: Path, rules: dict[str, Any] | None = None
) -> dict[str, Any]:
    active_rules = rules or load_rules()
    required_sections = {
        "metadata",
        "source_records",
        "annual_metrics",
        "balance_metrics",
        "dcf",
        "formulas",
    }
    missing = sorted(required_sections - set(payload))
    if missing:
        raise DataContractError(f"Missing payload sections: {missing}")
    _validate_records(payload, company_dir, active_rules)
    _validate_freshness(payload, active_rules)
    _validate_formulas(payload)
    _validate_financial_math(payload)
    source_files = sorted(
        {str(record["source_file"]) for record in payload["source_records"]}
    )
    return {
        "status": "PASS",
        "schema_version": active_rules["schema_version"],
        "reporting_scope": _expected_scope(payload["metadata"]["scope"]),
        "source_record_count": len(payload["source_records"]),
        "source_file_count": len(source_files),
        "checks": [
            "source_traceability",
            "source_sha256",
            "reporting_scope",
            "period",
            "currency_and_unit",
            "market_data_freshness",
            "required_formulas",
            "financial_formula_recalculation",
        ],
    }
