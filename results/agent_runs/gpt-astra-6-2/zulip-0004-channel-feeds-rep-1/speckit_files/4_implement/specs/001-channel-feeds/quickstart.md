# Validate Channel Feeds

Run this guide in a provisioned development checkout after implementing the feature. Use two local realms, an owner, a member, a guest, a private channel and a web-public channel. Enable spectator access. Supply an approved HTTPS fixture service with switchable RSS, Atom and JSON content, validators, redirects and error responses. Configure a second, company-only fixture through scoped test egress. Keep both deterministic and record requests without credentials.

## Start and check the implementation

From the repository root, run:

```sh
./tools/provision
./tools/run-dev
```

Run the focused suites from the provisioned development environment.

```sh
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_capability \
    zerver.tests.test_channel_feed_company zerver.tests.test_channel_feed_delivery \
    zerver.tests.test_channel_feed_management zerver.tests.test_channel_feed_opml \
    zerver.tests.test_channel_feed_readers zerver.tests.test_message_fetch \
    zerver.tests.test_message_move_topic zerver.tests.test_outgoing_http
./tools/test-js-with-node
./tools/test-js-with-puppeteer channel_feeds
./tools/test-api
./tools/test-help-documentation
./tools/lint
```

Run migration tests on an existing realm and a new realm. Verify that each has the Members default and exactly one Feed Bot. Restart the dispatcher and worker mid-poll and repeat after upgrading an existing database. Use a controlled clock in backend tests for intervals and failure thresholds.

## Inbound delivery and management

1. As a member, preview a five-item RSS feed from the channel menu. Compare the three rendered entries with the source and check the channel is empty. Save to a private channel. Expect exactly those three bot messages and five seen identities. Repeat with zero, one and two entries, duplicate IDs, missing IDs/links, Atom and JSON Feed. Check UTC timestamps, Markdown escaping, long summaries and author substitution.
2. Add twelve new entries and trigger two overlapping due jobs. Expect ten individual messages plus one “and 2 more” summary. Repeat the job, restart after a claim, and return 304 from the fixture. Counts must remain unchanged. Verify conditional request headers, redirect limits, permanent redirect adoption, slow streams and decoded byte limit.
3. Deactivate the creator. As a subscriber pause, change the source to one with overlapping IDs, move to a permitted channel and resume. Verify creator attribution, history, exactly one post per new entry and old/new viewer event sets in two browser sessions. Archive and unarchive the channel while a job is in flight.
4. Return three consecutive failures, recover once, and begin another streak. Verify one notice per streak and that the same notice changes at seven continuous days. Inspect safe excerpts and lengths. A quarantined private-body marker must never appear in diagnostics, events, logs, audit records or exports.
5. Try the company fixture as a member, then as an administrator after failed ordinary preview. Verify the retry control, approved read, building icon and subscriber pause. Change the source or output as a subscriber and check the new service receives no requests and new channel receives no messages. Test administrator reapproval, a different-origin redirect and absent credential key. Check both UI and API.
6. Check the realm group selector, guest restrictions, instance switch and supported Cloud/self-hosted plans. Compare channel-menu and settings entry points. Exercise the RSS replacement entry with and without an active legacy bot. Verify keyboard use, mobile-width layout, dark theme, translated labels and copy feedback.

## Reader identity and revalidation

Copy the HTTPS link for a member's mentions view to an environment variable in a private shell. Local HTTPS must terminate at the test realm. These commands send no cookies:

```sh
curl --silent --show-error --dump-header /tmp/feed-headers --output /tmp/feed-atom "$FEED_URL"
feed_etag=$(awk 'tolower($1) == "etag:" {sub(/\r$/, "", $2); print $2}' /tmp/feed-headers)
curl --silent --output /dev/null --write-out '%{http_code}\n' -H "If-None-Match: $feed_etag" "$FEED_URL"
curl --silent --show-error "${FEED_URL/.atom?/.json?}"
```

Expect Atom, then 304, then JSON Feed 1.1 with the same item IDs. Import both URLs in ordinary readers. Repeat with starred, search, channel, topic, guest DM and group DM views, including two users with different matches. Compare each feed's newest 50 against that user's web view. Edit and delete messages and check item identity and removal.

Move a topic twice, delete its original anchor and reuse the original topic name. Refresh the original link and verify the moved conversation. Withdraw private-channel access and replay the previous ETag: expect a successful empty representation. Reset personal links and repeat the exact request: expect 404. Check deactivation, alternate host, missing signature and modified path also return 404. An unsigned channel/topic must match spectator history and return 404 immediately after privatization, even when sent the last ETag. Unsigned search and DM URLs must always return 404.

## GA portability and load

Export a mixture of public, token-address and Basic-auth feeds. Inspect the XML for secret canaries. Import into the second realm with one matching channel and one selected fallback. Import a standard reader OPML with nested folders. Compare mapped channels, templates, intervals, methods, missing-field indicators and per-outline results. Check that incomplete feeds make zero requests until completed. Verify local administrator approval is required for any company network access.

Run matched trials against the same dataset and topic-open workload with feeds disabled and enabled. Warm caches, then record topic-open p95, origin requests, worker backlog, database query time and reader cache hits over multiple 15-minute poll cycles. Schedule 300 feeds every 15 minutes and 300 readers every minute on the same channel. Pass when the enabled p95 is at most 1.05 times baseline. Separately report authorized cache hits divided by all reader requests, including personalized and cold requests, for the GA + 90-day reuse target. Capture partner acceptance against US1–US5 and compare production adoption and ticket rates to the thresholds in the plan.

### Offline backend fixtures

Use the provisioned `zulip` and `lear` test realms for cross-organization
checks. The `channel_feed_services()` context manager in
`zerver/tests/channel_feed_fixtures.py` registers a five-item public RSS
source and a company JSON source with distinct origins and ETags. Use the
returned responses mock to replace a response between polls. Advance the
returned clock with `clock.shift(timedelta(minutes=15))`. Configure the
company origin only in the approved service policy for the test realm.

Run the backend, API and help suites sequentially. Each manages the same
local test database.


## Release evidence

The focused backend run passed 306 tests across channel feeds, message
fetches and moves, outgoing HTTP, OpenAPI and realm exports. An additional
43 import/export regression tests passed. The transport tests also exercised
a real local proxy and interrupted a pending HTTP read at its deadline.

The live API example suite, Node suite, external-link-free documentation
crawler and 262-page Help Center build passed. The local browser fixture
exercises the add form at desktop and mobile widths, personal link reset
and completion of an imported feed.

Independent migration and security reviews are pending. The matched load
trial has no recorded baseline or enabled result. Partner acceptance and
production adoption, ticket rates, and cache reuse require observations from
their scheduled release windows.
