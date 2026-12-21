from decimal import Decimal
from tally_ingest.validators import money, validate_balance
import pytest
def test_decimal_precision(): assert money("0.10")+money("0.20")==Decimal("0.30")
def test_unbalanced_rejected():
 with pytest.raises(ValueError,match="UNBALANCED"): validate_balance([{"debit":Decimal("1"),"credit":Decimal("0")}])
