import re

def natural_language_to_query(user_text: str) -> str:
    """
    Translates plain English sentences into our AA Transpiler Query.
    Examples:
      - "Show all spends above 500 in SBI"
      - "Show IOB debits greater than 100"
      - "Show credits"
    """
    text = user_text.lower().strip()
    
    # 1. Determine Type (Debit vs Credit)
    if any(k in text for k in ["credit", "salary", "deposit", "received", "income"]):
        tx_type = "CREDIT"
    else:
        tx_type = "DEBIT"  # default to expenses

    filters = [f"type = '{tx_type}'"]

    # 2. Determine Bank (SBI vs IOB)
    if "sbi" in text:
        filters.append("bank = 'SBI'")
    elif "iob" in text:
        filters.append("bank = 'IOB'")

    # 3. Determine Amount Condition
    # Match patterns like: "above 500", "over 1000", "> 250", "more than 300"
    gt_match = re.search(r"(?:above|over|greater than|more than|>|>=)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)", text)
    lt_match = re.search(r"(?:below|under|less than|<|<=)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)", text)

    if gt_match:
        filters.append(f"amount > {gt_match.group(1)}")
    elif lt_match:
        filters.append(f"amount < {lt_match.group(1)}")

    where_clause = " AND ".join(filters)
    return f"GET merchant, amount, bank, txnTimestamp FROM transactions WHERE {where_clause}"


if __name__ == "__main__":
    # Quick test
    samples = [
        "Show my debits above 200 in SBI",
        "Show all IOB spends over 50",
        "Show received credits"
    ]
    for s in samples:
        print(f"English: '{s}'")
        print(f"Transpiled Query: {natural_language_to_query(s)}\n")