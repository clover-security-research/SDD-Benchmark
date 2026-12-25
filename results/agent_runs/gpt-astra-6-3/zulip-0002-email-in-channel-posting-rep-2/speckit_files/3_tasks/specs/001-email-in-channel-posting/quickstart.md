# Validation after implementation

Use an isolated provisioned Zulip development checkout, test mail sink, local relay fixture with trusted mailbox assertions, PostgreSQL, Redis, workers and a controlled image proxy. Keep outbound delivery local. The new command and test module below are planned interfaces.

```bash
./tools/provision
./manage.py migrate
./tools/test-backend zerver.tests.test_email_in zerver.tests.test_email_mirror zerver.tests.test_email_notifications
./tools/test-backend zerver.tests.test_upload zerver.tests.test_thumbnail
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

Start with the flag off and verify legacy channel and DM delivery. Configure two test realms with the same user mailbox, separate hosts and a low sender budget. Set EMAIL_IN_ENABLED in development settings and restart workers and server. For example, for existing test realm slugs run

```bash
./manage.py configure_email_in --realm zulip --host in.zulip.test --review default
./manage.py configure_email_in --realm second --host in.second.test --review off
```

Use the [relay contract](contracts/email-in.md) for each submission. Inspect the web app, sink, restricted events and [delivery records](data-model.md) after workers drain. Use distinct delivery IDs except for retries.

1. As a manager enable public and private channels and #email. Copy addresses, rename and reload. Verify stability, keyboard access, translated labels, narrow layout and both themes. Confirm non-managers cannot fetch or change settings and outsiders cannot distinguish hidden channels.
2. Send “Launch date” twice, replay one receipt and interrupt a worker around commit. Expect two posts under the correct local identity in one topic. Test empty and overlong subjects against in-app results. Disable between intake and consumption. Confirm no new post and another enabled channel still works.
3. Reply twice with edited subjects to an older multi-message notification after renaming and moving its reference. Expect two posts in the live topic. Repeat after deletion, archival, forwarding, membership loss and topic restrictions. Expect no post, fallback or accessible files. Compare DM behavior, notification counts and recipients with baseline.
4. Compare plain, HTML, multipart, file-only, CID and approved public and enterprise samples with in-app uploads. Check downloaded hashes, placement, previews and outsider access. Simulate timeouts and unapproved private redirects. Text should appear independently with unavailable markers. Test empty, oversized and over-quota mail for zero publication.
5. Try an unknown alias with review enabled and off. Check attempted alias visibility only in review. Test invalid tokens, conflicting recipients, multiple From values, forged assertions, inactive accounts and cross-realm mismatches. Check generic errors, 500-character maximum, no secrets and no unsolicited or automated replies.
6. Exceed the sender budget across destinations. Inspect rejection and suppression events. Advance the test clock past seven days and run the scheduled purge. Check scoped staff access before expiry, no raw copies afterward, intact posts and working old replies. Disable the flag with work pending and verify rollback isolation.

## Pilot acceptance

Over the first 30 days confirm each of Acme Freight, Helioscale and Larksfield Capital enables a channel and receives a post. Reconcile distinct eligible direct and reply receipts against author, destination and post count. Require at least 98% exactly once and correct, including processing failures in the denominator. Exclude policy rejections and report fallback separately. Require 100% paired supported file and available image parity, zero unauthorized disclosures and at least four of five participants completing and confirming both a new post and an old reply unaided within five minutes.
