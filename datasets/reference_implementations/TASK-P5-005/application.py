from datetime import date as Date
from decimal import Decimal

_expenses: list[dict[str, object]] = []

def _amount(value: object) -> Decimal:
    try:
        result = Decimal(str(value))
    except Exception as exc:
        raise ValueError("invalid amount") from exc
    if result <= 0:
        raise ValueError("amount must be positive")
    return result

def add_expense(date: str, category: str, amount: str) -> str:
    Date.fromisoformat(date)
    if not category:
        raise ValueError("category is required")
    _expenses.append({"date": date, "category": category, "amount": _amount(amount)})
    return str(len(_expenses))

def total_by_category(category: str) -> str:
    total = sum((e["amount"] for e in _expenses if e["category"] == category), Decimal(0))
    return f"{total:.2f}"

def monthly_total(year: int, month: int) -> str:
    if month < 1 or month > 12:
        raise ValueError("invalid month")
    total = sum(
        (e["amount"] for e in _expenses if e["date"][:7] == f"{year:04d}-{month:02d}"),
        Decimal(0),
    )
    return f"{total:.2f}"
