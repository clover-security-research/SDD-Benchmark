# Quickstart: Validating Email-In Channel Posting

This guide shows how to prove the feature works end to end in the Zulip
development environment. Contracts:
[inbound-email-addresses.md](./contracts/inbound-email-addresses.md),
[rest-api.md](./contracts/rest-api.md),
[queue-events.md](./contracts/queue-events.md),
[error-reply-email.md](./contracts/error-reply-email.md). Data model:
[data-model.md](./data-model.md).

## Prerequisites

- A provisioned dev environment (`./tools/provision`; run it again after the
  `authheaders`/`pyspf` dependency commit).
- Dev settings: `EMAIL_GATEWAY_PATTERN` is already `"%s@" + EXTERNAL_HOST_WITHOUT_PORT`
  in `zproject/dev_settings.py`. Add `EMAIL_IN_ENABLED = True` to
  `zproject/dev_settings.py` (or `zproject/custom_dev_settings.py`) for manual testing.
- Migrations applied: `./manage.py migrate`.

## 1. Automated validation (run first)

```bash
./tools/lint zerver/lib/email_mirror.py zerver/lib/email_mirror_helpers.py \
  zerver/lib/email_mirror_server.py zerver/worker/email_mirror.py zerver/worker/deferred_work.py
./tools/test-backend zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_subs zerver.tests.test_channel_fetch zerver.tests.test_realm
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_message_notification_emails
./tools/test-backend zerver.tests.test_migrations
./tools/test-backend --coverage zerver.tests.test_email_mirror   # coverage of zerver/lib/email_mirror*.py must stay complete
./tools/test-js-with-node
```

Expected: all pass. The test names in `test_email_mirror` cover each success criterion:

| Criterion | Scenario covered by tests |
|-----------|---------------------------|
| SC-003 | Forged `From` (no auth result, `dmarc=fail`, untrusted `Authentication-Results`, `Authentication-Results` added by the sender, a header from a trusted authserv-id below an untrusted one, two `From` addresses) → never attributed |
| SC-004 | `http://10.0.0.5/`, `http://127.0.0.1/`, `http://[::1]/`, `http://169.254.169.254/`, `http://localhost/`, `http://intranet/`, a 302 redirect, and no proxy configured → **zero** requests recorded by the `responses` mock |
| SC-005 | PNG/JPEG/GIF/WebP as `cid:` inline and as attachments → `/user_uploads/` links whose rendered HTML has thumbnails, same as in-app uploads |
| SC-007 | Unauthenticated sender, `Auto-Submitted: auto-replied`, `<>` return path, DSN → `mail.outbox` is empty |
| SC-008 | Each outcome path → exactly one `email_mirror` outcome log line (`assertLogs`) |

## 2. Manual end-to-end scenarios (dev server)

Start the server: `./tools/run-dev`. Log in as Iago (an administrator).

### US4 — enable, copy, regenerate (admin)

1. Open **Channel settings → #Denmark → General**. Turn on **Allow posting by email**.
   *Expected*: the toggle saves, and the **Email address** dialog shows `channel+<id>+<token>@zulip.localhost`.
2. As Polonius (guest, not subscribed to a private channel), open the API: `GET /api/v1/streams/<private id>/email_address`.
   *Expected*: an error. The address can't be retrieved.
3. Click **Regenerate address** and confirm. *Expected*: a new token is shown, and step 4 with the old address results in nothing being posted.
4. Turn on **Fetch remote images in email** and pick a private catch-all channel in **Organization settings**. *Expected*: public channels aren't offered.

### US1 / US5 — posting by email

Use the existing fixture tool to inject mail without SMTP:

```bash
./manage.py send_to_email_mirror --fixture=zerver/tests/fixtures/emails/<fixture> --stream=Denmark
```

Because a fixture has no SMTP-level authentication result, it tests the
**unauthenticated** path: *Expected*: the message is posted as "Email Gateway"
with `**From (unverified):** …` at the top, in the topic from the subject.

For the **authenticated** path, run the SMTP server locally and send through it
with a mocked authentication result, as the tests do. In development the result
comes from `email_server`'s real DMARC check, so a real signed message is needed.
Use the automated test `test_channel_address_authenticated_sender_is_attributed`
as the source of truth for that scenario.

### US2 — reply to a channel notification

1. Make Hamlet follow a topic with email notifications enabled, then post as Iago.
2. Open `/emails/` in the dev server. *Expected*: the notification's Reply-To is `reply+<32 hex>@zulip.localhost`.
3. Reply by feeding the email to the mirror with `rcpt_to` set to that address.
   *Expected*: the reply is posted as Hamlet in the original topic. After moving the topic, a second reply is posted to the new location.
4. `./manage.py shell`: set the row's `expires_at` in the past and reply again. *Expected*: nothing is posted, and an `outcome=rejected reason=reply_token_expired` log line is written.

### US3 — attachments and images

Send a fixture with a PDF attachment, an inline `cid:` PNG and `<img src="https://…public…">`.
*Expected*: the PDF link and inline PNG thumbnail appear right away. In development no
outbound proxy is configured, so the remote image **stays a link** (fail-closed,
research R7). That is the expected dev behavior. Production fetching is covered by the mocked tests.

### Feature flag off

Set `EMAIL_IN_ENABLED = False` and restart. *Expected*: no email-in controls in channel or organization settings. Mail to a `channel+…` address is rejected. Legacy channel addresses still post (FR-002, FR-004).

## 3. Visual verification

Use the `visual-test` skill on the channel settings toggle, the email address dialog (with and without the canonical address, and with the regenerate button), and the organization settings controls. Check light and dark themes and a narrow window, per `.claude/rules/ui-testing.md`.

## 4. Documentation check

Preview `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `using-zulip-via-email.mdx`. *Expected*: they describe the address format, the authentication requirement for attribution, reply-token expiry (30 days / 10 uses), image fetching limits, catch-all routing and the server setting (FR-037). The production docs (`docs/production/email-gateway.md`) describe `EMAIL_IN_ENABLED`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` and `EMAIL_GATEWAY_CATCH_ALL_REALMS`.
