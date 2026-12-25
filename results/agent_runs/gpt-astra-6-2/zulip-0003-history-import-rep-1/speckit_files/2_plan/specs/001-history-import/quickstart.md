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

Run automated checks from a separate terminal. The history-import module below is a planned test deliverable. Retain existing converter and native-history suites as regression checks.

```sh
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_message_fetch
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export
./tools/test-js-with-node
./tools/test-help-documentation
./tools/lint
```

Exercise approval and error banners at mobile and desktop widths in both themes and with keyboard navigation. Verify API responses and invalid transitions against [the interface contract](contracts/history-import.md) and committed state against [the data model](data-model.md).
