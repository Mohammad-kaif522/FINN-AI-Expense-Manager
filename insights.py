"""Rule-based spending analysis. Fast, free, and also the fallback for the AI advice."""
import re
from calendar import monthrange
from datetime import date


def inr(n: float) -> str:
    n = round(n)
    s = str(abs(n))
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return ("-" if n < 0 else "") + "₹" + s


def summarize(rows: list[dict], budgets: dict[str, float], month: str,
              prev_spent: float = 0.0, today: date | None = None) -> dict:
    today = today or date.today()
    by_cat: dict[str, float] = {}
    income = spent = 0.0
    for r in rows:
        if r["type"] == "in":
            income += r["amount"]
        else:
            spent += r["amount"]
            by_cat[r["category"]] = by_cat.get(r["category"], 0) + r["amount"]

    tips: list[dict] = []
    if not rows:
        tips.append({"text": "Add a few transactions and Finn will start spotting patterns.", "warn": False})
        return _pack(rows, by_cat, income, spent, budgets, tips)

    if by_cat:
        cat, val = max(by_cat.items(), key=lambda kv: kv[1])
        tips.append({"text": f"{cat} is your biggest category at {inr(val)}, {round(val / spent * 100)}% of what you spent.", "warn": False})

    year, mon = map(int, month.split("-"))
    days_in_month = monthrange(year, mon)[1]
    is_current = (today.year, today.month) == (year, mon)
    if is_current and spent > 0 and today.day >= 3:
        proj = spent / today.day * days_in_month
        tips.append({"text": f"At this pace you’ll spend about {inr(proj)} by month end ({inr(spent / today.day)} per day).",
                     "warn": income > 0 and proj > income})

    for cat, limit in budgets.items():
        s = by_cat.get(cat, 0)
        if limit > 0 and s > limit:
            tips.append({"text": f"{cat} is {inr(s - limit)} over its {inr(limit)} limit.", "warn": True})
        elif limit > 0 and s > limit * 0.8:
            tips.append({"text": f"{cat} has used {round(s / limit * 100)}% of its limit. {inr(limit - s)} left.", "warn": True})

    if income > 0:
        rate = round((income - spent) / income * 100)
        if rate >= 20:
            tips.append({"text": f"You’re saving {rate}% of your income this month. Nice.", "warn": False})
        elif rate >= 0:
            tips.append({"text": f"You’re saving {rate}% of income. Aim for 20% if you can.", "warn": False})
        else:
            tips.append({"text": f"You’ve spent {inr(spent - income)} more than you earned this month.", "warn": True})

    if prev_spent > 0 and spent > 0 and not is_current:
        ch = round((spent - prev_spent) / prev_spent * 100)
        tips.append({"text": f"Spending is {abs(ch)}% {'higher' if ch >= 0 else 'lower'} than last month.", "warn": False})

    expenses = [r for r in rows if r["type"] == "out"]
    if expenses:
        big = max(expenses, key=lambda r: r["amount"])
        tips.append({"text": f"Largest single expense: {big['description']} at {inr(big['amount'])}.", "warn": False})

    return _pack(rows, by_cat, income, spent, budgets, tips[:6])


def _pack(rows, by_cat, income, spent, budgets, tips):
    return {"transactions": rows, "by_category": by_cat, "income": income,
            "spent": spent, "budgets": budgets, "insights": tips}
