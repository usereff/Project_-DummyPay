import utilities.backend.backend_base as backend_base
from utilities.backend.backend_base import BackendBase


class FakeResponse:
    content = b"{}"
    ok = True

    def __init__(self, email):
        self.email = email

    def json(self):
        return {
            "access_token": f"token-{self.email}",
            "expires_in": 3600,
            "user": {"id": f"user-{self.email}"},
        }


class FakeSession:
    def __init__(self, requests_made):
        self.headers = {}
        self.requests_made = requests_made

    def post(self, url, **kwargs):
        assert url.endswith("/auth/v1/token")
        email = kwargs["json"]["email"]
        self.requests_made.append(email)
        return FakeResponse(email)

    def close(self):
        pass


def test_sign_in_reuses_cached_token_across_clients(monkeypatch):
    requests_made = []
    sessions = []
    monkeypatch.setattr(backend_base, "DUMMYPAY_ANON_KEY", "test-key")
    monkeypatch.setattr(BackendBase, "_token_cache", {})

    def create_session():
        session = FakeSession(requests_made)
        sessions.append(session)
        return session

    monkeypatch.setattr(backend_base.requests, "Session", create_session)

    first_client = BackendBase()
    second_client = BackendBase()
    other_user_client = BackendBase()
    try:
        first_result = first_client.sign_in("user@example.com", "password")
        second_result = second_client.sign_in("user@example.com", "password")
        other_user_client.sign_in("other@example.com", "password")

        assert requests_made == ["user@example.com", "other@example.com"]
        assert first_result == second_result
        assert sessions[0].headers["Authorization"] == (
            "Bearer token-user@example.com"
        )
        assert sessions[1].headers["Authorization"] == (
            "Bearer token-user@example.com"
        )
        assert sessions[2].headers["Authorization"] == (
            "Bearer token-other@example.com"
        )
    finally:
        first_client.close()
        second_client.close()
        other_user_client.close()


def test_sign_in_fetches_new_token_after_cache_expiration(monkeypatch):
    requests_made = []
    now = [100]
    monkeypatch.setattr(backend_base, "DUMMYPAY_ANON_KEY", "test-key")
    monkeypatch.setattr(BackendBase, "_token_cache", {})
    monkeypatch.setattr(backend_base, "monotonic", lambda: now[0])
    monkeypatch.setattr(
        backend_base.requests,
        "Session",
        lambda: FakeSession(requests_made),
    )

    first_client = BackendBase()
    second_client = BackendBase()
    try:
        first_client.sign_in("user@example.com", "password")
        now[0] += 3600
        second_client.sign_in("user@example.com", "password")

        assert requests_made == ["user@example.com", "user@example.com"]
    finally:
        first_client.close()
        second_client.close()



