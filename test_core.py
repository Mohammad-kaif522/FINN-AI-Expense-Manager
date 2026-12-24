from datetime import date
from app.categorizer import parse_quick
from app.insights import inr, summarize


def test_parse_expense():
    t = parse_quick("swiggy 350", today=date(2026, 11, 5))
    assert t["amount"] == 350 and t["category"] == "Food" and t["type"] == "out"


def test_parse_yesterday_and_k():
    t = parse_quick("uber 1.5k yesterday", today=date(2026, 11, 5))
    assert t["amount"] == 1500 and t["date"] == "2026-11-04" and t["category"] == "Transport"


def test_parse_income():
    t = parse_quick("+stipend 30000")
    assert t["type"] == "in" and t["category"] == "Income"


def test_parse_needs_amount():
    assert parse_quick("coffee") is None


def test_inr_grouping():
    assert inr(1234567) == "₹12,34,567"


def test_over_budget_warning():
    rows = [{"type": "out", "category": "Food", "amount": 6000, "description": "x", "date": "2026-11-01"}]
    s = summarize(rows, {"Food": 5000}, "2026-11", today=date(2026, 11, 5))
    assert any("over" in i["text"] and i["warn"] for i in s["insights"])
