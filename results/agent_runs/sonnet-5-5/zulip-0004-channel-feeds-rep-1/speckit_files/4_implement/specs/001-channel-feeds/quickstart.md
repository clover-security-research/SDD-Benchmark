# Quickstart: Validating Channel Feeds

Prerequisites: provisioned dev environment (`./tools/provision`), `./tools/run-dev` for manual
checks. Contracts: [rest-api](contracts/rest-api.md), [feed-links](contracts/feed-links.md),
[events](contracts/events.md); entities: [data-model](data-model.md).

## Automated
```bash
./tools/lint zerver/ web/ api_docs/
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch \
    zerver.tests.test_channel_feed_credentials zerver.tests.test_feed_links zerver.tests.test_events \
    zerver.tests.test_openapi
./tools/test-js-with-node
```
Fetch tests use mocked HTTP (`responses`); no network is needed.

## Manual scenarios (dev server)
1. **Add + preview (Story 1)**: serve sample RSS, Atom and JSON Feed files with `python3 -m http.server`; as a member open Channel settings → Feeds → Add feed; Preview shows 3 items; Save posts 3; append an item and run `./manage.py enqueue_channel_feed_fetches` + the worker (`./tools/run-dev` runs workers) ⇒ one new message. Point at an HTML page ⇒ preview shows HTTP status + first 2,000 chars.
2. **Failure/pause (Story 2)**: stop the server; after 3 runs a single Feed Bot notice appears; advance time past 7 days (test clock) ⇒ feed paused, notice edited; restore ⇒ counters reset. Deactivate the creator ⇒ posting continues. Feed with 25 new items ⇒ 10 messages + "and 15 more".
3. **Maintenance (Story 3)**: as a different subscriber pause, change address, resume; confirm no repost and that a second browser updates live; non-subscriber gets 403.
4. **Company network & credentials (Story 4)**: as admin tick the offered checkbox for a `localhost` feed; building icon appears; `grep -ri <password>` across responses, events (`/json/events`), server logs and audit log rows finds nothing; unset the key in `zulip-secrets.conf` ⇒ auth feed creation refused.
5. **Feed links (Stories 5–6)**: Copy feed link on channel, topic, mentions, starred, DM, search; `curl` each with no cookies (200, ≤50 items, newest first, `ETag`; repeat with `If-None-Match` ⇒ 304). Rename channel, move topic, archive/unarchive, unsubscribe, change name/email ⇒ links still 200. Tamper signature or deactivate user ⇒ identical 404. Reset links ⇒ old 404, new 200. Web-public channel offers a signature-free link.
6. **OPML (Story 7, GA)**: export in org A, import into org B with mapping; verify no credentials/secret URL parts in the file and auth feeds start paused.
7. **UI checks**: run the `/visual-test` skill for the Feeds tab, org panel, add/edit modal, and menus in light/dark and narrow widths, per `.claude/rules/ui-testing.md`.

## Expected outcomes
All automated suites pass with full coverage of new files; every scenario above behaves as stated;
no secret appears anywhere (SC-005); no link errors except after reset/deactivation (SC-006).
