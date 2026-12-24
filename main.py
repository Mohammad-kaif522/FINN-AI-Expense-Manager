import csv
import io
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles

from .ai import get_advice
from .categorizer import CATEGORIES, parse_quick
from .database import db, init_db
from .insights import summarize
from .schemas import BudgetUpdate, CategoryUpdate, QuickAdd

MONTH = Query(pattern=r"^\d{4}-\d{2}$")
app = FastAPI(title="Finn – AI expense manager")
init_db()


def _rows(conn, month: str) -> list[dict]:
    cur = conn.execute("SELECT * FROM transactions WHERE date LIKE ? ORDER BY date DESC, id DESC", (month + "%",))
    return [dict(r) for r in cur]


def _budgets(conn) -> dict[str, float]:
    return {r["category"]: r["monthly_limit"] for r in conn.execute("SELECT * FROM budgets")}


def _prev_month(month: str) -> str:
    y, m = map(int, month.split("-"))
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def _summary(month: str) -> dict:
    with db() as conn:
        rows, budgets = _rows(conn, month), _budgets(conn)
        prev = sum(r["amount"] for r in _rows(conn, _prev_month(month)) if r["type"] == "out")
    return summarize(rows, budgets, month, prev)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/summary")
def summary(month: str = MONTH):
    return _summary(month)


@app.post("/api/transactions/quick", status_code=201)
def quick_add(body: QuickAdd):
    t = parse_quick(body.text)
    if not t:
        raise HTTPException(422, "Include an amount, for example “chai 20”.")
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO transactions (date, description, amount, type, category) VALUES (?,?,?,?,?)",
            (t["date"], t["description"], t["amount"], t["type"], t["category"]))
        t["id"] = cur.lastrowid
    return t


@app.patch("/api/transactions/{tid}")
def set_category(tid: int, body: CategoryUpdate):
    if body.category not in CATEGORIES:
        raise HTTPException(422, "Unknown category.")
    with db() as conn:
        cur = conn.execute("UPDATE transactions SET category=? WHERE id=? AND type='out'", (body.category, tid))
        if cur.rowcount == 0:
            raise HTTPException(404, "Transaction not found.")
    return {"ok": True}


@app.delete("/api/transactions/{tid}", status_code=204)
def delete_transaction(tid: int):
    with db() as conn:
        conn.execute("DELETE FROM transactions WHERE id=?", (tid,))
    return Response(status_code=204)


@app.put("/api/budgets/{category}")
def set_budget(category: str, body: BudgetUpdate):
    if category not in CATEGORIES:
        raise HTTPException(422, "Unknown category.")
    with db() as conn:
        if body.monthly_limit == 0:
            conn.execute("DELETE FROM budgets WHERE category=?", (category,))
        else:
            conn.execute("INSERT INTO budgets (category, monthly_limit) VALUES (?,?) "
                         "ON CONFLICT(category) DO UPDATE SET monthly_limit=excluded.monthly_limit",
                         (category, body.monthly_limit))
    return {"ok": True}


@app.get("/api/ai/advice")
def ai_advice(month: str = MONTH):
    text, source = get_advice(_summary(month))
    return {"advice": text, "source": source}


@app.get("/api/export.csv")
def export_csv():
    with db() as conn:
        rows = conn.execute("SELECT date, description, type, category, amount FROM transactions ORDER BY date").fetchall()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "description", "type", "category", "amount"])
    w.writerows([tuple(r) for r in rows])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=finn-transactions.csv"})


@app.post("/api/demo", status_code=201)
def load_demo():
    today = date.today()
    d = lambda day: date(today.year, today.month, min(day, today.day)).isoformat()
    sample = [(1, "Stipend", 30000, "in", "Income"), (1, "Hostel rent", 8000, "out", "Bills"),
              (2, "Groceries", 1450, "out", "Food"), (3, "Uber to campus", 220, "out", "Transport"),
              (4, "Udemy course", 499, "out", "Education"), (5, "Swiggy dinner", 480, "out", "Food"),
              (6, "Netflix", 199, "out", "Fun"), (8, "Amazon headphones", 2299, "out", "Shopping"),
              (9, "Pharmacy", 350, "out", "Health"), (10, "Chai and snacks", 160, "out", "Food"),
              (12, "Metro card", 500, "out", "Transport")]
    with db() as conn:
        conn.executemany("INSERT INTO transactions (date, description, amount, type, category) VALUES (?,?,?,?,?)",
                         [(d(day), desc, amt, typ, cat) for day, desc, amt, typ, cat in sample])
        conn.executemany("INSERT OR REPLACE INTO budgets (category, monthly_limit) VALUES (?,?)",
                         [("Food", 5000), ("Transport", 1500), ("Shopping", 2000), ("Bills", 9000), ("Fun", 800)])
    return {"ok": True}


@app.delete("/api/data", status_code=204)
def clear_data():
    with db() as conn:
        conn.execute("DELETE FROM transactions")
        conn.execute("DELETE FROM budgets")
    return Response(status_code=204)


app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True), name="frontend")
