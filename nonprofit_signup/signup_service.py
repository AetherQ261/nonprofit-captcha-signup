from __future__ import annotations

import os
from enum import Enum
from typing import Annotated, Literal

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field

from .captcha_client import CaptchaClient, InfraiError


class Participation(str, Enum):
    DONOR = "donor"
    VOLUNTEER = "volunteer"


class SignupRequest(BaseModel):
    email: EmailStr
    name: Annotated[str, Field(min_length=1, max_length=100)]
    participation: Participation
    widget_record_id: Annotated[str, Field(min_length=1)]
    captcha_token: Annotated[str, Field(min_length=1)]
    captcha_vendor: Annotated[str, Field(min_length=1)]
    campaign: Annotated[str, Field(min_length=1, max_length=80)]


class SignupPlan(BaseModel):
    signup_id: str
    email: EmailStr
    participation: Participation
    receipt_delivery: Literal["email_after_donation", "not_applicable"]
    volunteer_reminders: bool
    campaign_reporting: bool


def build_signup_plan(body: SignupRequest, signup_id: str) -> SignupPlan:
    is_donor = body.participation is Participation.DONOR
    return SignupPlan(
        signup_id=signup_id,
        email=body.email,
        participation=body.participation,
        receipt_delivery="email_after_donation" if is_donor else "not_applicable",
        volunteer_reminders=not is_donor,
        campaign_reporting=True,
    )


def create_app(
    *,
    api_key: str | None = None,
    captcha_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    resolved_key = api_key or os.environ.get("INFRAI_API_KEY")
    if not resolved_key:
        raise RuntimeError("Set INFRAI_API_KEY before starting the service")

    app = FastAPI(title="Nonprofit signup gate")
    captcha = CaptchaClient(resolved_key, transport=captcha_transport)

    @app.post("/signup", response_model=SignupPlan, status_code=status.HTTP_201_CREATED)
    async def signup(
        body: SignupRequest,
        request: Request,
        idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1)],
    ) -> SignupPlan:
        try:
            await captcha.verify(
                widget_record_id=body.widget_record_id,
                token=body.captcha_token,
                vendor=body.captcha_vendor,
                ip=request.client.host if request.client else None,
                action="nonprofit_signup",
                score_threshold=0.7,
            )
        except InfraiError as exc:
            client_status = exc.status_code if 400 <= exc.status_code < 500 else 502
            raise HTTPException(
                status_code=client_status,
                detail={"code": exc.code, "message": str(exc)},
            ) from exc
        return build_signup_plan(body, idempotency_key)

    return app


app = create_app()
