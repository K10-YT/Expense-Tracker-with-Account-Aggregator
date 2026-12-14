import pandas as pd
from datetime import timedelta
from collections import defaultdict

def flag_self_transfers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detects internal money movement between SBI and IOB.
    Criteria:
      - One transaction is DEBIT, the other is CREDIT.
      - Different banks (SBI vs IOB).
      - Exact same amount.
      - Timestamps are within 24 hours of each other.
    Optimized: Uses amount-indexed candidate grouping for O(N) evaluation.
    """
    df = df.copy()
    df["is_self_transfer"] = False

    if "bank" not in df.columns or "type" not in df.columns or "amount" not in df.columns:
        return df

    has_time = "txnTimestamp" in df.columns

    credit_mask = df["type"] == "CREDIT"
    credit_indices = df[credit_mask].index
    credit_amounts = df.loc[credit_mask, "amount"].values
    credit_banks = df.loc[credit_mask, "bank"].values
    credit_times = df.loc[credit_mask, "txnTimestamp"].values if has_time else [None] * len(credit_indices)

    credits_by_amount = defaultdict(list)
    for c_idx, c_amt, c_bank, c_time in zip(credit_indices, credit_amounts, credit_banks, credit_times):
        credits_by_amount[c_amt].append((c_idx, c_bank, c_time))

    debit_mask = df["type"] == "DEBIT"
    debit_indices = df[debit_mask].index
    debit_amounts = df.loc[debit_mask, "amount"].values
    debit_banks = df.loc[debit_mask, "bank"].values
    debit_times = df.loc[debit_mask, "txnTimestamp"].values if has_time else [None] * len(debit_indices)

    matched_credits = set()
    self_transfer_indices = set()

    for d_idx, d_amt, d_bank, d_time in zip(debit_indices, debit_amounts, debit_banks, debit_times):
        candidates = credits_by_amount.get(d_amt, [])
        for c_idx, c_bank, c_time in candidates:
            if c_idx in matched_credits:
                continue
            if c_bank != d_bank:
                if pd.notnull(d_time) and pd.notnull(c_time):
                    # Convert numpy datetime64 or pd.Timestamp to timedelta seconds
                    d_ts = pd.to_datetime(d_time)
                    c_ts = pd.to_datetime(c_time)
                    time_diff = abs((d_ts - c_ts).total_seconds())
                    if time_diff <= 86400:  # 24 hours in seconds
                        self_transfer_indices.add(d_idx)
                        self_transfer_indices.add(c_idx)
                        matched_credits.add(c_idx)
                        break
                else:
                    self_transfer_indices.add(d_idx)
                    self_transfer_indices.add(c_idx)
                    matched_credits.add(c_idx)
                    break

    if self_transfer_indices:
        df.loc[list(self_transfer_indices), "is_self_transfer"] = True

    return df


def flag_recurring_payments(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identifies recurring subscriptions/bills.
    Criteria:
      - Same merchant and same amount occurring 2 or more times.
    """
    df = df.copy()
    df["is_recurring"] = False

    if "merchant" in df.columns and "amount" in df.columns:
        counts = df.groupby(["merchant", "amount"])["amount"].transform("count")
        # Flag transactions that occur at least twice with the same merchant and amount
        df["is_recurring"] = counts >= 2

    return df
