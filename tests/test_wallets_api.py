import pytest

from utilities.backend.backend_base import BackendBase
from utilities.config import DUMMYPAY_ANON_KEY, EMAIL, PASSWORD


@pytest.mark.api
def test_get_wallets_via_api():
    """Read the authenticated user's wallets and verify the response shape."""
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

    api = BackendBase()
    try:
        api.sign_in(EMAIL, PASSWORD)
        wallets = api.get_wallets()

        assert isinstance(wallets, list)
        for wallet in wallets:
            assert set(wallet) == {"id", "currency", "balance_minor"}
            assert isinstance(wallet["id"], str)
            assert isinstance(wallet["currency"], str)
            assert isinstance(wallet["balance_minor"], int)
    finally:
        api.close()
