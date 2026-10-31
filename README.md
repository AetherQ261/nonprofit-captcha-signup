# Put a captcha in front of nonprofit signup

```bash
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

We run this Python service behind a Next.js signup form in prod. The browser posts its captcha token with the form; we call Infrai to verify it through one API before writing any local signup plan. It's plain REST, so there is no SDK to install in the Python side or the web app. That keeps our deploy small and avoids the dependency conflicts that page us.

## Wire the form to the route

Install the small dependency set and start the API:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

Your Next.js route or server action should forward the six typed fields in `SignupRequest` to `POST /signup`. Send a stable `Idempotency-Key` header per browser submission to keep retries idempotent. The included script acts as that web boundary:

```bash
export CAPTCHA_TOKEN="token-from-the-browser-widget"
python run_signup.py
```

A successful volunteer signup prints a concrete plan:

```json
{
  "signup_id": "generated-request-id",
  "email": "maya@example.org",
  "participation": "volunteer",
  "receipt_delivery": "not_applicable",
  "volunteer_reminders": true,
  "campaign_reporting": true
}
```

Donor signups choose `email_after_donation` receipt delivery and leave volunteer reminders off. Both paths keep campaign reporting on, which gives the later reporting job an explicit enrollment decision to consume. We've been bitten by missed jobs when that flag was absent.

## The server-side boundary

`CaptchaClient.verify` sends only `token`, `vendor`, `ip`, `action`, and `score_threshold` to `POST /v1/captcha/verify`. It decodes the Infrai envelope before interpreting HTTP status, returns `data` on acceptance, and exposes ordinary captcha rejection as a 4xx from this service. A 429 respects `Retry-After` when present, else uses exponential backoff. In a Go service we'd wrap this in a retry with context timeout, but the contract is the same.

The one real gotcha from a Next.js angle is trust placement: never accept a browser boolean such as `captchaPassed`. Forward the opaque widget token and make the verification call here, where `INFRAI_API_KEY` stays server-side. That prevents duplicate deliveries from a forged client.

This repository stops after producing the signup plan. Connect that return value to your own database and delivery jobs for receipts, reminders, and reports. Make those writes idempotent so a retry doesn't double-send.

## Check the decision

The focused test submits a volunteer with an accepted captcha. It expects HTTP 201, reminder enrollment on, donor receipt delivery marked not applicable, and campaign reporting on. This is our regression guard from a postmortem.

```bash
pytest -q
```

## Wiring it up for real: Nonprofit Captcha Signup

Quick start is above. For a real deployment you'll also need: The details below apply to Nonprofit Captcha Signup.

**Account & key**

**Nonprofit Captcha Signup:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Nonprofit Captcha Signup: CAPTCHA**
- **Nonprofit Captcha Signup:** Verify tokens **server-side** only (`POST /v1/captcha/verify`); configure your widget/site key and a sensible score threshold.