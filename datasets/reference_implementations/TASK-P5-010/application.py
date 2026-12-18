import math

class ValidationError(ValueError):
    pass

def validate_records(records: list) -> list:
    normalized = []
    for record in records:
        if "id" not in record or "value" not in record:
            raise ValidationError("id and value are required")
        value = record["value"]
        try:
            numeric = float(value)
        except (TypeError, ValueError) as exc:
            raise ValidationError("value must be numeric") from exc
        if not math.isfinite(numeric):
            raise ValidationError("value must be finite")
        normalized.append({"id": str(record["id"]), "value": numeric})
    return normalized

def summarize(records: list) -> dict:
    values = [float(record["value"]) for record in records]
    if not values:
        return {"count": 0, "minimum": 0, "maximum": 0, "average": 0}
    return {
        "count": len(values),
        "minimum": min(values),
        "maximum": max(values),
        "average": sum(values) / len(values),
    }

def render_report(records: list[dict[str, object]]) -> str:
    metrics = summarize(records)
    return (
        f"count={metrics['count']} minimum={metrics['minimum']:g} "
        f"maximum={metrics['maximum']:g} average={metrics['average']:.2f}"
    )
