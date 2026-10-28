import json
import pandas as pd
import numpy as np

# 1. Load the raw AA JSON safely with utf-8
with open("sample_aa.json", "r", encoding="utf-8") as f:
    raw_payload = json.load(f)

# 2. Extract transactions safely
tx_list = raw_payload.get("Account", {}).get("Transactions", {}).get("Transaction", [])

# 3. Filter and extract fields
records = [
    {
        "narration": tx.get("narration"),
        "amount": float(tx.get("amount") or 0.0),
        "txnTimestamp": tx.get("txnTimestamp")
    }
    for tx in tx_list
    if (str(tx.get("type") or "") == 'DEBIT')
]

# 4. Create Pandas DataFrame
df = pd.DataFrame(records)

# Convert timestamp to pandas datetime
for col in df.columns:
    if "timestamp" in col.lower() or "date" in col.lower():
        df[col] = pd.to_datetime(df[col], errors='coerce')

# 5. Expense Anomaly Detection Engine (Z-Score Model)
if not df.empty and "amount" in df.columns:
    mean_val = df["amount"].mean()
    std_val = df["amount"].std(ddof=0)
    std_val = std_val if std_val > 0 else 1.0  # Avoid divide by zero
    
    df["z_score"] = ((df["amount"] - mean_val) / std_val).round(2)
    # Flag expenses greater than 1.5 standard deviations from mean
    df["is_anomaly"] = df["z_score"] > 1.5

if __name__ == "__main__":
    print(f"\n--- Extracted Transactions ({len(df)} records) ---")
    print(df.to_string(index=False))
    
    if "is_anomaly" in df.columns:
        anomalies = df[df["is_anomaly"] == True]
        print(f"\n[!] ANOMALIES DETECTED: {len(anomalies)}")
        if not anomalies.empty:
            print(anomalies[["narration", "amount", "z_score"]].to_string(index=False))
