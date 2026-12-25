# Quickstart: Validating Channel Feeds

Prerequisites: provisioned dev environment (`./tools/provision`), `./tools/run-dev`. In dev, set
`channel_feed_encryption_key` in `zproject/dev-secrets.conf` (generate via Fernet) and leave
`ENABLE_CHANNEL_FEEDS` on.

## Automated
```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_feed_links \
  zerver.tests.test_channel_feed_worker zerver.tests.test_openapi
./tools/test-js-with-node channel_feeds feed_links
./tools/lint
```

## Manual scenarios (maps to spec stories)
1. **Feeds in (US1)**: serve a local RSS/Atom/JSON Feed file (`python3 -m http.server`; note dev has no Smokescreen so
   localhost works); Add a feed → Preview shows 3 items → Save → 3 posts by Feed Bot; append an item,
   run `./manage.py poll_channel_feeds --once`, see exactly one new post; run again, no duplicates.
2. **Bad address (US1.4)**: point at an HTML page; Preview shows status and ≤2,000 chars.
3. **Failures (US2)**: stop the server; after 3 polls one notice appears; advance `first_failure_time` 7 days → paused.
4. **Ownership (US2/3)**: deactivate the creator, still posts; non-creator subscriber edits; change host → secret cleared.
5. **Company network (US4)**: as admin tick the option; non-admin PATCH is refused.
6. **Feed links (US5/6)**: Copy feed link on a topic; `curl` it with no cookies; rename channel and topic, re-fetch;
   reset links, old link → 404; web-public topic unsigned link works.
7. **No notifications (FR-015)**: feed item containing `@**all**` yields no mention flags.

Expected outcomes are the acceptance scenarios in [spec.md](./spec.md); API shapes in [contracts/](./contracts/).
