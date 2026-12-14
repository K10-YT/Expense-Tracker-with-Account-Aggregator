"""
analytics.py — Full Portfolio Expense Analytics Engine
Processes the entire AA vault for comprehensive expense tracking
without touching the core transpiler pipeline.
"""
import pandas as pd
import numpy as np
from categorizer import categorize_dataframe, assign_category
from reconciliation import flag_self_transfers, flag_recurring_payments


# ── Default Monthly Budgets per Category (₹) ──
DEFAULT_BUDGETS = {
    "Food & Dining": 8000,
    "Education & Fees": 25000,
    "Transit & Travel": 5000,
    "Shopping & Retail": 10000,
    "Health & Medical": 5000,
    "Personal & Others": 15000,
}


def build_full_ledger(raw_payload: dict) -> pd.DataFrame:
    """
    Processes the entire AA vault into a clean, enriched DataFrame.
    Applies: amount coercion, timestamp parsing, merchant fallback,
    self-transfer detection, categorization, recurring flagging.
    """
    tx_list = raw_payload.get("Account", {}).get("Transactions", {}).get("Transaction", [])
    if not tx_list:
        return pd.DataFrame()

    df = pd.DataFrame(tx_list)

    # Coerce amount to float
    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

    # Coerce all timestamp/date columns
    for col in df.columns:
        if "timestamp" in col.lower() or "date" in col.lower():
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # Use narration as merchant fallback (sample_aa.json has no merchant field)
    if "merchant" not in df.columns and "narration" in df.columns:
        df["merchant"] = df["narration"]

    # Self-transfer detection (requires bank + type + amount)
    if all(c in df.columns for c in ["bank", "type", "amount"]):
        df = flag_self_transfers(df)
    else:
        df["is_self_transfer"] = False

    # Auto-categorization
    df = categorize_dataframe(df)

    # Recurring payment detection
    df = flag_recurring_payments(df)

    return df


def compute_income_expense(df: pd.DataFrame) -> dict:
    """Total income, expense, net savings, savings rate."""
    if df.empty or "type" not in df.columns:
        return {"income": 0.0, "expense": 0.0, "net": 0.0, "savings_rate": 0.0}

    income = float(df[df["type"] == "CREDIT"]["amount"].sum())
    expense = float(df[df["type"] == "DEBIT"]["amount"].sum())
    net = income - expense
    rate = round((net / income * 100), 1) if income > 0 else 0.0

    return {"income": income, "expense": expense, "net": net, "savings_rate": rate}


def monthly_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Month-by-month income / expense / net breakdown."""
    if df.empty or "txnTimestamp" not in df.columns or "type" not in df.columns:
        return pd.DataFrame()

    valid = df[df["txnTimestamp"].notnull()].copy()
    if valid.empty:
        return pd.DataFrame()

    valid["month"] = valid["txnTimestamp"].dt.strftime("%Y-%m")

    debits = valid[valid["type"] == "DEBIT"].groupby("month")["amount"].sum().rename("expense")
    credits = valid[valid["type"] == "CREDIT"].groupby("month")["amount"].sum().rename("income")

    result = pd.concat([credits, debits], axis=1).fillna(0).reset_index()
    result["net"] = result["income"] - result["expense"]
    return result.sort_values("month")


def category_spending(df: pd.DataFrame) -> pd.DataFrame:
    """Category-wise spending breakdown (debits only, excl. internal transfers)."""
    if df.empty or "category" not in df.columns or "type" not in df.columns:
        return pd.DataFrame()

    expenses = df[(df["type"] == "DEBIT") & (df["category"] != "Internal Transfer")]
    if expenses.empty:
        return pd.DataFrame()

    agg = expenses.groupby("category").agg(
        total=("amount", "sum"),
        count=("amount", "count"),
        avg=("amount", "mean"),
        peak=("amount", "max"),
    ).reset_index().sort_values("total", ascending=False)

    return agg


def dayofweek_pattern(df: pd.DataFrame) -> pd.DataFrame:
    """Day-of-week spending pattern (debits only)."""
    if df.empty or "txnTimestamp" not in df.columns or "type" not in df.columns:
        return pd.DataFrame()

    exp = df[(df["type"] == "DEBIT") & df["txnTimestamp"].notnull()].copy()
    if exp.empty:
        return pd.DataFrame()

    exp["dow"] = exp["txnTimestamp"].dt.day_name()
    exp["dow_num"] = exp["txnTimestamp"].dt.dayofweek

    return exp.groupby(["dow_num", "dow"]).agg(
        total=("amount", "sum"), count=("amount", "count")
    ).reset_index().sort_values("dow_num")


def hourly_pattern(df: pd.DataFrame) -> pd.DataFrame:
    """Hourly spending pattern (debits only)."""
    if df.empty or "txnTimestamp" not in df.columns or "type" not in df.columns:
        return pd.DataFrame()

    exp = df[(df["type"] == "DEBIT") & df["txnTimestamp"].notnull()].copy()
    if exp.empty:
        return pd.DataFrame()

    exp["hour"] = exp["txnTimestamp"].dt.hour
    return exp.groupby("hour").agg(
        total=("amount", "sum"), count=("amount", "count")
    ).reset_index().sort_values("hour")


def top_merchants(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top N merchants by total spending."""
    if df.empty or "type" not in df.columns:
        return pd.DataFrame()

    merchant_col = "merchant" if "merchant" in df.columns else ("narration" if "narration" in df.columns else None)
    if merchant_col is None:
        return pd.DataFrame()

    exp = df[df["type"] == "DEBIT"]
    if exp.empty:
        return pd.DataFrame()

    result = exp.groupby(merchant_col).agg(
        total=("amount", "sum"), count=("amount", "count"), avg=("amount", "mean")
    ).reset_index()

    if merchant_col != "merchant":
        result = result.rename(columns={merchant_col: "merchant"})

    return result.sort_values("total", ascending=False).head(n)


