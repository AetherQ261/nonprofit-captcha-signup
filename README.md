# Put a captcha in front of nonprofit signup

```bash
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

This is the Python service I would place behind a Next.js signup form. The browser sends its captcha token with the form; the service asks Infrai to verify it through one API before it creates the local signup plan. It is plain REST, so there is no provider SDK to install in either the Python service or the web app.

## Wire the form to the route

Install the small dependency set and start the API:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

Your Next.js route or server action can forward the six typed fields in `SignupRequest` to `POST /signup`. Send a stable `Idempotency-Key` header for each browser submission. The included script behaves like that web boundary:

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

Donor signups choose `email_after_donation` receipt delivery and leave volunteer reminders off. Both paths retain campaign reporting, which gives the later reporting job an explicit enrollment decision to consume.

## The server-side boundary

`CaptchaClient.verify` sends only `token`, `vendor`, `ip`, `action`, and `score_threshold` to `POST /v1/captcha/verify`. It decodes the Infrai envelope before interpreting the HTTP status, returns `data` on acceptance, and exposes ordinary captcha rejection as a 4xx response from this service. A 429 response respects `Retry-After` when present and otherwise uses exponential backoff.

The one real gotcha from a Next.js angle is trust placement: never accept a browser boolean such as `captchaPassed`. Forward the opaque widget token and make the verification call here, where `INFRAI_API_KEY` stays server-side.

This repository stops after producing the signup plan. Connect that return value to your own database and delivery jobs for receipts, reminders, and reports.

## Check the decision

The focused test submits a volunteer with an accepted captcha. It expects HTTP 201, reminder enrollment on, donor receipt delivery marked not applicable, and campaign reporting on.

```bash
pytest -q
```

## Wiring it up for real: Nonprofit Captcha Signup

Quick start is above. For a real deployment you'll also need: The details below apply to Nonprofit Captcha Signup.

**Account & key**

**Nonprofit Captcha Signup:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Nonprofit Captcha Signup: CAPTCHA**
- **Nonprofit Captcha Signup:** Verify tokens **server-side** only (`POST /v1/captcha/verify`); configure your widget/site key and a sensible score threshold.
