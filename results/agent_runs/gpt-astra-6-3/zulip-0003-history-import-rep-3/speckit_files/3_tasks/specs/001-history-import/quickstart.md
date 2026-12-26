# Validation guide

Run after implementation on a disposable provisioned development checkout with PostgreSQL, RabbitMQ, tusd, private storage, a test encryption key and controlled HTTPS fixtures. Enable the planned history import flag, start the due scanner and dedicated workers with the development stack, and keep outbound mail and push captured locally.

```bash
./tools/provision
./tools/run-dev
```

In a second terminal run the proposed history import suite and existing regressions.

```bash
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_message_fetch zerver.tests.test_import_export zerver.tests.test_realm_export zerver.tests.test_tusd
./tools/test-js-with-node
./tools/lint
```

Use two realms, two owners, a delegated group member, an unrelated user and a deactivated match. Prepare each provider fixture with a mixed-case private match, new channel, exclusion, a thread, standalone post, individual and group DMs, one accessible and one unavailable file. Seed live messages around imported timestamps. Compare against the [contract](contracts/history-import.md) and [merge rules](data-model.md).

1. In Organization settings → Import history, upload each fixture as owner. Check preview against fixture totals and verify no destination mutations. Exclude one channel and submit ASAP. Confirm automatic approval, continued live sends and absence of excluded content and exclusive files.
2. Repeat as delegate using a range-capable signed URL. Inspect storage logs for metadata-only preview. Schedule ahead, open both owner links on narrow screens and verify GET has no effect. Race decisions. On an approved copy renew the URL, change time and verify one automatic start after both gates. Test late approval, decline, cancellation, lost permissions, stale links, foreign realm IDs and disabled intake separately.
3. Reject oversized uploads, missing credentials, ignored ranges, substituted archives, ambiguous mappings and last-owner loss. Change privacy after approval and verify renewed review. Inspect audit, worker logs and reports for secret leakage. Verify cross-host redirects receive no provider credentials and only approved private destinations work.
4. Compare every role in FR-13, profile preservation, inactivity, SSO/reset, subscriptions and DM access. Page both ways through tied timestamps, search and recent conversations while sending live messages. Check existing unread counts, Mentions, notifications and edit history. Disable source storage and open copied files as allowed and denied users. Verify four attempts for the failed file and the retained original link.
5. Queue three eligible realms. Interrupt a worker after a committed batch and redeliver work. Verify at most two runs, eight transfers each, monotonic counts, unique records and matching private completion reports. Confirm terminal cleanup and no automatic announcement. Check translated layouts, keyboard operation, light/dark themes and phone widths.
6. On isolated staging repeat million-message trials and the full SC-06 linked fixture under concurrent chat load. Record preview and run medians against plan targets, peak storage, memory, query plans and live request latency. Require SC-05 for every provider. Track weekly metrics, fewer than 5% failed started runs, at least 20 distinct completing Cloud realms in 30 days and a 70% drop in daily support requests comparing 60 days before and after launch.
