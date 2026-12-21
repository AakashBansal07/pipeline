from decimal import Decimal, InvalidOperation
from datetime import datetime

def money(value: str) -> Decimal:
    try:
        result = Decimal(value.replace(",", "").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, AttributeError): raise ValueError("BAD_AMOUNT")
    if result == 0: raise ValueError("ZERO_AMOUNT")
    return result

def tally_date(value: str):
    try: return datetime.strptime(value.strip(), "%Y%m%d").date()
    except (ValueError, AttributeError): raise ValueError("BAD_DATE")

def validate_balance(lines):
    debits = sum((x["debit"] for x in lines), Decimal("0"))
    credits = sum((x["credit"] for x in lines), Decimal("0"))
    if debits != credits: raise ValueError("UNBALANCED")
