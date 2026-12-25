# Quickstart: Validating Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-24
**Read first**: [plan.md](./plan.md), [contracts/inbound-email.md](./contracts/inbound-email.md) (the rules each scenario checks), [data-model.md](./data-model.md).

This guide describes how to run the feature and check each acceptance scenario
in a development environment. It does not repeat implementation details; those
belong in `tasks.md` and the implementation phase.

## Prerequisites

- A provisioned development environment (`./tools/provision`). If a tool says provision is outdated, run `./tools/provision`. Do not pass `--skip-provision-check`.
- If the environment runs in a container, run the `./tools/` commands inside it.
- The email gateway configured for development. Follow `docs/subsystems/email.md` for `EMAIL_GATEWAY_PATTERN` and the gateway host. Use a test host, for example `%s@zulip.example.com`.
- Two or more test users in one realm, with real `delivery_email` addresses that you control or can simulate.
- Server settings for the feature (names from `plan.md`):
  - `CHANNEL_INBOUND_EMAIL_ENABLED = True`
  - `CHANNEL_INBOUND_EMAIL_TRUSTED_AUTHSERV_ID` set to the authserv-id that the test MX stamps.
  - `EMAIL_GATEWAY_IMAGE_HOST_ALLOWLIST` containing one private test host, for scenario 6.
- The realm gate `channel_inbound_email_enabled` turned on by a realm administrator.

## Simulating mail

Use `zerver/tests/test_email_mirror.py` helpers in tests, or send a raw message through the SMTP listener (see `docs/subsystems/email.md`). For authentication evidence, add a test `Authentication-Results` header from the trusted authserv-id, for example:

```text
Authentication-Results: mx.example.com; dmarc=pass header.from=example.com; dkim=pass header.d=example.com
```

An email without this header must be rejected as unauthenticated (FR-010). That absence is itself one of the scenarios below.

## Scenarios

Each scenario lists the contract rule it checks. Expected results come from the contract, not from this file.

### S1. Post as yourself to a public channel (US1.1)

1. Open channel settings for a public channel. Copy the inbound address (C1 form 1).
2. From a mailbox registered to user A, with a valid `Authentication-Results` header, send a message with subject `Q3 update` to that address.
3. **Expect**: the message appears in the channel, authored by user A, in topic `Q3 update` (C5, C3, C2). A `posted` row is in the audit view (C12).

### S2. Private channel (US1.2, US2.2)

1. As a member of a private channel, open its settings and confirm the address is shown. A non-member must not see it.
2. Send mail from a member's registered address.
3. **Expect**: posted to the private channel. A non-member mailbox gets a bounce that does **not** name the channel (FR-031, C8).

### S3. Empty or prefix-only subject (US1.3)

1. Send a message with subject `Re: Fwd:` and with no subject.
2. **Expect**: posted to topic `Email with no subject`, not rejected (C5).

### S4. Unknown sender and ambiguous sender (US1.4, FR-007, FR-008)

1. Send from an address that matches no active user. **Expect**: nothing posted, bounce reason `no_matching_user` (C9).
2. Make two active users share a `delivery_email` (test fixture). Send from that address. **Expect**: nothing posted, bounce `ambiguous_user`.
3. Send from `USER@Example.COM` when the account is `user@example.com`. **Expect**: posted (case-insensitive match, FR-006).

### S5. Forged or unauthenticated From (FR-010, FR-011, SC-005)

1. Send mail from user A's address **without** a trusted `Authentication-Results` header.
2. **Expect**: not posted under A or under the gateway. Bounce reason `no_authentication_evidence`. Audit row `reason=no_authentication_evidence` with `user` empty.
3. Send with `dkim=pass` but `header.d` for an unrelated domain. **Expect**: same outcome.
4. Add an `Authentication-Results` header from a different authserv-id. **Expect**: ignored, outcome as in step 1.

### S6. Remote and inline images (US4)

