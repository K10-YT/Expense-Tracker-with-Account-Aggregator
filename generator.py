from typing import Dict, Any
from parser import parse_query

def generate_python_code(blueprint: Dict[str, Any], json_filename: str = "sample_aa.json") -> str:
    fields_indent = " " * 8
    field_lines = []
    has_timestamp = False
    
    for field in blueprint["fields"]:
        if field.lower() == "amount":
            field_lines.append(f'{fields_indent}"{field}": float(tx.get("{field}") or 0.0)')
        else:
            field_lines.append(f'{fields_indent}"{field}": tx.get("{field}")')
        
        if "timestamp" in field.lower() or "date" in field.lower():
            has_timestamp = True

    fields_code = ",\n".join(field_lines)

    # Chain conditions safely
    filters = blueprint.get("filters", [])
    if filters:
        condition_clauses = []
        for cond in filters:
            field = cond["field"]
            op = cond["operator"]
            val = cond["value"]
            if op == "CONTAINS":
                condition_clauses.append(f'({val}.lower() in str(tx.get("{field}") or "").lower())')
            elif cond.get("is_numeric"):
                condition_clauses.append(f'(float(tx.get("{field}") or 0.0) {op} {val})')
            else:
                condition_clauses.append(f'(str(tx.get("{field}") or "") {op} {val})')
        condition_code = "if " + " and ".join(condition_clauses)
    else:
        condition_code = "if True"

    # Datetime conversion code if timestamp exists
    datetime_conversion = ""
    if has_timestamp:
        datetime_conversion = """
# Convert timestamp to pandas datetime
for col in df.columns:
    if "timestamp" in col.lower() or "date" in col.lower():
        df[col] = pd.to_datetime(df[col], errors='coerce')
"""

    # Ordering & Limit code
    order_code = ""
    if blueprint.get("order_by"):
        order_field = blueprint["order_by"]["field"]
        order_asc = (blueprint["order_by"]["direction"] == "ASC")
        order_code = f"\n# Apply ORDER BY\nif '{order_field}' in df.columns:\n    df = df.sort_values(by='{order_field}', ascending={order_asc})\n"

    limit_code = ""
    if blueprint.get("limit") is not None:
        limit_val = blueprint["limit"]
        limit_code = f"\n# Apply LIMIT\ndf = df.head({limit_val})\n"

    # Assemble complete Pandas + Anomaly script
    template = f'''import json
import pandas as pd
import numpy as np

# 1. Load the raw AA JSON safely with utf-8
with open("{json_filename}", "r", encoding="utf-8") as f:
    raw_payload = json.load(f)

# 2. Extract transactions safely
tx_list = raw_payload.get("Account", {{}}).get("Transactions", {{}}).get("Transaction", [])

# 3. Filter and extract fields
records = [
    {{
{fields_code}
    }}
    for tx in tx_list
    {condition_code}
]

# 4. Create Pandas DataFrame
df = pd.DataFrame(records)
{datetime_conversion}
# 5. Expense Anomaly Detection Engine (Z-Score Model)
if not df.empty and "amount" in df.columns:
    mean_val = df["amount"].mean()
    std_val = df["amount"].std(ddof=0)
    std_val = std_val if std_val > 0 else 1.0  # Avoid divide by zero
    
    df["z_score"] = ((df["amount"] - mean_val) / std_val).round(2)
    # Flag expenses greater than 1.5 standard deviations from mean
    df["is_anomaly"] = df["z_score"] > 1.5
{order_code}{limit_code}
if __name__ == "__main__":
    print(f"\\n--- Extracted Transactions ({{len(df)}} records) ---")
    print(df.to_string(index=False))
    
    if "is_anomaly" in df.columns:
        anomalies = df[df["is_anomaly"] == True]
        print(f"\\n[!] ANOMALIES DETECTED: {{len(anomalies)}}")
        if not anomalies.empty:
            print(anomalies[["narration", "amount", "z_score"]].to_string(index=False))
'''
    return template


def transpile(input_file: str = "input.txt", output_file: str = "generated_extractor.py"):
    # Read query with explicit utf-8
    with open(input_file, "r", encoding="utf-8") as f:
        query_text = f.read().strip()

    print(f"--- 1. Input Query ---\n{query_text}\n")
    blueprint = parse_query(query_text)

    generated_code = generate_python_code(blueprint)

    # Save with explicit utf-8
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(generated_code)

    print(f"--- 2. Transpilation Complete ---")
    print(f"Generated Pandas + Anomaly code saved to '{output_file}'.\n")


if __name__ == "__main__":
    transpile()