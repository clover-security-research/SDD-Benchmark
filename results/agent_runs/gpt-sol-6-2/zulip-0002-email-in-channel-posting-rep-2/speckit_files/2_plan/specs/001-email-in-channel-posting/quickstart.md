# Quickstart — Validation After Implementation

## Setup

Run from a provisioned Zulip development checkout. Use test mailboxes, a nonproduction gateway with mailbox-bound attestation and a capture-only outbound mail sink. Configure one gateway host mapped to a test realm and another shared by multiple realms. Configure isolated approved HTTPS image hosting with a small known image and fixtures for retrieval failure. Apply the proposed migrations and deployment settings using the [settings contract](contracts/settings.md) and the existing gateway setup in `docs/production/email-gateway.md`.

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

In a separate terminal, start the SMTP listener with `./manage.py email_server --listen 127.0.0.1:8025` and connect the trusted test submission path. Enable the delivery and image workers in the development process configuration. Create a private email-enabled channel, give a test sender channel access and posting rights, and create a second sender without access. Confirm that the verified SMTP test mailbox for each user matches the account's delivery email. Configure a private catch-all in the first realm. Use copied route addresses for the scenarios below.

## End-to-end checks

| Test action | Expected observation |
| --- | --- |
| Send ordinary plain-text mail through the trusted submission path as the member. Rename the channel and send again to the original address. | Each distinct delivery posts once as the member. Subject becomes the topic, and channel rename preserves the address. |
| Send with an empty subject, with an attachment and blank body, and with a wholly empty payload. Apply the channel's topic-creation restriction and repeat with a fresh subject. | Normal empty topic handling, attachment-only success, empty submission rejection and a denied new topic under that policy. |
| Submit fixtures for missing or mismatched identity and an independently verified user without access. | No post, no unsafe feedback, no private-channel disclosure. |
| Trigger a real notification, move its anchor within the realm, and reply twice from the intended mailbox. Forward the notification and try a reply from another test mailbox. Repeat after revoking access or deleting the anchor. | Distinct authorized replies land in the anchor's current topic. Failed replies produce no post or catch-all delivery. |
| Send HTML with a regular file, an embedded CID image and approved, failed and unapproved image references. Compare downloaded file checksums and previews with ordinary in-app uploads. Inspect browser and gateway request logs. | Supported bytes and previews match. Text remains readable, failed images show placeholders, and the browser never fetches original image URLs. |
| Send to an unknown ordinary recipient on each test host, and exercise bad reserved routes and an ineligible catch-all. | Only an ordinary unmatched recipient on the uniquely mapped host can reach its eligible catch-all. |
| Pause delivery workers, enqueue valid mail, disable the destination and resume. Repeat with the deployment switch off. Replay an accepted delivery using its original trusted ID, including concurrent worker runs. | Queued mail evaluated after disablement cannot post. A repeated ID produces at most one post and a single terminal outcome. |
| Submit oversized or malformed mail, trigger the sender rate limit, and exercise automated mail feedback suppression. | No rejected message or exposed files. Safe feedback includes category and reference with no submitted content or route secrets. Audit entries show final outcomes. |
| Advance the test clock through seven days and run the configured cleanup. | Restricted raw and staging objects expire while the posted message, published attachments and appropriate structured outcome remain. |

See the [mail contract](contracts/mail.md) and [delivery states](data-model.md#delivery-states) for fixture assertions.

## Regression verification

```bash
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails zerver.tests.test_queue_worker
./tools/test-backend zerver.tests.test_channel_fetch zerver.tests.test_subs zerver.tests.test_realm zerver.tests.test_events zerver.tests.test_upload
./tools/test-js-with-node
./tools/lint
```

Add the implemented feature-specific backend suites to these runs. Check channel and organization controls in the browser for authorized and unauthorized users, keyboard navigation, narrow layout, dark theme and localization. In staging, confirm existing channel forwarding and DM notification replies still follow their current routes.
