# Validate history import

Run these scenarios after implementation in a provisioned disposable Zulip development deployment with PostgreSQL, RabbitMQ, upload storage, the due-run dispatcher and history workers running. Use test-only credentials and controlled HTTPS sources. Start from the repository root.

```sh
./tools/provision
./tools/run-dev
```

Enable History Import for the test realm and set a finite web import cap. Create two owners, a non-owner import manager, a participant, an unrelated member and a second realm. Seed an existing private channel with restricted history, a group DM and a native message between two source timestamps. Use the converter fixtures under zerver/tests/fixtures as the basis for Slack, Mattermost and Teams archives. Include email-case matches, a deactivated user, a role promotion, a referenced emoji collision and one inaccessible attachment. Run each independent scenario with a fresh copy of the realm.

1. **Preview and scope.** Load a Mattermost export with 60 channels, 41 matching, including a capitalization variant. In Organization settings → Import history, start the preview and open the notification. Verify 19 creations and inspect all 41 matches, visibility, membership changes, promotions and dates. Exclude one match and verify totals and eventual absence of its files, subscriptions and posts. Confirm members outside the managing group cannot list or inspect imports via UI or API.
2. **Archive paths.** Upload archives exactly at the cap and one byte above. Only the first succeeds. Repeat over HTTPS above the cap. Inspect a controlled server's range log and staging storage during preview: directory and metadata bytes only. Exercise signed storage, a customer server and direct Drive, Dropbox and Box links. Test expiry, missing range support, wrong workspace credentials and an opaque bulk export; verify recovery instructions. Renew same-version access and try different content. Only the same archive retains approval.
3. **Decisions.** Submit as manager for a future time. Both owners receive a bot DM. Review on a phone, approve, sign out and observe one start at the scheduled time. Repeat with decline, cancellation, overdue approval and immediate owner self-submission. Race two decisions and deliver a wakeup twice. Verify one transition and at most one start. Revoke the manager permission and test a saved detail link. Change a matched channel's audience before start and verify a fresh preview and decision.
4. **History.** For each source, import the seeded conversation and DM. Page backward and forward across interleaved posts and equal timestamps. Verify authors, chronological order, topic/DM recent entries, search, stable native permalinks and an exact participant set. Confirm profiles, account activity and roles against spec.md, including owner-floor rejection. Inspect unread, Mentions, email, push and edit history. No historical delivery indicators should appear. Disconnect the source and open a copied attachment as a participant; try as a nonparticipant. Verify current source members gained subscriptions, former members did not, and existing subscriptions survived.
5. **Recovery and accounting.** Queue three eligible runs across realms; at most two start. Stop a worker after a committed batch and restart it. Compare source keys, counts, delivery records and uploads to an uninterrupted run. Inject a transient file timeout, a permanently unavailable file and a redirect to a destination outside the credential scope. Check retry limits, original link fallback, sanitized failure identity/status and terminal secret cleanup. Read the summary as manager and both owners; verify an ordinary member receives a welcome only after explicit announcement. Repeat with a distinct workspace in the same realm. Audit records identify each run and actor.
6. **Scale and rollout.** Exercise the representative linked Slack archive and a million-message run with concurrent native sends. Record bytes retained at preview, preview duration distribution, phase durations, end-to-end throughput and native send/fetch latency. Compare with the budgets in plan.md. Verify Server 13.0 defaults, Cloud realm gating, metrics and restart behavior with the switch disabled.

Run automated checks from a separate terminal. Retain existing converter and native-history suites as regression checks.

```sh
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_message_fetch
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export
./tools/test-js-with-node
./tools/test-help-documentation
./tools/lint
```

Exercise approval and error banners at mobile and desktop widths in both themes and with keyboard navigation. Verify API responses and invalid transitions against [the interface contract](contracts/history-import.md) and committed state against [the data model](data-model.md).

## Local acceptance measurements

These runs used a disposable PostgreSQL database, local upload storage and the
production conversion and message-writing paths. Provider credentials and
remote HTTPS transport were simulated. Cloud rollout and post-launch support
metrics are tracked separately in the [operator guide](../../docs/production/history-import.md).

| Workload | Observed result |
| --- | --- |
| Linked Slack preview | The synthetic ZIP64 archive was 118,032,995,098 bytes with 2,300 people, 60 channels, 3,100,000 messages and 410,000 distinct referenced files. Five previews took 0.648–1.316 seconds (median 1.115 seconds). Each read 1,384,494 bytes over the range transport and staged zero payload bytes. |
| Preview storage and memory | The sparse source fixture occupied 33,001,472 bytes on disk. Peak process RSS was 361,916 KiB including fixture generation. |
| Native fetch latency during writes | Ninety chronological GET /messages calls for a different channel in the same realm had median latency of 14.7 ms and p95 of 26.1 ms. |
| Million-message import | A 5,625,654-byte Mattermost archive with one matched member and one new channel completed with 1,000,000 converted and committed messages. Preview took 12.08 seconds. Worker execution took 2,052.59 seconds (34 min 13 s, 487 messages/s), excluding approval and schedule waits. Conversion took 240.49 seconds and writing took 1,810.13 seconds. There were no files to transfer. |
| Worker memory and storage | Peak process RSS was 231,460 KiB. The final database occupied 1,702,820,887 bytes, including 554,557,440 bytes allocated to the staging relation, 818,929,664 to messages and 120,225,792 to user messages including indexes. |
| Native sends during import | The same realm accepted 909 ordinary sends to another channel during execution. Median send latency was 211 ms and p95 was 586 ms. |
| Deep chronological pagination | At an anchor 500,000 messages behind the newest, PostgreSQL returned 51 rows in 0.169 ms backward and 0.075 ms forward. The version joined to the reader's user-message rows took 0.274 ms. Each plan used the existing sent-date index and incremental sort over 52 candidates. The joined plan also used the existing message-ID index. This fixture did not justify an additional index. |

The million-message result is one local observation with a single subscriber. It predates the final writer changes that reuse the preview and bound user-message allocations. The functional suites cover those changes. Multi-realm production medians and post-launch support outcomes require deployment data.

Verification covered the 463-test backend regression run, subsequent focused backend and OpenAPI checks, migration application and drift, the Node suite, type checks and changed-file lint. Gitlint lacked an upstream base in this checkout. Browser tests exercised keyboard navigation, conflicting edits and desktop/mobile layouts in both themes. The help build and internal help, API and portico crawls passed. The full external-link crawl encountered rate limits and unavailable third-party sites. Generated API examples passed, with link renewal exercised separately using a simulated immutable archive.
