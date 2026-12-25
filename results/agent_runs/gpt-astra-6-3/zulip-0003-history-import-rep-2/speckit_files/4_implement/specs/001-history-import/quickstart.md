# History Import validation guide

Run after implementation in an isolated Zulip development environment. Use disposable realms, synthetic exports and test provider credentials. The history_import test module and worker are planned additions.

## Setup

From the checkout root, provision PostgreSQL, RabbitMQ and the web environment following Zulip development instructions. Enable the operator switch, configure a test encryption key and private storage, and run the history import worker and periodic dispatcher under development supervision.

```sh
./tools/provision
./manage.py migrate
./tools/run-dev
```

In another terminal run the regression and feature tests.

```sh
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export zerver.tests.test_realm_export
./tools/test-js-with-node
./tools/lint
```

## Acceptance walkthrough

1. Create two owners, two delegated managers, a member and a second realm. Test the [contract](contracts/history-import.md) in both browser and API. Verify default Administrators, owner-only group changes, immediate revocation, realm isolation and rollout boundaries using a frozen test clock.
2. Open Organization settings → Import history → Start import. Upload Mattermost with 60 channels and 41 case-insensitive matches. Expect 19 creations, 41 named destinations and no account or conversation writes. Exclude one new channel and verify 18 creations and no exclusive files or subscriptions. Repeat with Teams and linked Slack over the upload limit. Inspect provider byte logs for metadata-only reads. Test missing credentials, non-range responses, changed objects, expired links, unauthorized redirects and invalid identities.
3. Submit as manager with a future zoned time. Check both owner DMs. Race approval from a mobile browser against decline on desktop. Verify one decision. Test same-object renewal, rescheduling, cancellation, disabled starts and overdue release with all browsers closed. Repeat with immediate owner submission. Queue three realms and observe at most two running. Change a private channel audience before execution and verify renewed review.
4. Seed a private channel, former member, deactivated user, matching group DM and live unread message. Exercise all FR-013 role mappings, ambiguous email and last-owner protection. Send during import, stop a worker after 5,000 committed messages and restart. Compare [receipts](data-model.md), progress and destination counts. Verify no duplicate records. Page forward and backward across equal timestamps in search, topics and DMs. Check author, time, membership, emoji, stars, pins, thread replies and recents as participants and outsiders. Confirm no reactivation, historical alerts or new unread items.
5. Include private source and customer files, one persistent failure and one transient failure. Verify eight-transfer ceiling, timeout and four attempts on exhaustion. Disconnect source and open copies as authorized and unauthorized users. Compare fallback link, itemized bot summaries, optional announcement and audit totals. Inspect terminal cleanup and sanitized diagnostics for every terminal state.

## Release evidence

Record preview and execution clocks separately across repeated trials. Require median preview under two minutes and median million-message execution under four hours. Exercise 64 GB and 118 GB links including 3.1 million messages and 410,000 files under live load. Record memory, disk, queue delay, query plans and live request latency. For each source have participants find and continue a known conversation unaided with every sampled author, timestamp and audience correct.

Use weekly reports to check failed started runs below 5% and at least 20 distinct completed Cloud realms within 30 days of general availability. At day 60 compare support tickets with H1 2026 count × 60/181, targeting at least 70% reduction. Report zero denominators as unavailable.

### Local verification record

- Generated indexes from Slack, Mattermost and Microsoft Teams fixtures. Exercised
  Mattermost message, reaction, attachment and read-state writes with a simulated
  archive transport. Replayed the worker and checked for duplicate writes.
- Checked the settings page in a desktop browser and at 390 pixels wide. These
  checks cover the source forms only. They do not establish unaided task success.
- PostgreSQL chose a sequential scan on the small fixture. With sequential scans
  disabled, both chronological indexes supported index-only scans. This does
  not establish production latency.
- SC-002 and SC-005 remain unmeasured. Neither representative 64 GB and 118 GB
  archives nor a live-load deployment were available. SC-006 remains unmeasured
  because no participants were available. No release thresholds can be inferred
  from the fixture runs.
