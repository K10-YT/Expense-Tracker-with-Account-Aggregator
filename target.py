import json

# 1. Load the raw AA JSON
with open("sample_aa.json", "r") as f:
    raw_payload = json.load(f)

# 2. Extract transactions list safely
tx_list = raw_payload.get("Account", {}).get("Transactions", {}).get("Transaction", [])

# 3. Filter and extract fields
results = [
    {
        "amount": tx.get("amount"),
        "narration": tx.get("narration")
    }
    for tx in tx_list
    if tx.get("type") == 'DEBIT'
]

# 4. Print results
if __name__ == "__main__":
    print(f"Total extracted: {len(results)}")
    for item in results:
        print(item)