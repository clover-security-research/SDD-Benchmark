# Quickstart: Validate Email-In Channel Posting

This guide describes the implementation-phase validation path. It uses the existing Zulip development environment and mocked trusted-MTA metadata; it does not require sending mail through an external provider.

## Prerequisites

- A provisioned Zulip checkout with PostgreSQL, Redis, and the standard test dependencies.
- The feature's server-wide switch enabled in a development configuration, with a gateway host and trusted `authserv-id` configured.
- A test realm explicitly included in the pilot allowlist, with realm and channel email-in switches enabled.
- Test fixtures for a trusted DMARC-aligned result, active verified sender accounts, public/private channels, and supported MIME attachments.

## Backend validation

Run the focused suites after implementing the feature:

```bash
./tools/test-backend zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_message_notification_emails
./tools/test-backend zerver.tests.test_message_send
```

These suites should cover the following end-to-end scenarios through the gateway processor:

1. **New channel post**: Submit one authenticated email to the channel address. Assert exactly one message, the matching active account as sender, the subject as topic, and ordinary channel recipients/notifications.
2. **Topic fallback**: Submit with an empty or unusable subject. Assert an empty Zulip topic. Submit a notification reply and assert it stays in the original message's topic even when the reply subject differs.
3. **Authentication failures**: Try an untrusted `authserv-id`, missing/failed DMARC result, spoofed `From`, account address from another realm, duplicate account match, inactive account, and sender mismatch against a reply token. Assert no message and no content-bearing bounce to an untrusted address.
4. **Access changes**: Use a private channel, a non-member, a sender denied by the current posting group, an archived channel, and a channel disabled after address generation. Assert that delivery uses current state and creates no message when denied.
5. **Content and uploads**: Submit `text/plain` plus `text/html`, attachment and inline-image fixtures, an approved remote image host, a disallowed host, redirects to private IPs, malformed MIME, and oversize input. Assert one readable body, valid uploads only, no disallowed network fetch, and no partial message on rejection.
6. **Catch-all**: Submit to an unmatched address with and without a configured review channel. Assert the destination, catch-all marker, and the sender's ordinary permission checks.
7. **Retry and rate limits**: Process the same trusted delivery identifier twice and assert one Zulip message. Exceed per-sender and realm limits and assert a recorded actionable outcome.
8. **Outcome retention**: Inspect posted, rejected, bounced, and catch-all activity records. Advance mocked time past seven days and run the raw-content cleanup; assert that raw MIME is gone while the bounded delivery outcome remains.

## API and UI validation

- Use the existing test client to call `GET /streams/{stream_id}/email_address` as a channel member, a non-member of a private channel, and a user without posting permission. Assert route visibility follows channel visibility and the route never grants permission to post.
- Use `PATCH /streams/{stream_id}` to enable/disable the channel route as an authorized channel administrator. Assert ordinary posting policy is unchanged.
- Update realm settings as an organization administrator; verify invalid cross-realm catch-all channels are rejected.
- Manually inspect the channel settings UI for public and private channels, copy-address behavior, disabled states, and unauthorized viewers. Inspect the administrator settings/activity view for result fields and ensure raw email/token values are not displayed.
- Run the frontend node suite and the applicable visual/manual UI checklist after UI implementation.

## Documentation and lint validation

After implementation, validate updated API descriptions and the double-entry changelog, operational instructions for configuring trusted ingress, and user-facing help content. Run:

```bash
./tools/lint zerver/lib/email_mirror.py zerver/lib/email_mirror_helpers.py zerver/lib/email_mirror_server.py zerver/models/email.py zerver/models/streams.py zerver/views/streams.py
./tools/test-js-with-node
```

Add changed migrations, views, tests, templates, and docs paths to the lint invocation as appropriate. The commands above are planning guidance; run the focused suites and lint after implementing the corresponding paths.
