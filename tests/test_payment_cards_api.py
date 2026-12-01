from contextlib import closing
from uuid import uuid4

import pytest

from utilities.backend.backend_base import ApiError, BackendBase
from utilities.config import DUMMYPAY_ANON_KEY, EMAIL, PASSWORD


@pytest.mark.api
@pytest.mark.xfail(
    reason=(
        "Known bug: the payment-card API does not reject a duplicate card "
        "submission. GitHub Issue: "
        "[usereff/Project_-DummyPay#31]"
        "(https://github.com/usereff/Project_-DummyPay/issues/31)"
    ),
    strict=True,
)
def test_add_payment_card_api_rejects_duplicate():
    """Add a card through the API and reject a second submission of it."""
    missing = [
        name
        for name, value in (
            ("DUMMYPAY_ANON_KEY", DUMMYPAY_ANON_KEY),
            ("DUMMYPAY_EMAIL", EMAIL),
            ("DUMMYPAY_PASSWORD", PASSWORD),
        )
        if not value
    ]
    if missing:
        pytest.fail(
            f"Set the required API test variables: {', '.join(missing)}."
        )

    suffix = uuid4().hex[:8].upper().translate(
        str.maketrans("0123456789", "ABCDEFGHIJ")
    )
    cardholder = f"API TEST {suffix}"
    card = {
        "cardholderName": cardholder,
        "cardNumber": "4111 1111 1111 1111",
        "expiry": "03/30",
        "cvv": "737",
    }
    card_query = {
        "select": (
            "id,cardholder_name,card_brand,last_four_digits,"
            "expiration_month,expiration_year"
        ),
        "cardholder_name": f"eq.{cardholder}",
    }

    with closing(BackendBase()) as api:
        api.sign_in(EMAIL, PASSWORD)
        assert api.select("payment_cards", **card_query) == [], (
            "The generated cardholder already has a saved payment card."
        )

        try:
            api.invoke("add-payment-card", **card)

            created_cards = api.select("payment_cards", **card_query)
            assert len(created_cards) == 1, (
                "The API did not create exactly one payment card."
            )
            created_card = created_cards[0]

            with pytest.raises(ApiError):
                api.invoke("add-payment-card", **card)

            cards_after_duplicate = api.select("payment_cards", **card_query)
            assert [row["id"] for row in cards_after_duplicate] == [
                created_card["id"]
            ], "The duplicate submission created an additional payment card."
        finally:
            cards_to_remove = api.select("payment_cards", **card_query)
            for saved_card in cards_to_remove:
                api.delete(
                    "payment_cards",
                    id=f"eq.{saved_card['id']}",
                )
            assert api.select("payment_cards", **card_query) == [], (
                "The API test could not remove its test-created payment card."
            )
