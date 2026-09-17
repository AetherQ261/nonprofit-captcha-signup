import json
import os
import uuid

import httpx


def main() -> None:
    signup_id = str(uuid.uuid4())
    response = httpx.request(
        method="POST",
        url=os.environ.get("SIGNUP_URL", "http://127.0.0.1:8000/signup"),
        headers={"Idempotency-Key": signup_id},
        json={
            "email": "maya@example.org",
            "name": "Maya Chen",
            "participation": "volunteer",
            "widget_record_id": os.environ["WIDGET_RECORD_ID"],
            "captcha_token": os.environ["CAPTCHA_TOKEN"],
            "captcha_vendor": os.environ.get("CAPTCHA_VENDOR", "turnstile"),
            "campaign": "river-cleanup",
        },
        timeout=10.0,
    )
    response.raise_for_status()
    print(json.dumps(response.json(), indent=2))


if __name__ == "__main__":
    main()
