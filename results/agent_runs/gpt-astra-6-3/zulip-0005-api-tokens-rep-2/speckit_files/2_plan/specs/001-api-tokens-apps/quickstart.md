# Phase 1 validation guide

Run after implementation in a disposable provisioned Zulip checkout with
PostgreSQL, RabbitMQ, Tornado, test mail capture, worker encryption keys
and a controlled HTTPS test store. Use the development VM if configured.
From repository root run:

```sh
./tools/provision
./tools/lint
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_event_queue zerver.tests.test_events
./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_upload zerver.tests.test_webhooks_common zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-js-with-puppeteer
./tools/run-dev
```

The api_tokens module is planned. Use transaction tests with independent
connections, frozen clocks and fake delivery responses for races and
deadlines. Run the development server in a separate terminal for manual
checks. See [HTTP contract](contracts/api.md) and [state rules](data-model.md).

1. Create two realms, a member with three private channels and DMs, a
   guest, an owned bot and two reviewers with differing channel access.
   In Personal → API tokens & apps create a dated messages:read grant for
   two channels. Download zuliprc once. With a supported client verify
   history, search, matches and live events only in those channels.
   Verify denied sends and unrelated attachments. Confirm reopening shows
   suffix only. Time ten members and require nine correct completions
   under three minutes.
2. Exercise every FR-07 scope with permitted and denied controls. Post
   through the bot webhook with messages:send, verify sender and reject
   history and other destinations. Test moves, reactions, uploads, broad
   and absent filters. Queue events before removing membership or the last
   allowed channel. Check pending polls and restored queues reveal nothing
   stale. Rename then recreate a channel and verify identity behavior.
   Require zero forbidden successes. Race creation at 49 and 9, verify
   exactly one admission. Test guest, group, cap, custom midnight and
   disabled switch cases.
3. Run ten ordinary and ten sponsored [handoffs](contracts/api.md) starting
   signed out. Verify every reviewer receives a link and identifies actor
   and channels. Change terms during review, reject stale consent, race two
   claims and require one disclosure per approval. Test wrong realm,
   invalid proof, decline, 24-hour timeout, continuity and expansion with
   unchanged secret. Check attribution, both lists and requester limits.
4. Inspect synthetic test status and redaction. Simulate 30 daily rotations
   with signed store acknowledgments, continuous authorized calls and zero
   interruptions. Check due lag, overlap cutoff and repeated rotation.
   Simulate timeout, redirect, internal destination denial, five retries,
   one warning by 130 minutes and cancellation on disconnect. Verify no
   secret in receipts, logs, queue records or history.
5. Check reminder deduplication, sampled calls, minute precision and
   lifecycle IPs. Compare creation totals, scoped share of authenticated
   calls, approvals per decided review, submission latency and successful
   scheduled deliveries per rotation against fixture counts. Advance through
   30/90-day cleanup. Deactivate and reactivate, change passwords and
   verify no revival. Require nine of ten admins to identify dependencies
   and revoke a selected grant within two minutes in separate exercises.
6. Regenerate legacy keys and verify scoped independence. Repeat login,
   mobile, terminal, bot and webhook baselines with feature enabled and
   disabled. Check keyboard access, narrow layouts, translated labels and
   both themes. Verify client filtering with Python and JavaScript clients.
