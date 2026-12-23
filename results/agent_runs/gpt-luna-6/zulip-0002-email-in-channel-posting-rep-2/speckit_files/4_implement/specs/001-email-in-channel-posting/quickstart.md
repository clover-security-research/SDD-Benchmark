# Quickstart: Email-In Channel Posting

This guide describes how to validate email-in channel posting in a provisioned Zulip development environment. It assumes a test realm, an enabled inbound email gateway, and an SMTP/IMAP test transport.

## Prerequisites

1. Set up the Zulip development environment using the repository's standard `./tools/provision` workflow.
2. Configure a test `EMAIL_GATEWAY_PATTERN` and a trusted test ingress that strips sender-supplied authentication-result headers and supplies its own sender-authentication result.
3. Start the development server with `./tools/run-dev` and use the local email test inbox or the configured gateway transport.
4. Create one public channel and one private channel, a channel manager, two realm users with verified addresses, and one external address controlled by the tester.

## Validate a member's channel post

1. In channel settings, enable email-in and copy its current address.
2. Send one message through the gateway with a subject and text body from a uniquely matched verified member address and a passing trusted authentication result.
3. Confirm one message appears in the correct channel under that member and the subject becomes its topic.
4. Repeat for a private channel. Confirm current membership and posting policy are required even though the address is shareable.

Expected result: one correctly attributed post per accepted message, with no address-only access grant.

## Validate sender and permission rejection

1. Send to an enabled address from an unknown, ambiguous, unauthorized, or authentication-failing sender.
2. Send to a disabled, revoked, or rotated address and send as a member who has since lost channel posting permission.
3. Attempt replies using an address bound to another sender and using a revoked or unavailable message token.

Expected result: no post is created; the gateway produces a bounded error only when the sender is verified. No rejected message is attributed to another user or routed to an unrelated channel.

## Validate external participant scope

1. Have a channel manager authorize an external address and complete its ownership-confirmation flow.
2. Send a passing-authentication email to that channel's current address.
3. Confirm the message renders under the external participant identity, and that the identity has no login, subscription, member listing, or access to channel history through Zulip APIs.
4. Revoke the participant and resend, then try to use an outstanding reply address.

Expected result: the first delivery is attributed only to the authorized channel-scoped participant; after revocation, neither posting nor replying is possible.

## Validate replies, content, and routing

1. Receive a channel message notification and reply from the bound verified address; confirm the reply uses the original message's topic.
2. Send plain text, HTML, a supported attachment, an inline image, an allowlisted remote image, and a disallowed/private-network image reference.
3. Send to an unknown gateway-host address with catch-all configured, then with catch-all unset. Also send to a known revoked route.
4. Exceed the configured per-sender limit and inspect the delivery audit.

Expected result: supported content is readable and attachments/images follow existing limits; disallowed images are not fetched while useful text remains. Unknown routes use the configured catch-all, stale known routes do not. Rate rejection and each accepted/bounced/catch-all action have metadata-only audit records. No raw email persists after processing.

## Automated validation commands

Run the focused server, browser, and API checks after implementation:

```bash
./tools/test-backend zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_subs
./tools/test-js-with-node
./tools/test-api
./tools/check-openapi.ts
./tools/lint zerver/lib/email_mirror.py zerver/models/streams.py zerver/views/streams.py web/src/stream_edit.ts
```

Also run the migration check and manually verify the channel settings, external sender display, and administrator audit screens in light/dark themes and supported screen sizes using `docs/testing/testing.md` and the frontend UI checklist.

## Implementation validation record

The implementation was validated with `./tools/test-api`, `./tools/check-openapi.ts`, `./tools/test-js-with-node`, and the focused backend suites for `zerver.tests.test_email_mirror`, `zerver.tests.test_realm.TestRealmEmailInSettings`, `zerver.tests.test_subs.TestChannelExternalParticipants`, and `zerver.tests.test_email_notifications`. The backend suites ran 120 tests successfully, including timeout and redirect-limit coverage for remote images. The API test command also applied the migrations and validated generated API examples. The Node suite passed.

The Puppeteer visual check was attempted, but Chrome could not start because the development container does not provide `libasound.so.2`; no screenshots were produced. Re-run the visual checks in an environment with Puppeteer's system libraries installed. Full lint should be run with `./tools/lint --skip=gitlint` when the checkout does not have `upstream/main` configured for gitlint.
