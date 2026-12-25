# Quickstart: Email-In Channel Posting

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

A validation guide: how to run the feature end to end in a development environment and what to expect. It does not contain implementation code. Behavior is defined in [contracts/inbound-mail.md](contracts/inbound-mail.md) and [contracts/bounce-notice.md](contracts/bounce-notice.md).

## Prerequisites

- A provisioned development environment (`./tools/provision`). If the tool reports provision is outdated, run it; do not skip the check (`AGENTS.md`).
- The dev server can run (`./tools/run-dev`). Email in development is written to the console or to the dev mail log, per `docs/subsystems/email.md`.
- Test accounts in the development realm: one active user (sender), one private-channel member, one non-member, one deactivated user.

## Setup (development)

1. Enable the feature for the development server (server-level switch, off by default):
   - `EMAIL_POSTING_ENABLED = True` and `EMAIL_GATEWAY_PATTERN` set, in the dev settings override.
   - `EMAIL_GATEWAY_AUTHSERV_ID` set to a test value, for example `mx.test`.
2. Enable email posting on one public channel (`general`) and one private channel, as an administrator.
3. For end-to-end tests that do not need a real MTA, the test suite constructs the `Authentication-Results` header directly; see Step 4.

## Validation scenarios

Each scenario maps to a spec user story. Run the backend test modules listed in plan.md (`./tools/test-backend zerver.tests.test_email_mirror` and the new modules) for automated coverage; the steps below are the manual, user-visible check.

### Scenario A: Authenticated mail posts as the sender (US1, FR-006 to FR-011)

1. Get the channel address for `general` (channel settings, or `GET /api/v1/streams/{stream_id}/inbound_email_address`).
2. Send a message to that address from the active user's `delivery_email`, with `Subject: Q1 plan` and an `Authentication-Results` header from the configured `authserv-id` showing `dkim=pass` aligned to the sender's domain.
3. **Expect**: the message appears in `general`, topic `Q1 plan`, shown as that user. An `InboundEmailEvent` with `outcome = posted`.

### Scenario B: Unauthenticated mail does not post (US1-2, FR-006, FR-030)

1. Repeat Scenario A without the `Authentication-Results` header, or with `dkim=fail`.
2. **Expect**: nothing posted under the user's name; an event with `outcome = not_posted_no_bounce`; no bounce mail sent.

### Scenario C: Private channel access (US1-3, US1-4, FR-002, FR-011)

1. Send authenticated mail to the private channel's address from its member: **expect** a post.
2. Send authenticated mail to the same address from the non-member: **expect** no post, and a bounce with reason `not_permitted` that does not name the channel (FR-029).

### Scenario D: Reply by email (US2, FR-017 to FR-019)

1. Trigger a notification email for a message in topic `Release notes` (a missed-message notification for an offline user).
2. Reply to the notification from the same user's authenticated mail (use the `Reply-To` address from the notification unchanged).
3. **Expect**: the reply appears in the same channel and topic (`Release notes`), posted as that user.
4. Send the same reply address from a different authenticated user. **Expect**: rejected, event recorded, bounce `reply_wrong_user`.

### Scenario E: Duplicate, multi-recipient, automated mail (FR-014, FR-015, FR-030)

1. Send the same message twice with the same `Message-ID`: **expect** one post and one event marked duplicate.
2. Send one message to two channel addresses: **expect** no post and a `multi_recipient` bounce if authenticated.
3. Send a message with `Auto-Submitted: auto-replied`: **expect** no post, no bounce, a recorded event.

### Scenario F: Disable and replace the address (US5, FR-003, FR-004)

1. As a channel administrator, disable email posting for `general`. Send authenticated mail: **expect** a `channel_disabled` bounce.
2. Re-enable, then replace the address. Send mail to the old address: **expect** a `channel_replaced` bounce, nothing posted.

### Scenario G: Catch-all (US6, FR-032 to FR-034)

1. Set the realm catch-all channel to `#email` (create it first).
2. Send authenticated mail to an address matching no channel: **expect** a post in `#email`, attributed to the sender.
3. Remove the catch-all (or delete the channel), repeat: **expect** a `address_not_valid` bounce.

### Scenario H: Attachments and images (US3, US4, FR-022 to FR-026)

1. Send mail with two attachments: **expect** both to be linked from the post and openable.
2. Send mail with an embedded image: **expect** it inline.
3. Send mail with an `<img>` to an allowed public host: **expect** it thumbnailed and rendered.
4. Send mail with an `<img>` to a loopback or private address not in `EMAIL_POSTING_REMOTE_IMAGE_HOSTS`: **expect** no fetch; the post appears with a note.
5. Send mail with an attachment larger than the upload limit: **expect** no post and a bounce quoting the message.

### Scenario I: Audit and retention (FR-037, FR-038)

1. After Scenarios A to H, list the realm's inbound events as an administrator (admin tooling per tasks.md).
2. **Expect**: one event per inbound email with sender address, time, and outcome.
3. Run the retention cleanup with events older than 7 days: **expect** `raw_mail` cleared.

## Automated checks

```bash
./tools/lint zerver/lib/email_mirror.py zerver/lib/email_mirror_server.py zerver/lib/email_mirror_remote_images.py
./tools/run-mypy
./tools/test-backend zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_email_mirror_remote_images
./tools/test-backend zerver.tests.test_email_posting_channel_address
./tools/test-js-with-node
```

Run these in the background; they take minutes (`AGENTS.md`).

## Expected results summary

| Scenario | Post | Bounce | Event outcome |
|---|---|---|---|
| A | Yes | No | posted |
| B | No | No | not_posted_no_bounce |
| C (non-member) | No | Yes | bounced |
| D (other user's reply) | No | Yes | bounced |
| E (duplicate) | Once | No | not_posted_no_bounce |
| F (disabled / replaced) | No | Yes | bounced |
| G (no catch-all) | No | Yes | bounced |

## Troubleshooting

- **Everything is refused as unauthenticated**: check `EMAIL_GATEWAY_AUTHSERV_ID` matches the `authserv-id` in the test header exactly (D-2).
- **No event recorded**: check the `email_mirror` worker is running (`docs/production/troubleshooting.md`).