1. Send an HTML email with an inline `cid:` image. **Expect**: image rendered, not broken (C10).
2. Reference an image on a public host. **Expect**: fetched and rendered.
3. Reference an image on the allowlisted private host. **Expect**: fetched and rendered.
4. Reference an image on a private host **not** on the allowlist. **Expect**: post succeeds with `[Image not fetched: host not allowed]`.
5. Reference a loopback address and the cloud metadata address `169.254.169.254`. **Expect**: placeholder with `address not allowed`, and no request is made. Check the server logs or a test HTTP server for zero requests.
6. Reference an image that redirects to a private address. **Expect**: the redirect hop is rejected and a placeholder is shown.
7. Send more than 10 remote images. **Expect**: the first 10 are handled, the rest show `limit reached`, and the post still succeeds (FR-025).

### S7. Two-way reply (US3)

1. Trigger a notification for a channel message in topic T. Reply from the registered address with a trusted `Authentication-Results` header. **Expect**: the reply appears in topic T under the replying user (C7).
2. Reply from a different address to the same reply address. **Expect**: bounced (C7, C3). Previously this would post as the token owner, which is the gap FR-016 closes.
3. Deactivate the user, then reply. **Expect**: rejected at `RCPT TO`, with a bounce or SMTP refusal (US3.3, FR-017).
4. Call the reply-address endpoint for a visible channel message. **Expect**: an address is returned without a notification (C13, FR-018).

### S8. Bounce content and loop prevention (US5, FR-028 to FR-031)

1. Trigger each failure: unknown address, no permission, oversize message (over the size limit), and unreadable MIME. **Expect**: one bounce per failure with the reason text (C9) and quoted content truncated to the limit (C8).
2. Send a message with `Auto-Submitted: auto-replied`. **Expect**: no bounce, outcome `discarded`.
3. Send with `Precedence: bulk` from an unknown sender. **Expect**: no bounce.
4. Send more than the per-sender limit. **Expect**: further mail is refused with `rate_limited` and the window is shown.

### S9. Catch-all (US6)

1. With no default channel: mail to a non-matching address. **Expect**: bounce `no_default_channel`, not dropped (C6).
2. Set the default to `#email` as a realm administrator. Repeat. **Expect**: posted to `#email` with `**To:**` showing the original address and sender attributed as in S1 (C6).
3. Archive `#email`, or deny the sender posting rights to it. **Expect**: bounce.

### S10. Gates and regeneration (US2, FR-003, FR-004, FR-005, FR-039)

1. Disable email-in for one channel. Mail to its address. **Expect**: bounce `address_disabled` (C2). Re-enable and confirm posting works.
2. Regenerate the routing token. Mail to the old address. **Expect**: bounce `unknown_address` (C2). The new address works.
3. Turn off the realm gate. **Expect**: no address shown; mail to the address is rejected at `RCPT TO`, with no bounce (C2 gate row).
4. Turn off the server gate. **Expect**: same as step 3 for every realm.

### S11. Failure retention (FR-036)

1. Cause a failure. **Expect**: a `FailedInboundEmail` row with `expires` 7 days later and a stored raw file.
2. Advance the clock past `expires` and run the cleanup command. **Expect**: row and file are removed.

## Automated checks

Run the focused test modules first, then the lint:

```bash
./tools/test-backend zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_email_mirror_inbound      # new, planned
./tools/test-backend zerver.tests.test_email_mirror_remote_images # new, planned
./tools/test-backend zerver.tests.test_channel_inbound_address   # new, planned
./tools/lint path/to/changed/files.py
./tools/run-mypy
```

Run the full test suite only before opening a PR. Run long commands in the background.

## Visual and UI checks

When the channel settings address control or the admin audit page changes, follow `.claude/rules/ui-testing.md` and use the visual test skill. Check the copy control and the audit table in light and dark mode, and at narrow widths.

## Done when

- Every scenario above passes, or its gap is recorded in `tasks.md`.
- Automated checks pass.
- The open items in `research.md` have been confirmed or changed by the WG.
