from fastapi.testclient import TestClient

from backend.app import app


def _login(client):
    response = client.post(
        "/portal/login",
        data={"email": "operatore@vivergia.local", "password": "demo-operatore"},
        follow_redirects=False,
    )
    assert response.status_code == 303


def test_identity_providers_and_ai_label_are_explicit():
    with TestClient(app) as client:
        response = client.get("/portal/auth/providers")
        assert response.status_code == 200
        body = response.json()
        codes = {item["code"] for item in body["providers"]}
        assert {"password", "webauthn_fido2", "it_wallet_openid4vp", "spid_cie_delega"} <= codes
        assert body["ai_label"] == "Preparato da AI · DA VALIDARE · supervisione umana"


def test_passkey_registration_options_require_session_and_have_platform_authenticator():
    with TestClient(app) as client:
        assert client.post("/portal/auth/passkey/register/options").status_code == 401
        _login(client)
        response = client.post("/portal/auth/passkey/register/options")
        assert response.status_code == 200
        body = response.json()
        assert body["challenge_id"]
        assert body["options"]["rp"]["id"] == "localhost"
        assert body["options"]["authenticatorSelection"]["authenticatorAttachment"] == "platform"
        assert body["options"]["authenticatorSelection"]["userVerification"] == "required"


def test_passkey_login_challenge_rejects_malformed_or_replayed_credential():
    with TestClient(app) as client:
        response = client.post(
            "/portal/auth/passkey/login/options",
            data={"email": "operatore@vivergia.local"},
        )
        assert response.status_code == 200
        challenge_id = response.json()["challenge_id"]
        bad = client.post(
            "/portal/auth/passkey/login/verify",
            json={"challenge_id": challenge_id, "credential": {"id": "unknown"}},
        )
        assert bad.status_code == 401
        expired_or_unknown = client.post(
            "/portal/auth/passkey/login/verify",
            json={"challenge_id": challenge_id, "credential": {"id": "unknown"}},
        )
        assert expired_or_unknown.status_code == 401


def test_portal_login_page_discloses_passkey_and_ai_oversight():
    with TestClient(app) as client:
        response = client.get("/portal/login")
        assert response.status_code == 200
        assert "passkey / Face ID" in response.text
        assert "Preparato da AI" in response.text
        assert "DA VALIDARE" in response.text
