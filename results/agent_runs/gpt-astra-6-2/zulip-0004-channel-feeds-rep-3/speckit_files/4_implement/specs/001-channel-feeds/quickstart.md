# Channel Feeds validation guide

Run these scenarios after implementation in a provisioned Zulip development checkout. The module names below are planned test modules. Use a disposable realm and synthetic feed data. Provide the dedicated encryption key through installer settings. Configure a policy-enforcing test public proxy and a separate realm-approved route to a controlled internal fixture. The fixture must support advancing its item list, returning an ETag/304, redirects, errors and a controllable clock in automated tests.

## Start and check

From the repository root, inside the development container if used:

```bash
./tools/provision
./tools/run-dev
```

In a second terminal, run the planned focused suites and the existing narrow/event regressions:

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_reader_feeds zerver.tests.test_channel_feed_opml
./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_events
./tools/test-js-with-node
./tools/test-api
./tools/lint
```

Create an admin, two members, a guest, a private channel and a web-public channel. Give the two members different mentions and starred messages. Enable the realm's public spectator setting. Use a private browser window for reader checks. Expected request shapes and statuses are in the [contracts](contracts/interfaces.md).

## Acceptance scenarios

1. **Halden delivery.** In the channel menu choose **Add a feed** and enter a five-entry source. Confirm title defaults, three previews and zero posted messages. Save and run a due poll. Expect three formatted Feed Bot posts. Publish one new entry and poll twice. Expect one new post total. Publish fourteen and expect ten posts plus one “and 4 more”. Repeat after an injected transaction failure and lease expiry; count messages, notices and distinct seen keys. Repeat with RSS 0.9x, RSS 2.0, Atom and both JSON versions. Test empty, missing-ID and missing-date inputs and a 304.
2. **Carmen maintenance.** Save to a private channel, deactivate the creator and publish another item. Verify delivery and attribution. As a subscriber, pause, edit the source, move to an authorized destination and resume. Verify preserved history and write-only settings. Compare old and new channel viewers' event streams. With the test clock, supply three failures then seven days of continuous failure. Expect one notice, edited on auto-pause. A successful intervening fetch resets the streak.
3. **Northwind network.** Preview the approved internal fixture first as an ordinary feed, then as admin with the company-network option. Only the latter succeeds. Confirm the labeled building icon. As a subscriber change interval and pause, then try changing the address or audience. Expect approval checks before any new fetch. Test cross-origin redirects with a synthetic header, five-hop limit, decoded size limit, stalled responses and a second realm lacking a route. Inspect fixture logs for presence/absence of the test header without recording its value.
4. **Safe diagnostics.** Preview a public login page containing inert markup and compare the excerpt with the first 2,000 safe characters. Timeout yields a status only. Supply synthetic secrets in URL path, query, Basic and custom header fields. Inspect responses, notice, rendered entries, events, forms, logs, audit and export for the sentinel values. No saved value should appear. Remove the installer key and verify rejection of new secret-bearing settings before fetching.
5. **Copperleaf and Ostara.** Copy two members' mentions links and a guest's accessible topic link. Open each signed out, switch extensions, and alternate readers. Compare results with each viewer's web narrow. Repeat for starred, DM/group DM and an arbitrary search. Rename the channel, move the topic, archive/unarchive it, edit and delete messages. Compare identities, newest-first ordering and the 50-entry cap. An accessible empty personal result is a valid feed. Reset both of one user's links and verify both fail while the other user's link survives. Exercise deactivation and a different realm host.
6. **Conditional reader.** Set the shell variable `reader_url` to a disposable copied URL. Use an unchanged view for the following commands. Expect 200 then 304. Remove private access and repeat the conditional request; expect a valid empty personal feed for the now-inaccessible view. On an unsigned public channel/topic make the channel private; expect 404 even with a matching old validator.

   ```bash
   curl -sS -D /tmp/channel-feed-headers -o /dev/null "$reader_url"
   etag=$(awk 'tolower($1) == "etag:" {sub(/\r$/, "", $2); print $2}' /tmp/channel-feed-headers)
   curl -sS -o /dev/null -w '%{http_code}\n' -H "If-None-Match: $etag" "$reader_url"
   ```

7. **GA transfer.** Export public, authenticated and company feeds. Inspect OPML, import it into another realm with one matching name and a selected fallback. Compare public settings, verify incomplete entries are paused and require fresh inputs and local approval. Import an ordinary reader folder with no Zulip metadata. A nonadmin cannot import or export.
8. **Operations and UI.** Toggle the instance switch with queued work pending and verify management, fetch and serving stop. Check audit field names and daily counters. Inspect the legacy migration entry point with and without an active legacy bot. Test keyboard navigation, labeled icon, translated labels, narrow/wide layouts and light/dark themes.

## Performance acceptance

Seed 300 active subscriptions at 15-minute intervals and schedule 300 readers once per minute on one popular channel. Exercise repeated message-view opens with a fixed client population and dataset. Record warm-up separately, then measure at least two poll cycles per run. Repeat with the feature disabled using the same foreground workload, data and timing. Record request counts, database query time, cache hits and p95 message-view latency. Pass SC-005 when enabled p95 / disabled p95 ≤ 1.05. Report reader reuse separately from latency and verify revocations while the cache is warm.

## Checkout verification

The release commit for Server 12.0-beta1 is `ad0912208a`. Its latest zerver
migration is 0788. The implementation in this 14.0 development checkout
depends on migration 0818. A cached-index patch check against the beta
commit also found incompatible web, dependency, and deployment changes.
Server 12.0-beta1 requires a separately tested backport.

The automated scenarios use synthetic sources and independent viewer
identities. Northwind, Halden, Copperleaf, and Ostara were unavailable for
the unaided partner check-in. SC-004 remains unverified.

The checkout passed 28 focused backend tests, 347 message-fetch and event
regressions, 133 subscription regressions, and 21 OpenAPI checks. All ten
new API reference pages rendered, and the live API examples and full Node
suite passed. Chromium exercised keyboard navigation and the creation form
at 480, 768, 1280, and 1920 pixels in light and dark themes. TypeScript and
mypy passed. On a populated database migrated forward from 0818, all four
realms received the Members permission group and exactly one active Feed Bot.

Lint passed for the changed source files with gitlint excluded. The gitlint
check requires `refs/remotes/upstream/main`, which is absent in this checkout.

### SC-005 checkout benchmark

Both 30-minute legs used the same database, viewer, Verona channel, 20
warm-up message-view projections, and 1,800 measured opens at one per second.
The channel held five messages. In the enabled leg 300 logical readers of
the same personal Atom link refreshed once per minute. Each of 300 active
subscriptions polled twice, at the default 15-minute interval. A synthetic
HTTP response supplied an empty RSS source and a conditional validator.
Polling, access checks, projection, caching and database writes used the
application code.

| Measurement | Enabled | Disabled |
| --- | ---: | ---: |
| Warm-up (seconds) | 0.213 | 0.389 |
| Foreground p95 (ms) | 61.98 | 30.65 |
| Foreground SQL queries | 12,600 | 12,600 |
| Cumulative foreground SQL time (seconds) | 40.31 | 15.42 |
| Scheduled polls | 600 | 0 |
| Conditional reader responses | 9,000 | 0 |

The p95 ratio was **2.02**. This run failed the 1.05 threshold. All measured
reader refreshes returned 304 and every subscription ended with a successful
conditional fetch. The enabled leg overlapped checkout validation and used
three threads in one Python process. Seven initial fixture rows required
repair and a recovery poll after their credential origin was omitted. A
separate warm-cache reset check returned 200, then 304, then 404 immediately
after revocation.

The repeat used separate operating-system processes for message-view opens,
readers and polling, with the same foreground timing and preceding disabled
baseline. It used the final reader implementation, which converts message
HTML to absolute links only on a response-body cache miss. Its 20 warm-up
opens took 0.494 seconds. Across 1,800 measured opens, foreground p95 was
**34.20 ms**, with 12,600 SQL queries taking 16.98 seconds in total. All
600 polls succeeded, all 9,000 conditional reads returned 304, and a
warm-cache reset again returned 404. The ratio was **1.116** against the
30.65 ms disabled baseline. SC-005 remains above its 1.05 acceptance limit
on this shared host.
