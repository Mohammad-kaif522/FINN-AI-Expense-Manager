"""Turns text like "swiggy 350 yesterday" into a transaction dict."""
import re
from datetime import date, timedelta

CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Health", "Fun", "Education", "Other"]

KEYWORDS = {
    "Food": r"swiggy|zomato|food|lunch|dinner|breakfast|coffee|tea|chai|cafe|grocer|snack|restaurant|biryani|pizza|burger|canteen|mess",
    "Transport": r"uber|ola|rapido|metro|bus|petrol|fuel|cab|auto|train|flight|ticket|parking",
    "Shopping": r"amazon|flipkart|myntra|shop|cloth|shoe|shirt|jeans|gadget",
    "Bills": r"rent|electric|wifi|recharge|jio|airtel|bill|emi|insurance|hostel|subscription",
    "Health": r"doctor|medicine|pharmacy|gym|hospital|clinic|dental",
    "Fun": r"movie|netflix|spotify|game|party|trip|concert|outing|prime",
    "Education": r"course|book|udemy|fees|tuition|exam|coursera|stationery",
}
INCOME = re.compile(r"^\+|salary|stipend|income|received|freelance|refund|cashback|pocket money|scholarship")


def guess_category(text: str) -> str:
    low = text.lower()
    for cat, pattern in KEYWORDS.items():
        if re.search(pattern, low):
            return cat
    return "Other"


def parse_quick(text: str, today: date | None = None) -> dict | None:
    today = today or date.today()
    m = re.search(r"(\d[\d,]*\.?\d*)\s*(k\b)?", text, re.I)
    if not m:
        return None
    amount = float(m.group(1).replace(",", ""))
    if m.group(2):
        amount *= 1000
    if amount <= 0:
        return None
    low = text.lower()
    when = today - timedelta(days=1) if "yesterday" in low else today
    desc = text.replace(m.group(0), "", 1)
    desc = re.sub(r"yesterday|today", "", desc, flags=re.I).lstrip("+")
    desc = re.sub(r"\s+", " ", desc).strip() or "Untitled"
    is_income = bool(INCOME.search(low))
    return {
        "date": when.isoformat(),
        "description": desc[0].upper() + desc[1:],
        "amount": amount,
        "type": "in" if is_income else "out",
        "category": "Income" if is_income else guess_category(low),
    }
