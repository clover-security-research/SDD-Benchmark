# Validation Quickstart: Email-In Channel Posting

Run from a provisioned development checkout after the feature is implemented. Use test mailboxes and synthetic content.

```bash
./tools/provision
./tools/run-dev
```

1. Configure a local or staging gateway as described in `docs/production/email-gateway.md` and the new relay contract in [interfaces.md](contracts/interfaces.md). Turn on `EMAIL_IN_ENABLED`, set up two test realms with distinct gateway hosts and enroll only the pilot realm. Configure a test relay that can authenticate the submitting mailbox and replay the same trusted submission ID. Start the gateway and queue workers, including image processing. Use the development email output to obtain notification Reply-To addresses.
2. Create a private and a public channel, a fallback channel, and member, nonmember and administrator test accounts. As channel manager, enable email-in and copy the private address. As a regular member without management permission, verify that address settings are inaccessible. Submit a verified authorized plain-text message and a whitespace-only subject message. Verify author, subject-derived topic and default topic. Verify unverified, unauthorized, inactive and wrong-realm submissions produce zero posts.
3. Generate a channel notification and save its Reply-To. Move the referenced message to another topic, then submit a reply through the relay with a different subject. Verify the reply lands under the recipient's account in the current topic. Repeat with an older token, a forwarded notification sent by a different mailbox, revoked posting access, a deleted anchor and a disabled destination. Only eligible replies post. Confirm the notification policy and legacy direct-message reply behavior still pass regression tests.
4. Submit HTML with a downloadable file, a CID image, an approved remote image and an unavailable image. Verify formatting, file bytes, thumbnail behavior and the unavailable-image placeholder. Verify nonmembers cannot read private uploads. Exercise isolated enterprise image access using a controlled approved fixture and verify the worker rejects ineligible destinations.
5. Configure a fallback and send verified mail to an unmatched address on the independently mapped host. Confirm the authorized sender's post appears in fallback. Repeat with invalid explicit credentials, revoked fallback posting rights, unverified sender and an unconfigured realm. Verify zero fallback posts for those cases. Use a test mailbox to verify authorized feedback categories for oversized and malformed submissions and suppression for automated reports and unverified return paths.
6. Replay one receipt concurrently and after a worker interruption. Verify one post and one rate-limit charge. Submit distinct mail until the configured limit is reached and verify the excess receives the expected outcome. Simulate retention expiry and verify raw bytes are purged while redacted outcome metadata and deduplication remain. Check rollout disabled and legacy routes in the same deployment.

## Regression commands

```bash
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails zerver.tests.test_channel_fetch zerver.tests.test_queue_worker
./tools/test-js-with-node
./tools/lint
```

Include the new feature tests in the focused backend run. Verify UI behavior with the repository visual testing checklist, including keyboard copy, permission-dependent controls and loading and error states. During pilot rollout, use [delivery events](data-model.md) to count eligible distinct submissions and confirmed intended posts. Expect at least 98% delivery and at least three enrolled design partners with a successful post during the first month.
