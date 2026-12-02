from datetime import datetime, timezone

from atlas.eligibility.extras import deadline, salary


def test_deadlines():
    assert deadline("Applications close on 15 January 2027.")[0] == datetime(2027, 1, 15, tzinfo=timezone.utc)
    assert deadline("Apply by March 3, 2027")[0] == datetime(2027, 3, 3, tzinfo=timezone.utc)
    assert deadline("Closing date: 05/02/2027", "GB")[0] == datetime(2027, 2, 5, tzinfo=timezone.utc)
    assert deadline("Closing date: 05/02/2027", "US")[0] == datetime(2027, 5, 2, tzinfo=timezone.utc)
    assert deadline("We review applications on a rolling basis.")[0] is None

def test_salary():
    assert salary("salary range of $55,000 to $60,000") == (55000, 60000, "USD")
    assert salary("£30,000 - £35,000 per annum", "GB") == (30000, 35000, "GBP")
    assert salary("$95k-$120k", "CA") == (95000, 120000, "CAD")
    assert salary("$25 - $30 per hour")[0] is None
