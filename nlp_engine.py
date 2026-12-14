import re

def natural_language_to_query(user_text: str) -> str:
    """
    Translates plain English sentences into our AA Transpiler Query.
    Examples:
      - "Show all spends above 500 in SBI"
      - "Show IOB debits greater than 100"
      - "Show education fees top 10"
      - "Show food spends in SBI"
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

    # 3. Determine Category Condition
    if any(k in text for k in ["saveetha dental", "saveetha denta", "dental", "food", "dining", "drinks", "drink", "restaurant", "tea", "chai", "coffee", "lunch", "dinner", "cafe", "canteen"]):
        filters.append("category CONTAINS 'Food'")
    elif any(k in text for k in ["education", "college", "fees", "school", "tuition", "saveetha"]):
        filters.append("category CONTAINS 'Education'")
    elif any(k in text for k in ["transit", "travel", "uber", "ola", "fuel", "petrol", "trip"]):
        filters.append("category CONTAINS 'Transit'")
    elif any(k in text for k in ["shopping", "retail", "amazon", "flipkart", "clothes", "store"]):
        filters.append("category CONTAINS 'Shopping'")
    elif any(k in text for k in ["health", "medical", "hospital", "pharmacy", "clinic"]):
        filters.append("category CONTAINS 'Health'")
    elif any(k in text for k in ["self transfer", "internal transfer", "own account"]):
        filters.append("category CONTAINS 'Internal'")

    # 4. Determine Amount Condition
    gt_match = re.search(r"(?:above|over|greater than|more than|>|>=)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)", text)
    lt_match = re.search(r"(?:below|under|less than|<|<=)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)", text)

    if gt_match:
        filters.append(f"amount > {gt_match.group(1)}")
    elif lt_match:
        filters.append(f"amount < {lt_match.group(1)}")

    # 5. Order & Limit clauses
    suffix_clauses = []
    if any(k in text for k in ["highest", "largest", "peak", "desc", "biggest", "top"]):
        if "ORDER BY" not in " ".join(suffix_clauses):
            suffix_clauses.append("ORDER BY amount DESC")
    elif any(k in text for k in ["lowest", "smallest", "asc"]):
        if "ORDER BY" not in " ".join(suffix_clauses):
            suffix_clauses.append("ORDER BY amount ASC")

    limit_match = re.search(r"(?:limit|top)\s*(\d+)", text)
    if limit_match:
        suffix_clauses.append(f"LIMIT {limit_match.group(1)}")

    where_clause = " AND ".join(filters)
    base_query = f"GET merchant, amount, category, bank, txnTimestamp FROM transactions WHERE {where_clause}"
    if suffix_clauses:
        base_query += " " + " ".join(suffix_clauses)
    return base_query


if __name__ == "__main__":
    samples = [
        "Show my debits above 200 in SBI",
        "Show food spends in IOB",
        "Show top 5 education fees",
        "Show received credits"
    ]
    for s in samples:
        print(f"English: '{s}' -> {natural_language_to_query(s)}")