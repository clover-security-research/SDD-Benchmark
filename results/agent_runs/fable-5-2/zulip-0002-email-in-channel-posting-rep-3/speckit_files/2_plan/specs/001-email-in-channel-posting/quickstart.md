# Quickstart: validating Email-In Channel Posting

**Feature**: `001-email-in-channel-posting`

How to prove the feature works, in a Zulip development environment. See
[contracts/inbound-mail.md](./contracts/inbound-mail.md),
[contracts/rest-api.md](./contracts/rest-api.md),
[contracts/server-settings.md](./contracts/server-settings.md), and
[data-model.md](./data-model.md) for the details each step relies on.

## Prerequisites

- A provisioned development environment (`./tools/provision`).
- `zproject/dev_settings.py` already sets `EMAIL_GATEWAY_PATTERN`. Add
  `EMAIL_IN_ENABLED = True` to `zproject/dev_settings.py` locally (do not
  commit) for the manual scenarios.
- `./tools/run-dev` running; log in as Iago (organization administrator).

## Automated checks

```bash
./tools/test-backend zerver.tests.test_email_in zerver.tests.test_email_mirror \
    zerver.tests.test_email_notifications
./tools/test-backend zerver.tests.test_subs zerver.tests.test_realm \
    zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_import_export
./tools/test-js-with-node
./tools/lint
./tools/test-migrations
```

Expected: all pass; `zerver.tests.test_email_mirror` passes without
modification to its existing cases (SC-010).

## Manual scenarios

Inbound mail is simulated with the development command
`./manage.py send_to_email_mirror`, which feeds the same queue as the SMTP
server. `--verified-as-from` marks the message as sender-verified; omit it to
simulate unverified mail.

### 1. Enable and find the address (US4)

1. Open channel settings for "Denmark" → General → Email-in. Turn it on.
2. The address `channel+<id>+<token>@…` appears with a copy button.
3. As Polonius (guest, not subscribed), confirm the section shows no address
   and that `GET /json/streams/<id>/email_in_address` returns the same error
   as for a nonexistent channel id.

### 2. Post as a member (US1)

1. Send a fixture email with `From:` Hamlet's address and subject
   "Q1 planning" to the Denmark address, with `--verified-as-from`.
2. Expected: a message from Hamlet in Denmark > "Q1 planning", client
   "Email gateway".
3. Repeat without `--verified-as-from`. Expected: nothing posted, no email in
   `/emails`, and an `UNVERIFIED` / `DROPPED` row in `./manage.py email_in_log`.
4. Restrict Denmark posting to administrators and repeat step 1. Expected:
   nothing posted; one failure notice to Hamlet in `/emails` naming the
   channel (he can see it).

### 3. Reply by email (US2)

1. With Denmark enabled, trigger a notification email to Hamlet for a Denmark
   message (mention him while he is idle); open it in `/emails`.
2. Expected `Reply-To`: `reply+<40 hex>@…`.
3. Send a reply fixture to that address. Expected: posted as Hamlet in the
   original topic. Move the original message to another topic and reply
   again: the reply follows it.
4. Change Hamlet's password, reply again. Expected: refused as a reply
   address that is no longer valid; nothing posted.
5. Trigger a notification for a direct message. Expected `Reply-To` is still
   the legacy `mm…` form.

### 4. Attachments and images (US3)

1. Send `zerver/tests/fixtures/email/` multipart fixture with an attached
   file, a `cid:` inline image, and `<img src="https://…/x.png">`, verified
   as Hamlet.
2. Expected: formatted text; the inline image previewed in position; the file
   linked; the remote image rendered through Camo.
3. Send one with `<img src="http://169.254.169.254/latest/x.png">` and
   `<img src="http://localhost:9991/x.png">`. Expected: message posted, URLs
   shown as plain text, no preview, and no outbound request from any Zulip
   process (check Smokescreen/Camo logs, or run with networking blocked).

### 5. Senders without accounts (US5)

1. Send from `outsider@example.net` to Denmark. Expected: refused.
2. Enable "Accept mail from senders without accounts"; resend. Expected:
   posted by the Email Gateway bot with the address shown; an `@**all**` in
   the body notifies no one.

### 6. Non-disclosure (US6)

Send verified mail from Hamlet to (a) a wrong token, (b) a nonexistent
channel id, (c) a channel with email-in disabled, (d) a private channel he is
not in. Expected: the same generic refusal in every case, with no channel
name.

### 7. Catch-all (US7)

1. Organization settings → set the catch-all channel to a new private channel
   "email".
2. Send mail to `northstar@<realm host>`. Expected: posted there by the Email
   Gateway bot with sender and recipient labeled unverified.
3. Send to `channel+<id>+<wrong token>@…`. Expected: refused, not routed.

### 8. Switch off (FR-041)

Remove `EMAIL_IN_ENABLED`, restart. Expected: no email-in UI; new-form
addresses are unknown; legacy "Generate email address" and `mm…` replies work
as before.

## End-to-end SMTP check (staging or production-like host)

With `zulip::local_mailserver` configured and MX pointing at the host, send
real mail from a domain with SPF/DKIM to a channel address and confirm
attribution; then send with a forged `From` of that domain from another
server (for example with `swaks`) and confirm the `550 5.7.26` response.
