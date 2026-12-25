# Validation after implementation

Use a disposable provisioned Zulip development checkout with PostgreSQL, RabbitMQ, tusd, queue workers and private storage. Enable the proposed self-hosted opt-in and configure a test encryption key. Use synthetic source directories and HTTPS fixtures supporting ranges, redirects, expiry and deterministic errors. Never use production credentials.

From the repository root run the following after adding the planned history import tests.

```bash
./tools/provision
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_tusd zerver.tests.test_import_export
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_rocketchat_importer
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

Use [browser and API actions](contracts/history-import.md) and compare persisted [state](data-model.md) after each scenario.

1. Create two owners, a delegated manager, an outsider and a second realm. Seed 41 matching channels. Preview a 60-channel Mattermost export. Expect 41 matches and 19 creations, then 40 and 18 after excluding one of each. Verify no account or conversation writes. Test exact upload limit and one byte over. Inspect range logs for metadata only. Reject malformed archives, invalid credentials, range refusal and unindexed mixed layouts with recovery guidance.
2. Repeat with Slack and Teams. Verify directory, role table, wider access and private subscriber disclosures. Block missing or ambiguous email and last-owner loss. Check outsider, cross-realm, revoked manager and noncreator edits through direct API calls. Review Notification Bot links on mobile and desktop, light and dark themes and keyboard navigation.
3. Schedule in a visible time zone, race two owner decisions and verify one outcome. Renew the same object, then separately test changed bytes, privacy drift, expired links, cancellation, decline, late approval and owner self-submit. Confirm fresh review or failure before writes where required. Disable the feature before dispatch and verify no execution.
4. Run three due imports across realms. Verify two concurrent runs and eight transfers per run at saturation. Interrupt immediately after a file copy and after a committed batch. Restart workers and verify unique rows and exact counts. Simulate four failed attempts, verify backoff, original link, sanitized summary and successful completion. Verify redirects receive no foreign credentials, unauthorized private destinations are denied and terminal secrets removed.
5. For each source post live messages during import, disconnect the source, search for a known decision and open its file. Check equal timestamps, both pagination directions, recent conversations, exact DM participants and outsider denial. Inspect subscriptions, offboarding, emoji collisions, stars, pins and reactions. Expect zero historical alerts, mentions, unread increments or reactivations. Reconcile audit and bot totals and verify announcements require explicit action.
6. Repeat representative previews and immediate million-message trials against plan medians. Run the linked 118 GB trial while monitoring send/read latency, memory and disk. Check weekly reports against audit events. At Cloud launch count distinct completing realms over 30 days (at least 20), failed starts divided by approved starts (below 5%, missing-file completions separate), and compare equal 60-day support ticket windows before and after launch (at least 70% reduction). Report scheduled runs and approval waits separately.

## Local implementation checks on 2026-12-24

- Provisioned the disposable development environment and applied migrations
  0819–0823. Django system checks and the migration drift check passed.
- Ran the existing new-organization importer suites. Export tests initially
  caught unclassified import tables. After excluding server-local workflow
  records from exports, the 43 import/export tests passed.
- Ran all eight history import test modules with the tusd, OpenAPI arguments
  and OpenAPI attributes tests. All 40 tests passed. The full Node suite passed.
  The browser run used a temporary self-hosted test override so the Cloud date
  gate remained intact. Check the provider controls at 390 and 1280 pixels.
- The Cloud rollout uses UTC dates, February 1, 2027 for pilot organizations
  and March 16, 2027 for general availability. An explicit disable takes
  precedence. Self-hosted availability defaults to version 13.1 or later.
- A rollback trial against development PostgreSQL imported 61 messages,
  three people, 60 channels and one distinct attachment in eight batches
  in 6.78 seconds. The input was local, the attachment write was mocked
  and the notification queue was disabled. This measures neither sustained
  throughput nor object-store durability.
- PostgreSQL EXPLAIN on the small development fixture showed an incremental
  sort using a date index for realm queries and a sequential scan and sort
  for recipient queries. Recheck both plans at realistic cardinality.
- The network tests cover private address denial, explicit operator exceptions,
  signed query removal and retry delays. The terminal transition deletes
  linked inputs and clears upload credentials. Verify the scheduled cleanup
  against a real private upload store before rollout.
- Linked inputs require indexed archives. Package native exports before
  hosting them. API changes use the repository's unmerged changelog fragment
  workflow pending feature-level assignment.
- The live baseline, representative preview medians, million-message trials,
  118 GB linked run, interruption and contention trials and production
  monitoring remain outstanding. Do not infer the success criteria from
  the small rollback trial.
