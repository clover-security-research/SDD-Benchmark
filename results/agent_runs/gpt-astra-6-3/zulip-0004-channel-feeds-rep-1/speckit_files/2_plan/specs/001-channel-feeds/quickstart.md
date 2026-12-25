# Channel Feeds validation

Run after implementation in a provisioned disposable Zulip development environment with PostgreSQL, RabbitMQ, cache, generated feed keys, HTTPS realm and the feed scheduler and worker enabled. Use a controlled HTTPS fixture server with public and operator-approved company endpoints. Keep production credentials out of fixtures.

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

In a second shell run the planned test modules and existing checks.

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_feed_links zerver.tests.test_feed_opml
./tools/test-api
./tools/test-js-with-node
./tools/test-js-with-puppeteer
./tools/lint
```

Use [request shapes](contracts/interfaces.md) and inspect [state transitions](data-model.md) in test assertions. Run OPML checks at GA. Use a fake clock and mocked transport for deterministic backend tests.

1. Create two realms, an owner, permitted member, excluded member, subscriber and guest. Create private and web-public channels. Confirm denied previews and creates make zero requests. Preview five entries from each supported format, save and verify three bot messages and five seen rows. Add one and reorder. Expect one more. Add twelve and expect ten plus a count of two. Test empty, short, duplicate and missing-ID inputs, mention escaping and formatting limits.
2. Race two workers, force rollback after a send and retry. Verify exactly one committed delivery per identity per subscription. Deactivate creator, move as subscriber, archive, restore, pause, change source and resume. Confirm retained history and correct old/new panels in two browsers. Delete during fetch and verify no further posts.
3. Simulate three failures then advance to seven days from the first. Verify one notice edited in place and automatic pause. Repeat with intervening 304 and verify reset. Check deadline, byte and redirect boundaries, permanent and temporary redirects and validators.
4. Try company preview before and after approval. Save Basic and header sources with synthetic markers, edit interval, change origins and verify approval and authentication boundaries. Inspect responses, events, logs, traces, audit, exports, database and messages for zero plaintext markers. Verify missing-key rejection and server disablement with queued work and warmed links.
5. Copy links for every view type as two users and a guest. Read signed out in Atom and JSON. Compare newest 50 against each current view. Repeat with If-None-Match, then edit, delete, rename, move partially and fully, archive and revoke access. Verify immediate empty personal results or public 404 as appropriate, including conditional requests. Reset and deactivate separately. Expect old links to stay 404 after reactivation. Check altered and cross-realm URLs.
6. Transfer OPML across realms. Verify fallback required, valid siblings imported, malformed file writes nothing, private entries paused and company approval absent. Check ordinary reader files and legacy RSS setup. Exercise keyboard, screen reader labels, narrow screens, dark theme and translated text with the visual-test workflow.
7. Replay the same message-view workload with feeds off and on after warmup. Run 300 healthy subscriptions at five-minute intervals and 300 shared-channel readers refreshing every minute for an hour. Compare p95 view latency and scheduled-to-start distribution against plan thresholds. Record result hits divided by all reader requests. Observe ten permitted users independently preview, save and locate pause, requiring nine within three minutes.
8. At GA + 90 days count eligible Cloud realms with an unpaused feed successful in the preceding 24 hours divided by eligible realms (target ≥25%). Compare zulip_rss ticket counts for equal 90-day windows before and after GA (≥70% decline). Require >90% reuse over the post-GA window. Reconcile daily volumes and failure causes with fixture counts.
