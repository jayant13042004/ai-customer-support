from datetime import date


def eligibility(
    status: str, delivered: date | None, refunded: bool, today: date
) -> str:
    if refunded:
        return "already_refunded"
    if status != "delivered":
        return "not_delivered"
    if delivered is None or delivered > today:
        return "missing_date"
    return "eligible" if (today - delivered).days <= 30 else "outside_window"
