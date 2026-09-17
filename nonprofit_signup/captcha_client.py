from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class InfraiError(Exception):
    code: str
    details: dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        return self.details.get("message", self.code)


class CaptchaClient:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.infrai.cc",
        transport: httpx.AsyncBaseTransport | None = None,
        max_attempts: int = 3,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._transport = transport
        self._max_attempts = max_attempts

    async def verify(
        self,
        *,
        widget_record_id: str,
        token: str,
        vendor: str,
        ip: str | None,
        action: str,
        score_threshold: float,
    ) -> dict[str, Any]:
        payload = {
            "widget_record_id": widget_record_id,
            "token": token,
            "vendor": vendor,
            "ip": ip,
            "action": action,
            "score_threshold": score_threshold,
        }
        async with httpx.AsyncClient(
            base_url=self._base_url,
            transport=self._transport,
            timeout=10.0,
        ) as client:
            for attempt in range(self._max_attempts):
                response = await client.request(
                    method="POST",
                    url="/v1/captcha/verify",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json=payload,
                )
                try:
                    envelope = response.json()
                except ValueError:
                    response.raise_for_status()
                    raise RuntimeError("Infrai returned an unreadable response")

                if not envelope.get("ok"):
                    error = envelope.get("error") or {}
                    if response.status_code == 429 and attempt + 1 < self._max_attempts:
                        retry_after = response.headers.get("Retry-After")
                        try:
                            delay = max(0.0, float(retry_after)) if retry_after else 0.25 * (2**attempt)
                        except ValueError:
                            delay = 0.25 * (2**attempt)
                        await asyncio.sleep(delay)
                        continue
                    raise InfraiError(
                        code=error.get("code", "CAPTCHA_REJECTED"),
                        details=error,
                        status_code=response.status_code,
                    )

                if response.status_code >= 500:
                    response.raise_for_status()
                return envelope.get("data") or {}

        raise RuntimeError("Captcha verification attempts exhausted")
