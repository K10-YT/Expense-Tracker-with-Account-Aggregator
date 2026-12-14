import json
from typing import Dict, Any
import pandas as pd
from sklearn.ensemble import IsolationForest
from parser import parse_query
from generator import generate_python_code
from reconciliation import flag_self_transfers, flag_recurring_payments
from categorizer import categorize_dataframe, assign_category


# pyrefly: ignore[bad-return]
def query_aa(query: str, raw_payload: Dict[str, Any]) -> pd.DataFrame:
    blueprint = parse_query(query)
    tx_list = raw_payload.get("Account", {}).get("Transactions", {}).get("Transaction", [])

    # Pre-reconcile vault for self-transfers across banks (SBI <-> IOB)
    self_transfer_tx_ids = set()
    vault_df = pd.DataFrame(tx_list)
    if not vault_df.empty and "type" in vault_df.columns and "bank" in vault_df.columns and "amount" in vault_df.columns:
        temp_vdf = vault_df.copy()
        temp_vdf["amount"] = pd.to_numeric(temp_vdf["amount"], errors="coerce").fillna(0.0)
        for col in temp_vdf.columns:
            if "timestamp" in col.lower() or "date" in col.lower():
                temp_vdf[col] = pd.to_datetime(temp_vdf[col], errors="coerce")
        temp_vdf = flag_self_transfers(temp_vdf)
        if "is_self_transfer" in temp_vdf.columns and "txnId" in temp_vdf.columns:
            self_transfer_tx_ids = set(temp_vdf[temp_vdf["is_self_transfer"] == True]["txnId"].dropna())

    filtered_records = []
    filters = blueprint.get("filters", [])

    for tx in tx_list:
        # Pre-assign category and self-transfer flag so filters can query them
        tx_data = dict(tx)
        tx_data["is_self_transfer"] = (tx_data.get("txnId") in self_transfer_tx_ids)
        tx_data["category"] = assign_category(tx_data)

        matches = True
        for cond in filters:
            field = cond["field"]
            op = cond["operator"]
            val = cond["value"]
            raw_val = tx_data.get(field)

            # Handle CONTAINS operator
            if op == "CONTAINS":
                search_term = str(val).strip("'\"").lower()
                target_text = str(raw_val or "").lower()
                if search_term not in target_text:
                    matches = False
                    break
                continue

            if cond.get("is_numeric"):
                left_val = float(raw_val or 0.0)
                right_val = float(val)
            else:
                left_val = str(raw_val or "")
                right_val = str(val).strip("'\"")

            if op == "==" and not (left_val == right_val): matches = False; break
            elif op == "!=" and not (left_val != right_val): matches = False; break
            # pyrefly: ignore[unsupported-operation]
            elif op == ">" and not (left_val > right_val): matches = False; break
            # pyrefly: ignore[unsupported-operation]
            elif op == "<" and not (left_val < right_val): matches = False; break
            # pyrefly: ignore[unsupported-operation]
            elif op == ">=" and not (left_val >= right_val): matches = False; break
            # pyrefly: ignore[unsupported-operation]
            elif op == "<=" and not (left_val <= right_val): matches = False; break

        if matches:
            record = {}
            for field in blueprint["fields"]:
                if field.lower() == "amount":
                    record[field] = float(tx_data.get(field) or 0.0)
                else:
                    record[field] = tx_data.get(field)
            
            # Retain critical metadata fields internally
            for meta_field in ["type", "bank", "narration", "merchant", "txnTimestamp", "txnId", "is_self_transfer", "category", "mode"]:
                if meta_field not in record and meta_field in tx_data:
                    record[meta_field] = tx_data.get(meta_field)

            filtered_records.append(record)

    df = pd.DataFrame(filtered_records)

    if not df.empty:
        # Datetime conversion
        for col in df.columns:
            if "timestamp" in col.lower() or "date" in col.lower():
                df[col] = pd.to_datetime(df[col], errors="coerce")

        # Dual Anomaly Engine (Z-score + Isolation Forest)
        if "amount" in df.columns and len(df) >= 10:
            mean_val = df["amount"].mean()
            std_val = df["amount"].std(ddof=0)
            std_val = std_val if std_val > 0 else 1.0
            df["z_score"] = ((df["amount"] - mean_val) / std_val).round(2)

            features = pd.DataFrame()
            features["amount"] = df["amount"].fillna(0.0)
            if "txnTimestamp" in df.columns and df["txnTimestamp"].notnull().any():
                features["hour"] = df["txnTimestamp"].dt.hour.fillna(12)
                features["dayofweek"] = df["txnTimestamp"].dt.dayofweek.fillna(2)
            else:
                features["hour"] = 12
                features["dayofweek"] = 2

            iso_model = IsolationForest(contamination=0.03, random_state=42)
            predictions = iso_model.fit_predict(features)
            raw_scores = iso_model.decision_function(features)
            df["ml_anomaly_score"] = (-raw_scores).round(3)
            df["is_anomaly_ml"] = (predictions == -1)
            df["is_anomaly"] = (df["z_score"] > 1.5) | df["is_anomaly_ml"]
        else:
            df["z_score"] = 0.0
            df["ml_anomaly_score"] = 0.0
            df["is_anomaly_ml"] = False
            df["is_anomaly"] = False

        # Apply Cross-Bank Reconciliation & Subscriptions
        if "is_self_transfer" not in df.columns:
            df = flag_self_transfers(df)
        df = flag_recurring_payments(df)
        # Apply Merchant Auto-Categorization
        if "category" not in df.columns:
            df = categorize_dataframe(df)

        # Apply ORDER BY
        order_by = blueprint.get("order_by")
        if order_by and order_by["field"] in df.columns:
            is_asc = (order_by["direction"] == "ASC")
            df = df.sort_values(by=order_by["field"], ascending=is_asc)

        # Apply LIMIT
        limit_val = blueprint.get("limit")
        if limit_val is not None:
            df = df.head(limit_val)

    return df


def transpile_to_file(input_file: str = "input.txt", output_file: str = "generated_extractor.py"):
    with open(input_file, "r", encoding="utf-8") as f:
        query_text = f.read().strip()

    blueprint = parse_query(query_text)
    code = generate_python_code(blueprint)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(code)

    print(f"Transpiled '{input_file}' -> '{output_file}' successfully!")


if __name__ == "__main__":
    with open("real_aa_data.json", "r", encoding="utf-8") as f:
        real_data = json.load(f)

    print("=== Category Intelligence Engine ===\n")
    
    # Query all expenses with categories
    cat_query = "GET merchant, amount, category, bank FROM transactions WHERE type = 'DEBIT' ORDER BY amount DESC LIMIT 15"
    print(f"Executing: \"{cat_query}\"\n")
    
    df = query_aa(cat_query, real_data)
    print(df[["merchant", "amount", "category", "bank"]].to_string(index=False))

    print("\n--- Spending Breakdown by Category ---")
    cat_summary = df.groupby("category")["amount"].agg(["count", "sum"]).rename(columns={"count": "Txns", "sum": "Total (₹)"})
    print(cat_summary.to_string())