def recurring_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Recurring / subscription payments summary."""
    if df.empty or "is_recurring" not in df.columns:
        return pd.DataFrame()

    rec = df[df["is_recurring"] == True].copy()
    if rec.empty:
        return pd.DataFrame()

    merchant_col = "merchant" if "merchant" in rec.columns else ("narration" if "narration" in rec.columns else None)
    if merchant_col is None:
        return pd.DataFrame()

    summary = rec.groupby([merchant_col, "amount"]).agg(
        occurrences=("amount", "count"),
    ).reset_index()

    if merchant_col != "merchant":
        summary = summary.rename(columns={merchant_col: "merchant"})

    summary["est_monthly"] = summary["amount"]
    return summary.sort_values("amount", ascending=False)


def spending_velocity(df: pd.DataFrame) -> dict:
    """Spending rate over the tracked period."""
    if df.empty or "txnTimestamp" not in df.columns or "type" not in df.columns:
        return {"daily_avg": 0.0, "weekly_avg": 0.0, "days_tracked": 0, "total_txns": 0}

    exp = df[(df["type"] == "DEBIT") & df["txnTimestamp"].notnull()]
    if exp.empty:
        return {"daily_avg": 0.0, "weekly_avg": 0.0, "days_tracked": 0, "total_txns": 0}

    min_d = exp["txnTimestamp"].min()
    max_d = exp["txnTimestamp"].max()
    days = max((max_d - min_d).days, 1)
    total = float(exp["amount"].sum())

    return {
        "daily_avg": round(total / days, 0),
        "weekly_avg": round(total / days * 7, 0),
        "days_tracked": days,
        "total_txns": len(exp),
    }


# pyrefly: ignore[bad-function-definition]
def budget_status(df: pd.DataFrame, budgets: dict = None) -> pd.DataFrame:
    """
    Per-category budget usage for the most recent month.
    Returns: category, spent, budget, pct, status
    """
    if budgets is None:
        budgets = DEFAULT_BUDGETS

    if df.empty or "category" not in df.columns or "type" not in df.columns:
        return pd.DataFrame()

    expenses = df[(df["type"] == "DEBIT") & (df["category"] != "Internal Transfer")]
    if expenses.empty:
        return pd.DataFrame()

    # Filter to latest month if timestamps available
    if "txnTimestamp" in expenses.columns and expenses["txnTimestamp"].notnull().any():
        latest = expenses["txnTimestamp"].max()
        month_start = latest.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_df = expenses[expenses["txnTimestamp"] >= month_start]
        if not month_df.empty:
            cat_spend = month_df.groupby("category")["amount"].sum().reset_index().rename(columns={"amount": "total"})
        else:
            cat_spend = expenses.groupby("category")["amount"].sum().reset_index().rename(columns={"amount": "total"})
    else:
        cat_spend = expenses.groupby("category")["amount"].sum().reset_index().rename(columns={"amount": "total"})

    rows = []
    for _, row in cat_spend.iterrows():
        cat = row["category"]
        spent = row["total"]
        budget = budgets.get(cat, 10000)
        if budget <= 0:
            continue
        pct = round(spent / budget * 100, 1)
        if pct <= 75:
            status = "On Track"
        elif pct <= 100:
            status = "Warning"
        else:
            status = "Over Budget"
        rows.append({"category": cat, "spent": spent, "budget": budget, "pct": pct, "status": status})

    return pd.DataFrame(rows).sort_values("pct", ascending=False) if rows else pd.DataFrame()


# pyrefly: ignore[bad-function-definition]
def financial_health_score(df: pd.DataFrame, budgets: dict = None) -> dict:
    """
    Composite financial health score (0–100).
    Components:
      - Savings Rate Score   (0–40 pts): Higher savings = higher score
      - Budget Adherence     (0–30 pts): Fewer over-budget categories = higher
      - Spending Consistency (0–30 pts): Lower daily CoV = higher
    """
    ie = compute_income_expense(df)

    # ── Savings component (max 40 pts) ──
    rate = ie["savings_rate"]
    savings_score = min(max(rate, 0) / 50 * 40, 40)

    # ── Budget component (max 30 pts) ──
    bs = budget_status(df, budgets)
    if not bs.empty:
        on_track = len(bs[bs["status"] != "Over Budget"])
        total_cats = len(bs)
        budget_score = (on_track / total_cats) * 30 if total_cats > 0 else 30
    else:
        budget_score = 30

    # ── Consistency component (max 30 pts) ──
    consistency_score = 15  # neutral default
    if "txnTimestamp" in df.columns and "type" in df.columns:
        exp = df[(df["type"] == "DEBIT") & df["txnTimestamp"].notnull()].copy()
        if len(exp) > 5:
            exp["date_only"] = exp["txnTimestamp"].dt.date
            daily = exp.groupby("date_only")["amount"].sum()
            if daily.mean() > 0:
                cov = daily.std() / daily.mean()
                consistency_score = max(30 - cov * 10, 0)

    # pyrefly: ignore[unnecessary-type-conversion]
    total = int(round(savings_score + budget_score + consistency_score))
    total = max(0, min(100, total))

    if total >= 80:
        grade, color = "Excellent", "#34C759"
    elif total >= 60:
        grade, color = "Good", "#10B981"
    elif total >= 40:
        grade, color = "Fair", "#F59E0B"
    else:
        grade, color = "Needs Attention", "#EF4444"

    return {
        "score": total,
        "grade": grade,
        "color": color,
        "savings_pts": round(savings_score),
        "budget_pts": round(budget_score),
        "consistency_pts": round(consistency_score),
    }

