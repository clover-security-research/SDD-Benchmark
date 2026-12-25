# Quickstart: Validating Email-In Channel Posting

How to prove the feature works in the Zulip development environment.
Interface details are in [contracts/](contracts/); entities are in
[data-model.md](data-model.md).

## Prerequisites

- A provisioned development environment (`./tools/provision`).
- `EMAIL_GATEWAY_PATTERN` is already set in `zproject/dev_settings.py`.
- Add `EMAIL_IN_ENABLED = True` to `zproject/dev_settings.py` locally (do
  not commit), then start the server with `./tools/run-dev`.

The development server has no real mail peer, so sender verification cannot
pass through DNS. Validation uses the two routes below.

## Automated validation

```bash
./tools/test-backend zerver.tests.test_email_in
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails
./tools/test-js-with-node
./tools/lint
```

Expected: all pass. `test_email_in` contains the suites that back the
success criteria:

| Suite | Proves |
| --- | --- |
| Forged-sender cases (no auth, SPF-only unaligned, DKIM for another domain, two `From` headers, injected `Authentication-Results`) | SC-004, SC-007 |
| Permission matrix (public, private unsubscribed, restricted posting group, guest, archived, deactivated user, bot address) | SC-005 |
| Remote image cases (loopback, link-local, metadata address, `file:`, `data:`, redirecting host) assert no outbound request is attempted, using `responses` with no registered URLs | SC-006 |
| Wrong token and unknown id produce equal SMTP replies and equal query counts | FR-005 |
| Attachment, inline `cid:` image, size and quota refusal | SC-008, US4 |
| Legacy `ChannelEmailAddress` and `mm` addresses behave as before with the switch on and off | FR-017, FR-023 |

## Manual scenario 1: post as yourself (US1, US2)

1. Log in as Iago (administrator). Open a channel's settings, enable
   "Allow posting to this channel by email", and copy the address.
2. Send a test message through the worker with a verified-sender event:

   ```bash
   ./manage.py send_to_email_mirror --fixture=zerver/tests/fixtures/email/1.txt \
       --rcpt-to='<copied address>' --verified-from-domain=zulip.com
   ```

   (`--rcpt-to` and `--verified-from-domain` are new development-only
   options; the fixture's `From` must be a development user's address.)

3. Expected: the message appears in the channel, in the topic named by the
   fixture's subject, attributed to that user.
4. Repeat without `--verified-from-domain`. Expected: nothing is posted, no
   email appears at `/emails`, and an `InboundEmailLog` row records
   "unverified sender".
5. Change one character of the token and repeat. Expected: nothing is posted
   and the outcome matches an address for a nonexistent channel id.
6. Click "Generate new address" and resend to the old address. Expected:
   nothing is posted.

## Manual scenario 2: reply to a notification (US3)

1. As Hamlet, mention Cordelia in a channel message. Open `/emails` and
   find Cordelia's notification.
2. Expected: `Reply-To` is `reply+<32 hex>@…`.
3. Send a fixture to that address with `send_to_email_mirror`. Expected: a
   reply from Cordelia in the same channel and topic.
4. Move the original message to another topic and reply again. Expected:
   the reply lands in the new topic.
5. Deactivate Cordelia and reply again. Expected: nothing is posted.

## Manual scenario 3: attachments and images (US4)

Send a multipart fixture with an HTML body, a PDF, an inline `cid:` image,
and a remote `https` image. Expected: formatted text, a working file link, an
inline thumbnail for the embedded image, and a link with preview for the
remote image. Confirm in the server log that no outbound request was made by
the worker.

## Manual scenario 4: non-delivery notice and catch-all (US5, US6)

1. With a verified-sender event from a user who cannot post in the channel,
   expect one notice at `/emails` with generic wording and no channel name.
2. Set "Channel for misaddressed email" in organization settings. Send a
   verified message to `nonexistent@…`. Expected: a post by the email gateway
   bot in that channel, marked as misaddressed. Repeat unverified: nothing.

## Manual scenario 5: server switch off (FR-001)

Remove `EMAIL_IN_ENABLED`, restart. Expected: no email-in controls in
channel or organization settings; notifications carry `mm…` reply addresses;
email-in addresses are rejected; legacy addresses still work.

## SMTP-level check (optional)

Run `./manage.py email_server` on a high port and use `swaks` to confirm the
`RCPT` and `DATA` replies in
[contracts/inbound-mail.md](contracts/inbound-mail.md), in particular that a
wrong token and an unknown channel id return the same line.
