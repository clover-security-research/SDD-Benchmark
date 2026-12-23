# Quickstart: Channel Feeds Validation

This guide is for validating the feature after implementation. Use a local development organization and test-only feed sources; no production feed credentials are needed.

## Prerequisites

1. Provision and run the Zulip development environment using the repository's normal setup (`./tools/provision`, then `./tools/run-dev`).
2. Configure `CHANNEL_FEED_CREDENTIALS_KEY` in the development secret configuration to exercise authenticated sources. Verify the no-key case separately: authenticated or credential-bearing URL operations must be rejected with an actionable explanation.
3. Prepare local fixtures for RSS 2.0, Atom 1.0, JSON Feed 1.0/1.1, malformed content, a non-feed HTTP error, redirect chains, and a source requiring Basic or header-token authentication. Keep fixture response sizes bounded.
4. Create an organization with one public channel, one private channel, an owner/admin, an authorized member, and a member outside the allowed feed group.

## Backend Validation

Run the focused backend collections after implementation:

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_user_feeds
```

These collections should cover parsing and normalization, preview excerpts, first-save seeding, item deduplication under retries/concurrency, ten-item delivery cap, failure notices and auto-pause, redirect persistence, permissions, key-unavailable behavior, and secret redaction. For OPML general availability, include import/export cases for malformed XML, channel matching/fallback, and secret exclusion.

## End-to-End Scenarios

1. **Add and seed an external feed**: As an allowed member, preview each valid format and verify three newest entries are shown. Save one feed containing older and newer items. Confirm only the newest three appear as Zulip messages; run the poller again and verify none are repeated.
2. **Authentication and redaction**: Preview and save Basic and header-token fixtures. Verify the credential is not returned from create, detail, update confirmation, audit, or export responses. Update it by supplying a replacement. Repeat with the encryption key removed and confirm authenticated operations fail before saving.
3. **Permission and team lifecycle**: Confirm a user outside the allowed group cannot preview/create. As a channel member other than the creator, pause, edit, and resume a feed. Deactivate the creator and verify the next fetch still posts with the stable integration sender and retains the creator label.
4. **Fetch failures and volume**: Exercise three consecutive failures and confirm one notice is sent; advance test time by seven days and confirm the feed pauses and that same notice is updated. Return more than ten new items and confirm ten item messages plus one count summary.
5. **Private-source network policy**: With an operator-approved test network range, fetch a designated internal fixture through the configured proxy. Without that allow rule, confirm the request remains blocked. Include a redirect from an allowed host to a blocked private host and verify it is also blocked.
6. **Private and public reader links**: Copy Atom and JSON Feed links for a channel, topic, mentions, starred messages, direct-message conversation, group conversation, and search. Verify each response has at most 50 newest matching messages with sender, avatar, UTC time, content, and working message links. Edit and delete a message and confirm the next uncached response reflects the change. Rename/move the channel/topic, change the link owner's subscriptions, and verify the private link still follows its canonical view. Reset links and deactivate a test owner; both must make their private URLs return the same not-found response. Verify unauthenticated public links work only for web-public channel/topic views.
7. **OPML at GA**: Export as an organization administrator and inspect that no authentication values or credential-bearing URL pieces are present. Import into an organization with matching and unmatched channel names, assign a fallback, then enter any required credentials again.

## Web UI Validation

Run the relevant frontend tests and manual browser checks after implementation:

```bash
./tools/test-js-with-node web/tests/channel_feeds.test.cjs
```

Check that the channel feed panel lists the specified safe status fields, that forms preserve validation errors, that private channels do not expose feed details to nonmembers, and that all supported view menus copy usable links. Verify the feature-disabled and unavailable-key states in a browser and confirm no secret appears in rendered UI or browser-visible network responses.

## Performance Checks

Use a representative fixture organization with hundreds of reader requests and multiple due feeds. Measure fetch completion time and feed request p95 against SC-002 and SC-005. Confirm one-minute cache expiry or invalidation keeps message edit/delete visibility under five minutes, and inspect queue depth and failure behavior while several fixture servers delay or time out.

## Validation Record

Run on 2026-12-22:

- `./manage.py migrate --noinput` and `./manage.py makemigrations --check --dry-run` completed successfully; migration `0822_channel_feed_initial_fetch_state` was applied to the test database.
- `./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_user_feeds` passed all 21 tests, including Atom/JSON protocol responses, validators, reset/deactivation, permissions, secret handling, OPML, polling and delivery cases.
- `./tools/test-js-with-node` passed the full Node suite. `./tools/run-tsc` and lint on the final TypeScript change passed.
- A Puppeteer browser check logged in, opened the Verona channel feed manager, and verified the modal fits the viewport. The first run exposed missing optional properties in strict Handlebars rendering; those properties are now supplied consistently, and the rerun passed.
- A test-database smoke run serialized 300 private JSON refreshes across 10 link records with 50 channel messages; p95 was 0.0891 seconds. This is a local serial smoke measurement, not a hosted concurrency benchmark.
- Real upstream fetch latency, Smokescreen redirects to an operator-approved private network, delayed fixture-server queue depth, and hosted-scale reader concurrency require an operator-controlled staging fixture and were not measured in this development environment. Fixture-based backend tests cover bounded response parsing, retry/failure handling, and redirect validation.
