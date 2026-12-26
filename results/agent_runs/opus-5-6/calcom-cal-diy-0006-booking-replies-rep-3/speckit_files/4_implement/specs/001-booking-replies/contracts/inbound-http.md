# Contract: Inbound HTTP

Base path: `/api/inbound-email`. Method: `POST`. Runtime: Node.js. Refusals have an empty body and are logged only as a counter with provider and reason, never with content.

## Routes

| Route | Content type | Credential | Raw message | Envelope recipients |
|---|---|---|---|---|
| `/postmark` | `application/json` | Basic, password `INBOUND_EMAIL_SECRET` | `RawEmail` | `OriginalRecipient` |
| `/sendgrid` | `multipart/form-data` | Basic, password `INBOUND_EMAIL_SECRET` | `email` | `envelope.to` |
| `/mailgun/mime` | form (urlencoded or multipart) | `timestamp`, `token`, `signature` | `body-mime` | `recipient` |
| `/raw` | `message/rfc822` | `Authorization: Bearer …` | body | headers below |

The Basic user name is ignored. For all routes, recipients also include `To`, `Cc`, `Delivered-To`, `X-Original-To` and `Envelope-To` from the message.

## Order of checks

1. `INBOUND_EMAIL_DOMAIN` unset → `404`.
2. Credential not configured, missing or wrong → `401`. For Mailgun this follows step 3, because the signature is in the body.
3. Body over `INBOUND_EMAIL_MAX_BYTES` (default 25 MB) → `413`. Checked against `Content-Length` and while reading.
4. Mailgun timestamp older than 12 hours, or token seen with other content → `406`.
5. Raw message missing → `503`, log status `MISCONFIGURED`.
6. Parse, mask, store log, content and task in one transaction → `200`. A repeat of a stored email → `200`, nothing new stored.
7. Database unavailable → `503`.

A message that cannot be parsed is stored as `FAILED` and answered `200`, since retrying cannot help.

| Status | Provider behaviour relied on |
|---|---|
| `200` | Done |
| `401`, `503` | Postmark and Mailgun retry, so a wrong secret or setting can be corrected without loss |
| `406` | Mailgun stops |

The routes accept mail for every option with a credential, whatever `INBOUND_EMAIL_PROVIDER` says (FR-049). That variable only selects which instructions the admin page shows first.

## Environment

| Variable | Required | Purpose |
|---|---|---|
| `INBOUND_EMAIL_DOMAIN` | to enable | Domain of reply addresses |
| `INBOUND_EMAIL_PROVIDER` | recommended | `postmark`, `mailgun`, `sendgrid`, `raw` |
| `INBOUND_EMAIL_SECRET` | Postmark, SendGrid | Basic password |
| `MAILGUN_WEBHOOK_SIGNING_KEY` | Mailgun | Signature key |
| `INBOUND_EMAIL_RAW_SECRET` | own server | Bearer secret |
| `INBOUND_EMAIL_RAW_SECRET_PREVIOUS` | no | Old secret during a change |
| `INBOUND_EMAIL_MAX_BYTES` | no | Size limit |

Secrets shorter than 32 characters are treated as not configured and flagged on the admin page. This does not apply to Mailgun's key, which Mailgun issues. All variables go in `.env.example` and `turbo.json`.

## Mail-server script

`scripts/inbound-email/cal-inbound-pipe.sh`, for Postfix `pipe` or any server that pipes a message to a command.

- Reads the message on standard input and takes no recipient argument. Postfix uses `flags=DRO`, which writes the envelope recipient into the message headers.
- Reads the URL and secret from a file. It refuses to run if group or others can read the file.
- Passes the secret to `curl` through a private temporary header file, never as an argument, in the environment or in the URL. Requires HTTPS, except for `localhost`.
- Prints nothing about the message.

| Result | Exit code | Effect |
|---|---|---|
| `200` | 0 | Delivered |
| `413` | 69 | Bounced by the mail server |
| anything else, including `401` and no connection | 75 | Kept in the queue and retried |

**Changing the secret**: set the old value as `…_PREVIOUS` and the new one as `INBOUND_EMAIL_RAW_SECRET`, restart, update the file on the mail server, then remove `…_PREVIOUS`.

## Cleanup

`GET /api/cron/booking-replies-cleanup`, with the same credentials as the other cleanup cron routes. Added to `apps/web/vercel.json`, daily.
