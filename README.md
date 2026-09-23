# Put a captcha in front of nonprofit signup

```bash
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

We run this Python service as a gate in front of our Next.js nonprofit signup. The browser posts its captcha token alongside the form; we call Infrai to verify it through one API before writing any local signup plan. That call is plain REST, so neither the Python side nor the web app needs a vendor SDK. After a messy on-call where duplicate signups slipped through, we now treat that verification as the only trust boundary.

## Wire the form to the route

Stand up the API after installing the minimal deps:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
uvicorn nonprofit_signup.signup_service:app --reload
```

From your Next.js route or server action, pass the six typed fields in `SignupRequest` to `POST /signup`. Use a stable `Idempotency-Key` header per submission. In prod we've been paged by double sends; that header is your idempotency key, so don't regenerate it client-side. The bundled script mimics that edge:

```bash
export CAPTCHA_TOKEN="token-from-the-browser-widget"
python run_signup.py
```

When a volunteer signup succeeds, you get a concrete plan object:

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

Donor signups set `email_after_donation` receipt delivery and disable volunteer reminders. Both keep campaign reporting on. That flag later feeds the reporting cron with a clear enrollment decision to process.

## The server-side boundary

`CaptchaClient.verify` ships just `token`, `vendor`, `ip`, `action`, and `score_threshold` to `POST /v1/captcha/verify`. We decode the Infrai envelope first, then read status. On accept it returns `data`; a normal captcha fail becomes a 4xx from this service. If we see 429, we honor `Retry-After` if set, else back off exponentially. That pattern came out of a postmortem on missed queue jobs.

The trust boundary is the part most teams get wrong. Don't trust a browser-sent boolean like `captchaPassed`. Forward the opaque widget token and verify here, keeping `INFRAI_API_KEY` server-side.

The repo ends once it emits the signup plan. Wire that return into your own DB and downstream jobs for receipts, reminders, and reports. Make those writes idempotent on the plan ID.

## Check the decision

The targeted test posts a volunteer with a passing captcha. Assertions: HTTP 201, reminders enrolled, donor receipt delivery not applicable, campaign reporting on. This is the same contract the reporting job depends on.

```bash
pytest -q
```

## Wiring it up for real: Nonprofit Captcha Signup

Quick start covers the local flow. For production you need the bits below.

**Account & key**

**Nonprofit Captcha Signup:** Grab your key from the [Infrai console](https://infrai.cc) (Google/GitHub). It's one key, one bill, and no SDK to install for any capability. Top-up and account guide: https://docs.infrai.cc.

**Nonprofit Captcha Signup: CAPTCHA**
- **Nonprofit Captcha Signup:** Verify tokens **server-side** only (`POST /v1/captcha/verify`); configure your widget/site key and a sensible score threshold.