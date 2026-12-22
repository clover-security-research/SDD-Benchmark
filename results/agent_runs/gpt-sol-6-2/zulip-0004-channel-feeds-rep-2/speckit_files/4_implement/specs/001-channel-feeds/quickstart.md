# Channel Feeds validation

Run after implementation in a provisioned Zulip dev environment. Use a normal member, another subscribed member, an administrator, and a disposable reader account. Create a private channel, a web-public channel, and a controlled HTTP fixture service with an operator-approved development route. Configure the operator's test credential key outside the database. Use deterministic timestamps and fixture identifiers.

```sh
./tools/provision
./tools/run-dev
```

Use a second terminal for automated validation. These are the planned test module names.

```sh
./tools/lint
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_feed_links
./tools/test-js-with-node
```

## End-to-end checks

1. Serve five items and preview from the private channel. Compare the three previews with the posted messages after save. Confirm the Feed Bot joins, only three messages appear, and another two older entries remain suppressed. Repeat with RSS, Atom and both JSON Feed versions, and fixtures with fewer entries or missing identity.
2. Publish an item, deactivate the creator, and verify delivery at the next successful poll. Race or retry the same poll in the backend suite and expect one send. Publish 12 fresh items and expect ten posts and one overflow notice reporting two. Poll the old snapshot again and expect no reposts.
3. As the second subscriber pause, edit and move the feed, then resume. Mix old and new IDs at the new source and verify only unseen items post. Archive and reopen the destination and verify history and configuration survive. Exercise three failures, 304 recovery, and seven days of continuous failure using the backend test clock. Expect one incident notice and an edit on auto-pause.
4. Preview a malformed response, an oversized body and a connection failure. Verify safe text or safe errors and the preview and notice budgets. Approve a controlled company-network source as an admin. Verify preview, scheduled delivery, building icon and rejection of equivalent changes by a member. Automated tests cover deadlines, redirect policy, origin-bound credential handling, missing encryption configuration and secret-free responses, events, audit and logs.
5. Copy personal links for a private topic, DMs, mentions, starred messages and searches. Open both formats in a signed-out reader. Rename and move the full topic and reuse the old URL. Edit and delete entries and verify stable identities and fresh contents. Use `curl -i "$FEED_URL"` and repeat with `curl -i -H "If-None-Match: $FEED_ETAG" "$FEED_URL"` to verify unchanged 304s. Warm the cache, revoke access and repeat with the old validator. Expect a valid empty 200, then restored content after access returns. Reset links and deactivate/reactivate the reader and expect old links to return 404. Verify public links contain only web-public content and return 404 after public visibility is removed.
6. At GA round-trip OPML to a second realm with one matching channel and one fallback. Confirm credential and internal-approval dependencies stay pending and that secrets are absent from the file and import report. Exercise third-party nested outlines. Check the legacy setup entry with an active legacy installation and confirm it leaves the old integration running.
7. Exercise channel and organization settings, current-view menus and reset at narrow and wide widths, in light and dark themes, with keyboard navigation and translated strings. Verify server disablement hides setup surfaces and blocks management, reader requests and scheduled work.

Use the [interface contracts](contracts/interfaces.md), [OPML contract](contracts/opml.md) and [data model](data-model.md) for expected states and response shapes.

## Acceptance measurements

Compare steady-state p95 normal messaging latency on the same environment and message workload with feeds disabled and with 300 active feeds and 300 readers. Require at most 10% relative growth. Record hit rates, request latency and queue delay. Test representative users on both setup flows and measure first-attempt unassisted completion against 90%. At GA +90 days compare actual cache hit rate, adoption and legacy support-ticket volume with SC-004 and SC-005.

## Implementation verification

Local verification on 2026-12-09 used a provisioned Zulip development environment,
fixture users and channels, and a loopback HTTP source enabled only by an
explicit test allowlist. Tests used disposable encryption and signing keys. The
additive migration was applied to the development database and rolled back and
reapplied in an isolated database to verify the Members backfill.

The scoped Django suite exercises inbound delivery and retries, safe credential
handling, incident notices, OPML, viewer-relative narrows and current access
checks on warmed representations. The browser scenario exercises entry to the
editor, the interval default, keyboard navigation, copy choices, and reset
confirmation. The German locale editor was checked at widths from 480 to 1920
pixels in light and dark themes.

### Local load measurements

Both trials used an isolated PostgreSQL fixture clone and a controlled HTTP
source. Each compared 120 normal message sends without feeds with 120 sends
while 300 initial feed polls and 300 reader requests were processed. The
reader workload followed the channel receiving the normal sends. The burst
released all work together. The paced trial released five poll jobs and five
reader requests per second and sent two normal messages per second in both
phases.

| Trial | Baseline message p95 | Loaded message p95 | Growth | Reader p95 | Representation hits | Poll queue delay p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Burst | 31.52 ms | 616.80 ms | 1,857.13% | 1,797.44 ms | 291 / 300 | 34,168.41 ms |
| Paced | 33.89 ms | 65.57 ms | 93.49% | 58.16 ms | 181 / 300 | 17.72 ms |

All 300 feeds processed successfully in each trial. Both local trials exceeded
the messaging growth target. A deployment-representative steady-state
comparison remains open. The scripted browser checks provide regression
coverage. SC-001 requires unassisted attempts by representative users. The
Cloud adoption baseline, legacy RSS support volume, and GA +90 results require
production reporting data after release.
