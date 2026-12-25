# Quickstart: validating Email-In Channel Posting

**Feature**: `001-email-in-channel-posting`

How to prove the feature works in a Zulip development environment. For
interfaces see [contracts/rest-api.md](contracts/rest-api.md) and
[contracts/inbound-email.md](contracts/inbound-email.md); for storage see
[data-model.md](data-model.md).

## Prerequisites

- A provisioned development environment (`./tools/provision`).
- In `zproject/dev_settings.py` (or a local override):
  - `EMAIL_GATEWAY_PATTERN = "%s@zulipdev.com"` (the development default
    may already set this)
  - `EMAIL_IN_ENABLED = True`
  - `EMAIL_IN_TRUSTED_RELAY_NETWORKS = ["127.0.0.0/8", "::1/128"]`
  - `EMAIL_IN_TRUSTED_AUTHSERV_IDS = ["mx.zulipdev.test"]`
- `./tools/run-dev` running (it runs the queue workers).

Test emails are injected with the existing
`./manage.py send_to_email_mirror` command, extended for this feature to
accept an explicit recipient, a simulated peer address and a fixture file.
Fixtures live in `zerver/tests/fixtures/email/`.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_in
./tools/test-backend zerver.tests.test_message_notification_emails
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi
./tools/test-backend zerver.tests.test_export zerver.tests.test_import_export
./tools/test-js-with-node
./tools/lint
```

Expected: all pass. `zerver.tests.test_email_in` contains the forged-sender
suite (SC-003), the privacy × posting-policy matrix (SC-004) and the
crafted-image-reference suite asserting that no outbound request is made
(SC-005).

## Manual scenarios

Each scenario lists the action and the expected outcome. "Authenticated"
means the fixture carries
`Authentication-Results: mx.zulipdev.test; dmarc=pass header.from=zulip.com`
and is injected from a trusted peer.

### 1. Email a channel as yourself (US1)

1. As Iago, open the settings of channel "Verona", turn on **Allow posting
   by email**, copy the address.
2. Inject an authenticated email from `hamlet@zulip.com` to that address,
   subject "Q1 plan".
3. **Expect**: a message from Hamlet in Verona > "Q1 plan".
4. Repeat without the `Authentication-Results` header, then with the header
   but from an untrusted peer. **Expect**: nothing posted, no notice sent.
5. Repeat step 2 to a private channel Hamlet is not subscribed to.
   **Expect**: nothing posted; Hamlet gets a generic notice.

### 2. Reply to a notification (US2)

1. Trigger a message notification email to Hamlet for a channel message
   (mention him while he is idle; read it at `/emails` in development).
2. **Expect**: `Reply-To` is `reply+mm...@zulipdev.com`.
3. Inject a reply to that address. **Expect**: posted as Hamlet in the same
   channel and topic.
4. Move the original message to another topic and reply again.
   **Expect**: the reply lands in the new topic.
5. In Hamlet's account settings choose **Reset email reply addresses**, then
   reply again. **Expect**: refused as an unknown address.
6. Trigger a direct-message notification. **Expect**: `Reply-To` in the old
   form, and replying works as before.

### 3. Attachments and images (US3)

1. Inject an authenticated email with a PDF, an inline `cid:` image and an
   `<img src="https://.../picture.png">`.
2. **Expect**: a link to the uploaded PDF, a thumbnail for the inline image
   at its position, and the remote image shown through Camo.
3. Inject one with `<img src="http://169.254.169.254/latest/meta-data/x.png">`
   and `<img src="http://localhost:9991/x.png">`.
4. **Expect**: the message posts; the server log shows no request from the
   Django process to those hosts.
5. Set a small upload quota for the realm and inject an oversized
   attachment. **Expect**: the body posts, the attachment is skipped, and
   the sender's notice names the file.

### 4. Administer addresses (US4)

1. Turn the channel switch off and inject. **Expect**: `550 5.1.1` with the
   same text as for a made-up address.
2. Regenerate the address. **Expect**: the old address gives the same
   `550`; the new one works once the switch is on.
3. As a user who cannot view a private channel, call
   `GET /json/streams/{id}/inbound_email_address`. **Expect**: "Invalid
   channel ID".
4. Set `EMAIL_IN_ENABLED = False` and restart. **Expect**: no email-in
   controls in channel settings; legacy mirror addresses still work;
   `Reply-To` is in the old form.

### 5. Failure notices (US5)

1. Inject an authenticated email from a user to a channel where they may
   not post but which they can see. **Expect**: one notice naming the
   channel and quoting their text (view it at `/emails`).
2. Same with `Auto-Submitted: auto-replied`. **Expect**: no notice.
3. Inject five refused emails in a row. **Expect**: notices stop at the
   limit.

### 6. Catch-all (US6)

1. As an administrator set the catch-all channel in organization settings
   to a private channel.
2. Inject mail to `no-such-thing@zulipdev.com`. **Expect**: posted there by
   the Email Gateway bot with **From (unverified)** and **To (unverified)**
   lines; an `@**all**` in the body notifies nobody; image references are
   not previewed.
3. Clear the setting and inject again. **Expect**: `550 5.1.1`.

### 7. Logs and retention

1. After the scenarios above, inspect `InboundEmailLog` in
   `./manage.py shell`. **Expect**: one row per outcome with claimed sender,
   authentication outcome, user, channel and result; no body text and no
   full token.
2. Run `./manage.py delete_old_inbound_emails` with
   `EMAIL_IN_RAW_EMAIL_RETENTION_DAYS = 0`. **Expect**: `InboundRawEmail` is
   empty.

## UI verification

For the channel settings, account settings and organization settings
changes, follow `.claude/rules/ui-testing.md` and the `visual-test` skill:
light and dark themes, narrow widths, a long channel name, and a
non-English language.
