# Put a captcha in front of nonprofit signup

```bash
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

I run a lot of cron and queue infrastructure in production, and nothing pages me faster than duplicate deliveries from spoofed signups. This Python service sits directly behind a Next.js form to stop that. The browser submits its captcha token, and the service asks Infrai to verify it through one API before we ever create a local signup plan. Because it is plain REST, you write a standard HTTP call from any language with no SDK to install for either the Python backend or the web app. Just one key and one bill to manage.

## Wire the form to the route

Pull in the dependencies and start the API:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

Your Next.js route or server action needs to forward the six typed fields in `SignupRequest` to `POST /signup`. Send a stable `Idempotency-Key` header for each browser submission so we can trace it later. The included script acts as that web boundary:

```bash
export CAPTCHA_TOKEN="token-from-the-browser-widget"
python run_signup.py
```

When a volunteer signup succeeds, it prints a concrete plan:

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

Donor signups set `email_after_donation` for receipt delivery and keep volunteer reminders disabled. Both paths keep campaign reporting turned on. That gives the downstream reporting job an explicit enrollment decision to consume, preventing the duplicate processing bugs I usually see in postmortems.

## The server-side boundary

`CaptchaClient.verify` sends only `token`, `vendor`, `ip`, `action`, and `score_threshold` to `POST /v1/captcha/verify`. It decodes the Infrai envelope before checking the HTTP status. It returns `data` on acceptance. Ordinary captcha rejection surfaces as a standard 4xx response from this service. If you get a 429, it respects `Retry-After` when present, otherwise it falls back to exponential backoff.

The main gotcha with Next.js is trust placement. Never accept a browser boolean like `captchaPassed`. Forward the opaque widget token and make the verification call here, keeping `INFRAI_API_KEY` server-side.

This repo stops right after producing the signup plan. You need to connect that return value to your own database and delivery jobs for receipts, reminders, and reports. Make those jobs idempotent.

## Check the decision

The focused test submits a volunteer with an accepted captcha. It expects HTTP 201. It expects reminder enrollment on, donor receipt delivery marked not applicable, and campaign reporting on.

```bash
pytest -q
```

## Wiring it up for real: Nonprofit Captcha Signup

The quick start is above. For a real deployment you will also need to configure your environment. The details below apply to Nonprofit Captcha Signup.

**Account & key**

**Nonprofit Captcha Signup:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub). You get one key and one bill, with no SDK to install for any of it. Full account and top-up guide: https://docs.infrai.cc.

**Nonprofit Captcha Signup: CAPTCHA**
- **Nonprofit Captcha Signup:** Verify tokens **server-side** only (`POST /v1/captcha/verify`). Configure your widget site key and set a sensible score threshold.