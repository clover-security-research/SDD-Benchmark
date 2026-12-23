# Quickstart: Email-In Channel Posting

This guide defines the end-to-end validation for the implementation. It assumes the feature has been implemented and the test environment has its normal Zulip development dependencies provisioned.

## Prerequisites

- An active Zulip test realm, an administrator, and at least two active users with distinct delivery email addresses.
- One public channel and one private channel with known send permissions.
- A realm gateway host mapped by trusted deployment configuration to the test realm.
- A trusted inbound gateway that asserts aligned DMARC authentication and strips/replaces sender-authentication headers supplied by the original message. The existing raw SMTP/IMAP configuration alone does not meet this prerequisite.
- A configured catch-all channel (prefer the existing `#email` channel) and a test image host explicitly added to the realm allowlist for remote-image scenarios.

For self-hosted gateway setup, follow [the production email-gateway guide](../../docs/production/email-gateway.md). For the planned API and recipient details, see [channel settings](contracts/channel-email-settings.md) and [inbound email](contracts/inbound-email.md).

## Backend Integration Scenarios

Run the focused email-mirror collection:

```bash
./tools/test-backend zerver.tests.test_email_mirror
```

The suite should validate these scenarios with test ingress identity metadata:

1. Enable realm and channel email-in; retrieve the channel address as an authorized sender; deliver signed email from that account. One message is created under that user with normalized subject as topic.
2. Repeat for a private channel. A member with send permission succeeds; a non-member or member without send permission creates no message.
3. Deliver messages with missing, failed, spoofed, ambiguous, inactive, and cross-realm sender identities. None creates a message; error mail is sent only for safely authenticated identities.
4. Reply to a notification address from its intended account. The reply lands in the referenced message's current topic. A different verified sender, revoked feature, missing message, or revoked channel permission is rejected.
5. Exercise absent/repeated `Re:` and `Fwd:` prefixes, empty and unusable subjects, plain text, HTML-only, named attachments, CID images, approved remote images, unapproved hosts, inaccessible images, malformed MIME, oversized content, and upload-limit failures. Empty usable subject resolves to topic `Email`; optional image failures do not prevent otherwise valid text posting.
6. Send an unmatched recipient to the configured realm host. It routes to that realm's configured catch-all only if the sender may post there. No catch-all, wrong realm host, invalid token for a known channel, and a disabled channel produce rejection without catch-all fallback.
7. Deliver the same provider delivery ID twice and concurrently. Exactly one channel message is created; the delivery record captures the final outcome and target.
8. Exceed the configured per-sender rate limit. The over-limit message is rejected and no channel message is created.
9. Send an automated reply and a bounce. Neither produces a bounce loop or a channel post.

Add or run the focused API/settings tests for the final endpoint names chosen in implementation, including authorization as a channel administrator, authorized poster, non-member, and non-administrator. Inspect the delivery audit row for sender, account where resolved, target, outcome, time, and catch-all flag; verify raw MIME is stored separately with restricted access and expires no later than seven days.

## API Contract Checks

After implementation, run the repository API validation and relevant backend tests:

```bash
./tools/test-backend zerver.tests.test_subs
./tools/test-backend zerver.tests.test_realm
./tools/lint zerver/openapi/zulip.yaml
```

Verify that the OpenAPI documentation and `api_docs/unmerged.d/` changelog entry match the actual read/toggle/realm-settings behavior. The existing `/streams/{stream_id}/email_address` legacy contract must remain covered separately.

## Frontend Validation

Run the JavaScript/TypeScript suite:

```bash
./tools/test-js-with-node
```

Start a development server with `./tools/run-dev`, enable email-in for the test realm, and verify in channel settings that:

- Authorized channel posters can view/copy the shared address and its enabled state.
- Channel administrators can enable, disable, and rotate it; unauthorized users cannot.
- The organization feature gate hides or disables channel email controls while off.
- Private-channel address visibility follows current membership and posting access.
- The settings UI remains usable with keyboard navigation, long channel/address strings, translated labels, narrow viewports, and light/dark themes.

For the live email path, send from the test account through the trusted ingress and verify author, channel, topic, and attachments in Zulip. Send a reply to a notification and verify the referenced topic. Confirm that no raw body is retained in the audit table, raw-message storage expires within seven days, and the gateway reports no successful post for missing or failed identity assertions.

## Relevant Design References

- [Data model](data-model.md) describes identity, channel, reply, delivery, and content state.
- [Inbound email contract](contracts/inbound-email.md) defines authentication, routing, MIME, and failure behavior.
- [Channel settings contract](contracts/channel-email-settings.md) defines the user/admin API behavior.

## Implementation Validation Record

Validation run on 2026-12-22:

- `./tools/test-backend zerver.tests.test_email_mirror` covers trusted ingress assertions, authenticated direct posts, active permission checks, new and legacy notification replies, delivery idempotency, catch-all routing, rate limits, MIME attachments and inline images, private-address rejection for remote images, size rejection, and raw-message expiry.
- `./tools/test-backend zerver.tests.test_realm.RealmAPITest.test_update_email_in_default_channel zerver.tests.test_realm.RealmAPITest.test_update_realm_properties zerver.tests.test_subs.StreamAdminTest.test_authenticated_channel_email_address_api` covers organization and channel settings, including catch-all selection, address reads, enablement, rotation, and authorization.
- `./tools/test-js-with-node` covers trusted image host normalization and channel email controls for feature-off, poster, and channel-administrator states.
- `./manage.py check`, `./manage.py makemigrations --check --dry-run`, and focused lint checks passed. Git lint could not resolve `refs/remotes/upstream/main` in this checkout.

The live SMTP ingress and browser visual scenarios were not run: this workspace has no configured trusted upstream relay or browser session. The backend tests simulate the ingress peer and sender assertion, and template tests check the rendered control access states. Run the live scenarios above in a deployment with the trusted relay configured before enabling the feature for users.

