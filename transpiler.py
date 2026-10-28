import json
from typing import Dict, Any
import pandas as pd
from parser import parse_query
from generator import generate_python_code


def query_aa(query: str, raw_payload: Dict[str, Any]) -> pd.DataFrame:
    """
    Executes a query directly against an Account Aggregator JSON dictionary
    in memory and returns a DataFrame with anomaly scores.
    """
    # 1. Parse query into blueprint
    blueprint = parse_query(query)

    # 2. Extract transactions list safely
    tx_list = raw_payload.get("Account", {}).get("Transactions", {}).get("Transaction", [])

    # 3. Filter transactions
    filtered_records = []
    filters = blueprint.get("filters", [])

    for tx in tx_list:
        matches = True
        for cond in filters:
            field = cond["field"]
            op = cond["operator"]
            val = cond["value"]
            
            raw_val = tx.get(field)

            if cond.get("is_numeric"):
                left_val = float(raw_val or 0.0)
                right_val = float(val)
            else:
                left_val = str(raw_val or "")
                right_val = str(val).strip("'\"")

            # Evaluate comparisons safely
            if op == "==" and not (left_val == right_val): matches = False; break
            elif op == "!=" and not (left_val != right_val): matches = False; break
            elif op == ">" and not (left_val > right_val): matches = False; break
            elif op == "<" and not (left_val < right_val): matches = False; break
            elif op == ">=" and not (left_val >= right_val): matches = False; break
            elif op == "<=" and not (left_val <= right_val): matches = False; break

        if matches:
            record = {}
            for field in blueprint["fields"]:
                if field.lower() == "amount":
                    record[field] = float(tx.get(field) or 0.0)
                else:
                    record[field] = tx.get(field)
            filtered_records.append(record)

    # 4. Build DataFrame
    df = pd.DataFrame(filtered_records)

    if not df.empty:
        # Auto-convert timestamp columns
        for col in df.columns:
            if "timestamp" in col.lower() or "date" in col.lower():
                df[col] = pd.to_datetime(df[col], errors="coerce")

        # Anomaly Detection Engine (Z-Score Model)
        if "amount" in df.columns:
            mean_val = df["amount"].mean()
            std_val = df["amount"].std(ddof=0)
            std_val = std_val if std_val > 0 else 1.0
            
            df["z_score"] = ((df["amount"] - mean_val) / std_val).round(2)
            # Flag spends greater than 1.5 standard deviations from your average
            df["is_anomaly"] = df["z_score"] > 1.5

    return df


def transpile_to_file(input_file: str = "input.txt", output_file: str = "generated_extractor.py"):
    """Reads a query file and generates standalone Python code."""
    with open(input_file, "r", encoding="utf-8") as f:
        query_text = f.read().strip()

    blueprint = parse_query(query_text)
    code = generate_python_code(blueprint)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(code)

    print(f"Transpiled '{input_file}' -> '{output_file}' successfully!")


if __name__ == "__main__":
    print("=== Querying Real Aggregated Bank Data (SBI + IOB) ===\n")
    
    # 1. Load real merged bank JSON
    with open("real_aa_data.json", "r", encoding="utf-8") as f:
        real_data = json.load(f)

    # 2. Query actual DEBIT expenses across both banks
    real_query = "GET merchant, amount, bank, txnTimestamp FROM transactions WHERE type = 'DEBIT'"
    print(f"Executing Query: \"{real_query}\"\n")

    # 3. Run query in-memory
    df = query_aa(real_query, real_data)

    print(f"--- Extracted {len(df)} Expense Transactions (Showing First 10) ---")
    print(df.head(10).to_string(index=False))

    print("\n--- 🚨 Anomaly Detection: Outlier Spends ---")
    if "is_anomaly" in df.columns:
        anomalies = df[df["is_anomaly"] == True]
        if not anomalies.empty:
            print(f"Detected {len(anomalies)} spending spikes across your accounts:")
            print(anomalies[["merchant", "amount", "bank", "z_score", "txnTimestamp"]].to_string(index=False))
        else:
            print("No unusual spending spikes found. Your spending is very consistent!")