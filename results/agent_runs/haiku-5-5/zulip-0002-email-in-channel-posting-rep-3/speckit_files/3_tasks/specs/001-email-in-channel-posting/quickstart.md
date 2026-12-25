# Quickstart: Validating Email-In Channel Posting

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

A run-and-check guide for validating the feature end to end. It does not contain implementation code. Contracts are in [contracts/](./contracts/), and the data model is in [data-model.md](./data-model.md).

## Prerequisites

- A development environment provisioned with `./tools/provision` (do not use `--skip-provision-check`).
- Development server running with `./tools/run-dev`.
- A realm with at least: one administrator, one permitted member subscribed to a public channel, one member not subscribed to a private channel, one guest, and one deactivated user.
- Server settings in `zproject/dev-secrets.conf` or `zproject/dev_settings.py`: `EMAIL_GATEWAY_PATTERN`, `EMAIL_IN_ENABLED = True`, `EMAIL_IN_TRUSTED_AUTHSERV_IDS = ["mx.test"]`.
- Test mail submitted through the local SMTP ingress (`./manage.py email_server`), with `Authentication-Results` headers added by a test harness acting as the trusted MTA.

## Automated checks (per commit)

```bash
./tools/lint zerver/lib/email_mirror.py zerver/lib/email_inbound_auth.py   # plus changed files
./tools/run-mypy
./tools/test-backend zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_email_inbound_auth
./tools/test-backend zerver.tests.test_email_remote_images
./tools/test-backend zerver.tests.test_email_notifications zerver.tests.test_message_notification_emails
./tools/test-js-with-node     # admin channel settings UI
```

## Scenario 1: Post as yourself (User Story 1)

1. As an admin, enable email-in for `project-northstar`. Copy its address (`channel+<id>+<token>@<host>`).
2. From the permitted member's registered address, send mail with subject `Q1 plan` and a body. The test MTA sets `Authentication-Results: mx.test; dmarc=pass header.from=example.com`.
3. Expect: a message from the member in `project-northstar`, topic `Q1 plan`, body as Zulip Markdown. Author shown is the member, not `emailgateway`.
4. Repeat with an empty subject. Expect the realm default topic name.
5. Send from a non-subscriber to the private channel. Expect no post and a bounce that does not name the channel.

## Scenario 2: Authentication (SC-003, FR-007, FR-008)

1. Send the same mail with `dmarc=fail`, with no `Authentication-Results`, and with a result from an `authserv-id` not in the allowlist.
2. Expect: no post in any case; no bounce to the claimed From address; one audit row per attempt with `sender_auth_result` set accordingly.

## Scenario 3: Reply (User Story 2, SC-004, SC-005)

1. As a member, receive a notification for a message in topic `Launch`. Confirm `Reply-To` is `reply+<token>@<host>`.
2. Reply from the same account. Expect a post in `Launch`, attributed to the member.
3. Forward the notification to a colleague who replies from their own address. Expect no post and a `reply_wrong_account` bounce.
4. Deactivate the member and reply. Expect no post and a bounce.
5. Age the reply token past 60 days (set `timestamp` in a test fixture). Reply again while still active. Expect a post.

## Scenario 4: Attachments and images (User Story 3, SC-006, SC-007)

1. Send mail with a PDF, a `cid:` inline image, and a remote image on a public test host. Expect the message to contain links to stored copies. Expect the remote image to be rendered as a thumbnail after the background worker runs (not during SMTP accept).
2. Send mail referencing an internal address (loopback, `169.254.169.254`, `10.x`, IPv6 mapped loopback). Expect no outbound connection to those addresses (verify with the test fetcher's recorded connection attempts), and a visible "could not be retrieved" note.
3. Add the internal host to `EMAIL_IN_TRUSTED_IMAGE_HOSTS`. Repeat. Expect the image to be fetched and rendered.
4. Redirect from a public host to an internal one. Expect the redirect to be blocked and the note shown.
5. Send an attachment larger than the upload limit. Expect no post and a `attachment_too_large` bounce.

## Scenario 5: Admin controls (User Story 4, SC-002)

1. As an admin, confirm the address is visible and marked inactive while disabled.
2. Enable, send a test email, expect a post. Disable, send again, expect the `email_in_disabled` bounce.
3. Rotate the token. Send to the old address, expect the `address_rotated` bounce. Send to the new address, expect a post.
4. As a non-subscriber member, open the private channel's settings and confirm the address is not in the response (check the API response, not only the UI).

## Scenario 6: Bounces and catch-all (User Story 5)

1. Send to an unknown channel address from an authenticated sender. Expect an `unknown_address` bounce quoting the subject and body.
2. Enable `EMAIL_IN_CATCH_ALL_CHANNEL`. Send to an unknown address on the gateway host from a permitted user. Expect the post in the catch-all channel, and an audit row with `kind=catch_all`.
3. Send a body larger than `MAX_MESSAGE_LENGTH`. Expect nothing posted (no truncation) and a bounce naming the maximum.

## Scenario 7: Loop prevention and rate limit (FR-032, FR-033)

1. Send a message with `Auto-Submitted: auto-replied`. Expect no post and no bounce.
2. Send 21 authenticated messages from one sender in an hour. Expect the 21st bounced with `rate_limited` and a retry time.

## Scenario 8: Audit and retention (FR-038, FR-039)

1. After each scenario above, confirm one `InboundEmailAudit` row per inbound email with sender address, resolved user, channel, outcome, and timestamp (SC-009).
2. Confirm raw mail exists for 7 days and is removed by the retention job after that (use a fixture with an old `received_at`).
3. Confirm the raw-mail retrieval is not exposed to realm administrators.

## Visual check (web app changes)

Use the `visual-test` skill on the channel settings page for: disabled state, enabled state, copy button, rotate action, and private channel as non-subscriber. Check light and dark themes and narrow widths, per `.claude/rules/ui-testing.md`.

## Done when

- All scenarios pass in the development environment.
- Each commit passes lint and its tests, per plan.md's commit plan.
- Security review has signed off on `EMAIL_IN_TRUSTED_AUTHSERV_IDS` handling and the remote-image fetcher (research.md, Decision 1 and 3).
