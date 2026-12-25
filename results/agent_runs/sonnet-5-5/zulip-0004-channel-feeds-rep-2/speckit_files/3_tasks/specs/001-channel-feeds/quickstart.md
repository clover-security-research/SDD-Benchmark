# Quickstart: validating Channel Feeds

Prerequisites: provisioned dev environment (`./tools/provision`), `./tools/run-dev` running (it will start the `poll_channel_feeds` scheduler and `process_queue --all`). For credentials, dev settings supply a test `channel_feeds_encryption_key`.

## Automated
```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feeds_fetch zerver.tests.test_feed_links zerver.tests.test_openapi
./tools/test-js-with-node channel_feeds
./tools/lint
```

## Manual scenarios
1. **Add (US1)**: serve a 20-item Atom file locally (`python -m http.server` in a scratch dir;in development Smokescreen is off, so any local host is reachable). Channel settings → Feeds → Add; Preview shows 3 items; Save posts 3; append an item; run `./manage.py poll_channel_feeds --once`; exactly one new message from Feed Bot.
2. **Resilience (US2/3)**: deactivate the creator, pause/edit address as a plain subscriber; no reposts.
3. **Health (US7)**: point at a 500 endpoint; after 3 polls one notice; none further.
4. **Credentials (SC-008)**: save with Basic auth; confirm API list, events and audit rows contain no secret (`./manage.py shell` check of `RealmAuditLog.extra_data`).
5. **Feed link (US4/5)**: open @-mentions → view menu → Copy feed link; `curl -i '<link>'` with no cookies returns Atom; repeat with `If-None-Match` → 304; rename the channel → still 200; alter `sig` → 404; Reset my feed links → old link 404.
6. **Web-public (US8)**: unsigned link works only for a web-public channel.
7. **OPML (GA)**: export, import into a second realm, check paused authenticated feeds.

Contracts: [api](contracts/api.md), [feed links](contracts/feed-links.md), [events](contracts/events.md); entities: [data-model](data-model.md).
