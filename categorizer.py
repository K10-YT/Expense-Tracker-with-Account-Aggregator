import re
import pandas as pd

CATEGORY_RULES = [
    ("Internal Transfer", [r"\bself\b", r"\btransfer\b"]),
    ("Food & Dining", [
        r"saveetha\s*denta", r"save\s*ethade", r"denta", r"dental",
        r"tea", r"chai", r"coffee", r"hotel", r"restaurant", r"bakes", r"bakery",
        r"swiggy", r"zomato", r"cafe", r"mess", r"foods", r"canteen", r"amudha",
        r"shakthi", r"juice", r"sweets", r"hot\b", r"sav\s*eetha\.e"
    ]),
    ("Education & Fees", [
        r"saveetha", r"college", r"university", r"school", r"fees", r"exam",
        r"tuition", r"academy", r"campus"
    ]),
    ("Transit & Travel", [
        r"uber", r"ola", r"rapido", r"irctc", r"railway", r"petrol", r"fuel",
        r"toll", r"transport", r"travel"
    ]),
    ("Shopping & Retail", [
        r"amazon", r"flipkart", r"croma", r"mart", r"store", r"supermarket",
        r"cloth", r"dress", r"fashion", r"malar"
    ]),
    ("Health & Medical", [
        r"pharmacy", r"medical", r"hospital", r"clinic", r"apollo",
        r"lab", r"health"
    ]),
]

def assign_category(row) -> str:
    # 1. Check if already flagged as a self-transfer
    if row.get("is_self_transfer", False):
        return "Internal Transfer"

    text = f"{row.get('merchant', '')} {row.get('narration', '')}".lower()

    # 2. Match regex patterns
    for category, patterns in CATEGORY_RULES:
        for pat in patterns:
            if re.search(pat, text):
                return category

    # 3. Default fallback
    return "Personal & Others"


def categorize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Adds a clean 'category' column to the DataFrame."""
    if df.empty:
        return df

    df = df.copy()
    df["category"] = df.apply(assign_category, axis=1)
    return df
