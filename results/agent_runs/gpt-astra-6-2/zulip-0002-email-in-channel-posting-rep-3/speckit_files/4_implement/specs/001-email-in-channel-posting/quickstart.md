# Validate email-in channel posting

Run these checks in a provisioned development checkout after implementation. Use two disposable realms and a test mail relay that authenticates each submitting account, enforces authorized From addresses and supplies the [intake contract](contracts/email-in.md). Capture outgoing notification and failure mail in a test mailbox.

## Setup and smoke tests

```bash
./tools/provision
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_notifications
./tools/test-backend zerver.tests.test_upload zerver.tests.test_thumbnail zerver.tests.test_outgoing_http
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

Configure the deployment with `EMAIL_IN_ENABLED`, distinct gateway hosts for the two realms, and the authenticated ingress connector. Start the implementation's delivery, media and cleanup workers. Create public and private project channels, enable delivery for both, and designate an enabled recovery channel. Set up Priya with the same mailbox in both realms, Theo as a guest with limited posting rights, a dedicated ticket-system account and an administrator. Allow one test enterprise image origin for the first realm only. Start with a short sender window and a small test quota.

## Walkthrough

1. **Settings and attribution.** Copy each channel's address from its settings. From Priya's authenticated mailbox send a message with subject “January forecast” to the second realm's private channel. Confirm one message with her second-realm profile and the chosen topic. Rename the channel and resend to the copied address. Check private settings as a nonmember and attempt the toggle as a nonadministrator. Neither operation should disclose the address or permit an unauthorized change.
2. **Replies.** Trigger a normal channel notification for Priya. Rename the topic, move its reference to another enabled channel and reply twice with different subjects. Expect two messages at the current location. Repeat with an old binding, a forwarded notification used by Theo, a deleted reference, a disabled original channel, and revoked destination access. Only the valid old binding succeeds. Verify DM replies and muted notification preferences still behave as before.
3. **Content and access.** Send multipart mail containing equivalent text and HTML, a link, an inline CID image, public and approved enterprise images, and a document. Compare downloaded bytes and names against the originals. Check inline positions, single body, normal thumbnail previews and private-channel file access using member and outsider sessions. Inspect browser network requests for sender-host contacts. Repeat with one unavailable image, a redirect to a disallowed destination and the other realm's enterprise host. Available files and text survive with missing-image indicators.
4. **Policies and feedback.** Cover authorized guest and integration sends, restricted topic creation, archived channels, empty topic policy, attachment-only mail, empty mail and oversized input. Send a normal typo, a protected address with an invalid token and a valid address whose channel ID was changed. Only the typo can reach recovery. Disable or deny recovery and retry a typo. Check verified sender feedback for reason, bounded excerpt and redacted target. Try missing identity evidence, multiple From mailboxes, a claimed sender different from the attestation and automatic bounce mail. No attributed post or return-email loop should occur.
5. **Concurrency and retries.** Stall a controlled image response and submit a text-only update from another sender. The text must post before the stall clears. Replay the same stable delivery ID concurrently and after a worker restart at the send boundary. Check one post, one rate charge and one outcome. Send distinct mail through the configured limit and beyond it. Excess mail receives rate-limit feedback and no post. Retry after the window resets. Disable the target while media is pending and confirm final send fails.
6. **Operations and rollback.** Inspect operator-only audit events for normal, recovered and rejected deliveries, including explicit unresolved values. Advance the test clock beyond seven days and invoke the scheduled cleanup. Verify raw objects are gone and posted attachments remain accessible. Disable the deployment switch with queued work. Confirm new addresses fail directly and a legacy fixed-sender address and existing missed-message reply work. Check channel settings in light/dark themes, narrow layout and keyboard-only navigation.

## Release evidence

Run the mail-client walkthrough with Acme Freight, Helioscale and Larksfield Capital. Record one independent successful send per partner, including a guest reply and ticket evidence across the set. Reconcile the first month's eligible receipts with resulting message IDs using the [plan's success criteria](plan.md). Count an eligible receipt without a post as a failure. Record byte/access comparisons and participant completion without intervention before authorizing self-hosted rollout.

### Local verification

The two-realm test fixtures exercised relay authentication, mailbox attribution,
private channel and upload access, recovery, notification replies, worker replay,
raw expiry and deployment switch-off. A local CONNECT proxy exercised denied
and stalled connections. Redirect tests checked the proxy selected for each
origin. Each pilot operator still needs to verify its upstream DNS and network
ACLs against its actual infrastructure.

The settings walkthrough covered keyboard copying, desktop light mode and
narrow dark mode. Chromium also opened a Zulip-rendered message fixture with
an imported image link and an unavailable image. Its request log contained
only the Zulip origin. That browser check used a simulated import result.
The backend suites exercised storage, download bytes and private reader access.

### Pilot status

Partner enrollment and release approval are pending. This workspace has no
partner deployment access, independent mail-client results, or first-month
receipt ledger. Use the operator report for each enrolled realm and retain the
partner's byte comparisons, access checks and event-time reconciliation before
recording a release decision.
