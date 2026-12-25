# Validation guide

Run after implementation from the repository root inside a provisioned development environment. Use synthetic mail and a test relay implementing the [intake contract](contracts/email-in.md). The existing send_to_email_mirror fixture command rewrites recipients and only exercises the legacy path.

```sh
./tools/provision
./manage.py migrate
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_notifications zerver.tests.test_message_notification_emails
./tools/test-backend zerver.tests.test_upload zerver.tests.test_thumbnail zerver.tests.test_events
./tools/test-js-with-node
./tools/run-dev
```

Configure EMAIL_IN_ENABLED, map two test gateway hosts to separate realms, enable the first realm, and configure a trusted relay for two individually verified test mailboxes. Start the queue workers and a test mailbox for notifications. Seed two channels, an enabled #email recovery channel, a guest, an administrator and a private-channel member whose mailbox also exists in the second realm. Configure an approved enterprise image fixture. Use channel settings to enable and copy addresses.

| Exercise | Expected observation |
|---|---|
| Email the same subject from both mailboxes. Resubmit one delivery concurrently and replay it after interrupting a worker immediately after commit. Rename the channel and send again. | One post per distinct delivery, correct authors and topic, stable address and no duplicate attachments or rate charges. |
| Send as a permitted guest, then as an unknown sender, a mismatched verified mailbox and an unverified mailbox. Repeat against the private channel and second realm. | Only authorized realm-local accounts post. No private target in unauthorized feedback, no mail to an unverified address. |
| Reply from an ordinary mail client days after a notification, with an edited subject. Rename the topic and move the reference. Forward the notification to the other member, revoke original access, then delete the reference in separate trials. | Eligible reply follows the current conversation. Forwarded, revoked and deleted-reference trials create zero posts. Repeat with legacy missed-message and DM replies to verify their documented behavior. |
| Pause a queued receipt. Disable its channel, archive the destination, revoke posting permission, or turn off the deployment or realm switch before resuming (one trial per condition). | Each trial yields one rejection. A separately enabled channel continues under channel-only disablement. |
| Send HTML and plain alternatives, PDF, repeated CID, approved hosted image and unavailable image. Test file-only, empty, subjectless and oversized inputs separately. | One readable body with preserved placement. Compare file bytes, owner, permitted download and denied outsider access with normal uploads. Supported images preview after thumbnail processing; a missing image leaves readable text. Empty input or exceeded limit yields one safe failure. |
| Deliver an unassigned local name, then a mistyped structured token. Disable recovery and repeat. Set a small sender limit and send across two channels during one window. | Only the unassigned name reaches enabled recovery with permission. The damaged token never falls back. Excess mail creates no posts. Other senders remain eligible. |
| Inspect audit events and bounce mailbox. Advance the retention clock past seven days and run the purge job. Check settings with keyboard, both themes, narrow layout, and a user lacking administration rights. | Operator can trace fallback, notice and rejection without tokens. Raw mail is inaccessible to ordinary users and expired copies disappear. The copy/toggle permissions match the API. |

Before expanding the pilot, have each of three partners complete a real send-and-reply exercise. For month one count distinct eligible deliveries, including processing failures, and reconcile receipt IDs against posted author, channel and topic. Require at least 98% exactly-once correct posts, all supported file cases passing and zero unauthorized posts or private disclosures. Verify disabling one partner leaves the other two operational.
