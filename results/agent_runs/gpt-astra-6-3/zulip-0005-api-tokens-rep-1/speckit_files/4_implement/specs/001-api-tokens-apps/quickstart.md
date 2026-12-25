# Acceptance guide

Run after implementation in a disposable provisioned Zulip development
environment. The api_tokens test module is proposed. From repository root
run provisioning if needed, then use separate terminals for server and tests.

```sh
./tools/provision
./tools/run-dev
```

```sh
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_event_queue zerver.tests.test_events
./tools/test-backend zerver.tests.test_upload zerver.tests.test_bots zerver.tests.test_webhooks_common zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-js-with-puppeteer
./tools/lint
```

Use two development realms, a member, guest, administrator, second approver,
owned bot, channels A/B/C and a private reviewer-only channel. Seed distinct
messages, files and DMs. Start the proposed scheduler and worker with local
email capture and a controlled HTTPS receiver. Use a test clock for deadlines
and concurrent database connections for races. Follow the [wire contract](contracts/api.md)
and [state model](data-model.md). Keep test credentials out of logs.

1. **SC-001.** Time ten first-time users creating a read token for A/B in
   Personal settings. Save the downloaded zuliprc privately and use it with a
   Zulip client to fetch history. Confirm at least nine finish within three
   minutes and explain limits. Reopen settings and check suffix only. Verify
   guest denial, bot ownership, name validation, policy caps, midnight and
   concurrent final-slot issuance (one winner).
2. **SC-002.** Compare full key, reporting token and send-only bot against
   every scope family. Check history, search, matches, files, DMs, moves both
   ways, registration, replay and an outstanding poll. Remove membership,
   then remove all allowed channels. Require zero unauthorized results or
   mutations, including queued data. Confirm bot attribution in A.
3. **SC-003.** Submit and claim through a test app. Expect one click and no
   copying for self-consent. Repeat with delegated review. Check every
   approver DM, masked details, stale revision rejection, wrong realm, invalid
   proof, decline and 24-hour expiry. Race claims and count exactly one
   disclosure on success. Verify reviewer identity, both lists, requester DM,
   holder-only redirection consent and unchanged secret after expansion.
4. **SC-004.** Test inert delivery, signature verification, disallowed
   redirects, slow responses and redaction. Advance 30 daily rotations with
   switches inside overlap. Check start within ten minutes, uninterrupted use
   and rejection at each cutoff. Force six failures over two hours and check
   warning. Revoke mid-retry and verify no later send or restored version.
5. **SC-005.** Inspect profile activity and hourly samples, minute last use,
   receipts and distinct reminders. Disconnect and check immediate deletion.
   Deactivate a second holder and time administrator identification of affected
   integrations (under five minutes). Check password reset, reactivation,
   requester-only departure, next-use denial and 30/90-day cleanup. Compare
   aggregate counters with known requests, decisions and rotation outcomes.
6. **SC-006.** Repeat mobile and terminal login, bot sends, webhook posts
   and human/bot key regeneration with unchanged client configuration. Toggle
   feature off with an open poll and due job. Confirm scoped work stops,
   revocation and full keys work, and no retired grant resumes. Verify browser
   handoff, keyboard focus, narrow layouts, long translations and both themes.
