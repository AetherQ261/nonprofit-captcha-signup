import json
import os

import httpx
from fastapi.testclient import TestClient

os.environ.setdefault("INFRAI_API_KEY", "test-key")

from nonprofit_signup.signup_service import create_app


def captcha_accepts(request: httpx.Request) -> httpx.Response:
    assert request.method == "POST"
    assert request.url.path == "/v1/captcha/verify"
    assert request.headers["Authorization"] == "Bearer test-key"
    assert json.loads(request.read()) == {
        "widget_record_id": "widget-record-42",
        "token": "browser-token",
        "vendor": "turnstile",
        "ip": "testclient",
        "action": "nonprofit_signup",
        "score_threshold": 0.7,
    }
    return httpx.Response(200, json={"ok": True, "data": {"verified": True}, "error": None, "metadata": {}})


def test_volunteer_signup_enables_reminders_without_donor_receipts() -> None:
    app = create_app(api_key="test-key", captcha_transport=httpx.MockTransport(captcha_accepts))

    with TestClient(app) as client:
        response = client.post(
            "/signup",
            headers={"Idempotency-Key": "signup-volunteer-42"},
            json={
                "email": "maya@example.org",
                "name": "Maya Chen",
                "participation": "volunteer",
                "widget_record_id": "widget-record-42",
                "captcha_token": "browser-token",
                "captcha_vendor": "turnstile",
                "campaign": "river-cleanup",
            },
        )

    assert response.status_code == 201
    assert response.json() == {
        "signup_id": "signup-volunteer-42",
        "email": "maya@example.org",
        "participation": "volunteer",
        "receipt_delivery": "not_applicable",
        "volunteer_reminders": True,
        "campaign_reporting": True,
    }
