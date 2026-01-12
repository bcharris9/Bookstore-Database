from utils import emailer


def test_send_receipt_email_stub():
    """Stubbed emailer should report success and no error."""
    success, error = emailer.send_receipt_email(
        to_email="user@test",
        username="User",
        order_id=123,
        items=[{"book_title": "Test Book", "quantity": 1, "price": 9.99, "is_rental": False}],
        total_amount=9.99,
    )
    assert success is True
    assert error is None
