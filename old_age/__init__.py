"""Research-only checkpoints. No entitlement or payment authorisation."""
from .benefits import (
    annual_returns, common_return_methods, compare_return_methods, exact_satang, first_pension,
    legacy_returns, lump_sum, lump_sum_extra, pension_credits, pension_start, period_return, resumed_pension,
    return_rate, survivor_balance, tfpa_lump_sum, verified_periods,
)


def calculate(case):
    """ทางเข้าหลัก นำเข้าเมื่อเรียกเพื่อให้ python -m old_age.engine รันได้โดยไม่เตือน"""
    from .engine import calculate as run
    return run(case)


__all__ = [
    "calculate",
    "annual_returns", "common_return_methods", "compare_return_methods", "exact_satang", "first_pension",
    "legacy_returns", "lump_sum", "lump_sum_extra", "pension_credits", "pension_start", "period_return", "resumed_pension",
    "return_rate", "survivor_balance", "tfpa_lump_sum", "verified_periods",
]
