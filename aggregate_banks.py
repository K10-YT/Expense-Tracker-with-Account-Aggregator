import csv
import json
import re
from datetime import datetime
from typing import List, Dict, Any


def clean_amount(val: str) -> float:
    """Cleans currency strings like '1,500.00', '-', '' into clean floats."""
    if not val or val.strip() in ("-", "", "None"):
        return 0.0
    cleaned = re.sub(r"[^\d.]", "", val.strip())
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def extract_upi_merchant(narration: str) -> str:
    """Attempts to extract the human-readable merchant/person name from a UPI string."""
    cleaned = " ".join(narration.split())
    # Match patterns like UPI/DR/RRN/MERCHANT/BANK or UPI/RRN/DR/MERCHANT/BANK
    parts = cleaned.split("/")
    if len(parts) >= 4:
        for p in parts[2:]:
            p_clean = p.strip()
            # If part is not DR, CR, UPI, or purely digits, it's likely the merchant
            if p_clean.upper() not in ("DR", "CR", "UPI") and not p_clean.isdigit() and len(p_clean) > 2:
                return p_clean
    return cleaned[:35]  # Fallback to first 35 chars


def parse_sbi(filename: str = "sbi_statement.csv") -> List[Dict[str, Any]]:
    transactions = []
    with open(filename, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.reader(f)
        header = None
        for row in reader:
            if not row or not any(row):
                continue
            # Look for header
            if not header and "Date" in row[0] and "Details" in row[1]:
                header = [col.strip() for col in row]
                continue
            
            if header and len(row) >= 5:
                date_str = row[0].strip()
                details = " ".join(row[1].split())
                debit = clean_amount(row[3])
                credit = clean_amount(row[4])

                # Parse date (DD/MM/YYYY)
                try:
                    iso_date = datetime.strptime(date_str, "%d/%m/%Y").strftime("%Y-%m-%d")
                except Exception:
                    iso_date = date_str

                if debit > 0:
                    tx_type = "DEBIT"
                    amt = debit
                elif credit > 0:
                    tx_type = "CREDIT"
                    amt = credit
                else:
                    continue

                transactions.append({
                    "txnId": f"SBI_{len(transactions)+1:03d}",
                    "amount": amt,
                    "narration": details,
                    "merchant": extract_upi_merchant(details),
                    "type": tx_type,
                    "bank": "SBI",
                    "mode": "UPI" if "UPI" in details else "TRANSFER",
                    "txnTimestamp": f"{iso_date}T00:00:00Z"
                })
    return transactions


def parse_iob(filename: str = "iob_statement.csv") -> List[Dict[str, Any]]:
    transactions = []
    with open(filename, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.reader(f)
        data_started = False
        for row in reader:
            if not row or not any(row):
                continue

            # Detect data rows (Dates like '27-Oct-26' or '26-Oct-26')
            date_match = re.match(r"^(\d{2}-[a-zA-Z]{3}-\d{2})", row[0].strip())
            if date_match:
                raw_date = date_match.group(1)
                try:
                    iso_date = datetime.strptime(raw_date, "%d-%b-%y").strftime("%Y-%m-%d")
                except Exception:
                    iso_date = raw_date

                particulars = " ".join(row[1].split()) if len(row) > 1 else ""
                
                # IOB has Debit in col 6 and Credit in col 7
                debit = clean_amount(row[6]) if len(row) > 6 else 0.0
                credit = clean_amount(row[7]) if len(row) > 7 else 0.0

                if debit > 0:
                    tx_type = "DEBIT"
                    amt = debit
                elif credit > 0:
                    tx_type = "CREDIT"
                    amt = credit
                else:
                    continue

                transactions.append({
                    "txnId": f"IOB_{len(transactions)+1:03d}",
                    "amount": amt,
                    "narration": particulars,
                    "merchant": extract_upi_merchant(particulars),
                    "type": tx_type,
                    "bank": "IOB",
                    "mode": "UPI" if "UPI" in particulars else "TRANSFER",
                    "txnTimestamp": f"{iso_date}T00:00:00Z"
                })
    return transactions


def main():
    print("=== Aggregating Bank Accounts ===")
    sbi_tx = parse_sbi()
    print(f"Loaded {len(sbi_tx)} transactions from SBI.")

    iob_tx = parse_iob()
    print(f"Loaded {len(iob_tx)} transactions from IOB.")

    all_tx = sbi_tx + iob_tx
    # Sort all transactions chronologically
    all_tx.sort(key=lambda x: x["txnTimestamp"], reverse=True)

    # Wrap into the standard Account Aggregator schema
    unified_aa_payload = {
        "Account": {
            "type": "deposit",
            "version": "1.0",
            "Transactions": {
                "Transaction": all_tx
            }
        }
    }

    output_filename = "real_aa_data.json"
    with open(output_filename, "w", encoding="utf-8") as f:
        json.dump(unified_aa_payload, f, indent=2)

    print(f"\n[SUCCESS] Successfully merged {len(all_tx)} transactions into '{output_filename}'!")


if __name__ == "__main__":
    main()