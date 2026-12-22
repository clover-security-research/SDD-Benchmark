# Quickstart: Validating Channel Feeds

**Feature**: `001-channel-feeds` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end in the Zulip development
environment. Contracts: [contracts/](./contracts/). Data model:
[data-model.md](./data-model.md).

## Prerequisites

- Provisioned dev environment (`./tools/provision`); run `./tools/`
  commands inside Vagrant/Docker if that's how the env runs.
- `./tools/run-dev` running (it starts the new
  `schedule_incoming_feed_fetches` loop and the `incoming_feeds` queue
  worker alongside the others).
- Dev realm `zulip` (users `iago@zulip.com` = admin,
  `hamlet@zulip.com` = member, `polonius@zulip.com` = guest).
- A local feed server for deterministic fixtures:
  `python3 -m http.server 9991 --directory zerver/tests/fixtures/incoming_feeds/`
  (fixtures added by the implementation: `rss2.xml`, `atom.xml`,
  `feed.json`, `twentyfive_items.xml`, `mentions.xml`, `billion_laughs.xml`,
  `login_page.html`). In development there is no Smokescreen, so
  `localhost` is reachable by ordinary feeds; the backend tests cover
  the proxy and the IP blocking with mocks.

## Automated checks

```bash
./tools/lint zerver/ web/src/ templates/ zproject/
./tools/test-backend zerver.tests.test_incoming_feeds \
    zerver.tests.test_incoming_feeds_fetch \
    zerver.tests.test_incoming_feeds_parse \
    zerver.tests.test_feed_links \
    zerver.tests.test_events zerver.tests.test_audit_log \
    zerver.tests.test_import_export zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-migrations
./tools/test-api
```

Expected: all pass; `test-backend --coverage` reports full coverage
for the new modules.

## Scenario 1 — Add a feed (US1)

1. Log in as Hamlet → #Denmark ⋮ → **Add a feed**.
2. Address `http://localhost:9991/rss2.xml` → **Preview**.
   **Expect**: 3 items rendered in the Appendix B format
   ([contracts/feed-bot-messages.md](./contracts/feed-bot-messages.md)).
3. Address `http://localhost:9991/login_page.html` → **Preview**.
   **Expect**: HTTP 200, "not a valid feed", first 2,000 chars shown as
   literal text (no rendered HTML).
4. Save the RSS feed. **Expect**: exactly 3 Feed Bot messages in
   #Denmark › <feed title>; `IncomingFeedItem` rows exist for all items.
5. Add two items to `rss2.xml`; run
   `./manage.py shell -c "from zerver.models import IncomingFeed; IncomingFeed.objects.update(next_fetch_time=timezone_now())"`
   (or wait the interval). **Expect**: exactly the 2 new items posted,
   oldest first.
6. Feed `twentyfive_items.xml` as an existing feed with 25 new items.
   **Expect**: 10 item messages + one "…and 15 more" message.
7. Feed `mentions.xml` containing `@**all**` and `@**King Hamlet**`.
   **Expect**: text visible, no mention highlighting/notification
   (no unread mention count).
8. As Polonius (guest, not in group): no **Add a feed** in menus;
   `curl` `POST /api/v1/incoming_feeds` → 400.

## Scenario 2 — Feed links (US2, US6)

1. As Hamlet, open @-mentions → **Copy feed link**.
2. In a terminal with no cookies: `curl -i '<link>'`.
   **Expect**: `200`, `application/atom+xml`, ≤50 entries newest first.
   Replace `.atom` by `.json` → JSON Feed 1.1.
3. Repeat with an `If-None-Match: <etag>` header → `304`.
4. Alter one character of `sig`, or change `u` → `404`, identical body
   to a link with `u` of a nonexistent user.
5. Topic link for #Denmark › some topic; rename the channel, move the
   topic. **Expect**: link still returns the topic's messages.
6. Private channel link; unsubscribe Hamlet; send a new message there
   as another user. **Expect**: `200`, new message absent.
7. Personal settings → Feeds → **Reset my feed links** → old link
   `404`, newly copied link `200`. Audit log has `USER_FEED_LINKS_RESET`.
8. Deactivate and reactivate Hamlet → old link stays `404`.
9. With web-public channels enabled in dev, copy the anonymous link
   for a web-public channel → works with no params; make the channel
   private → `404`.
10. Two users' `@-mentions` links fetched within 5 minutes → each only
    their own messages (also covered by a backend test that asserts
    distinct cache keys).

## Scenario 3 — Maintenance and credentials (US3)

1. As Iago, add a feed with Header auth (`PRIVATE-TOKEN`, value
   `s3cret`) on `http://localhost:9991/rss2.xml`.
2. As Hamlet (subscriber, not creator): Channel settings → Feeds →
   pause, rename, change topic, resume. **Expect**: success, no
   reposts.
3. As Hamlet, change the address to `http://127.0.0.1:9991/rss2.xml`
   (different origin). **Expect**: secret cleared, feed paused
   `needs_secret` until a new token is entered.
4. `GET /api/v1/incoming_feeds` and the `incoming_feed` events contain
   no `s3cret` and no unredacted query values: grep responses, the
   server log, and `./manage.py export` output for the secret string.

## Scenario 4 — Health notices (US4)

Point a feed at `http://localhost:9991/missing.xml` and trigger 3
fetches. **Expect**: one notice after the 3rd, none after the 4th;
fake `failure_run_started_at` to 8 days ago and fetch again → feed
paused, notice edited. Fix the address → success resets the count.

## Scenario 5 — Company-network feeds (US5)

1. Default settings: the option is never offered; API with
   `is_company_network=true` → 400.
2. Set `INCOMING_FEEDS_COMPANY_NETWORK_ENABLED = True` in
   `zproject/dev_settings.py` (locally only). As Iago, mark a feed;
   audit log has `INCOMING_FEED_COMPANY_NETWORK_CHANGED`.
3. Company-network feed to `http://127.0.0.1:…`, `http://[::1]/`,
   `http://169.254.169.254/` or a redirect to them → `blocked_address`.
4. As Hamlet, try to change its address → 400; rename → OK.

## Scenario 6 — OPML (US7, GA)

Export as Iago → file has no secrets and redacted URLs. Import it into
a second dev realm (`./manage.py create_realm` or the `lear` realm)
with a fallback channel → feeds created; ones needing secrets paused;
first fetch posts only 3 items each.

## Visual verification

Use the `/visual-test` skill for: Add-feed modal (preview success,
raw-response error, company-network checkbox), Channel settings →
Feeds tab, Organization settings → Channel feeds, Personal settings →
Feeds, and every menu with **Copy feed link** — in light and dark
themes, narrow and wide windows, and a long-string language.
