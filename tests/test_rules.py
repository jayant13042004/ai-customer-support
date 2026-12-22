from datetime import date, timedelta

import pytest
from app.db import engine
from app.rules import eligibility
from app.tools import Tools


@pytest.mark.parametrize(
    "age,expected",
    [
        (29, "eligible"),
        (30, "eligible"),
        (31, "outside_window"),
        (-1, "missing_date"),
        (None, "missing_date"),
    ],
)
def test_window(age, expected):
    now = date.today()
    assert (
        eligibility("delivered", now - timedelta(days=age) if age else None, False, now)
        == expected
    )


def test_tools():
    with engine.connect() as c:
        t = Tools(c, 1, None, [])
        assert t.call("lookup_customer").name == "Sam Demo"
        assert t.call("lookup_order", order_id="ORD-9000") is None
        assert (
            t.call("check_refund_eligibility", order_id="ORD-1045").reason
            == "already_refunded"
        )
        with pytest.raises(ValueError):
            t.call("refund")
        with pytest.raises(ValueError):
            t.call("lookup_customer", customer=2)
