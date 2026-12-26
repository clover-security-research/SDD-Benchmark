# Validate API tokens & connected apps

Run these scenarios after implementation in a provisioned development checkout with PostgreSQL, RabbitMQ, Tornado and workers running. Use disposable accounts, a local HTTPS test receiver configured for this realm, and synthetic message content. Use a controllable test clock in automated suites for expiry, retries and retention.

```sh
./tools/provision
./manage.py migrate
./tools/run-dev
```

Create three channels with distinguishable messages and a direct conversation. Give a member access to all three. Add a second member with access to only one, an administrator with access to a private channel, and an owned bot. Use the displayed organization URL and account email in each generated zuliprc.

1. **Contractor and CI.** In personal settings issue a messages:read token for two channels. Download the zuliprc at issuance. Copy its fields to shell variables locally and call the API as below. Check results for both channels and absence of DMs and the third channel. Subscribe through the Python binding and post a new message to each. Remove one channel and then the last while the queue is open. Verify that neither queued nor subsequent results disclose removed content. Repeat with private-channel membership loss. Send with the read credential and expect denial. Issue a messages:send token for the bot and check that only a message to its allowed channel succeeds with bot authorship.

   ```sh
   curl --fail-with-body -u "$EMAIL:$KEY" "$SITE/api/v1/api-tokens/current"
   curl --fail-with-body -G -u "$EMAIL:$KEY" "$SITE/api/v1/messages" \
     --data-urlencode anchor=newest --data-urlencode num_before=50 --data-urlencode num_after=0
   ```

2. **Consent.** Use the [request contract](contracts/api.md) to POST a proposal, keep its polling secret in the app, and open only the connect URL in a signed-out browser. Claim returns pending. Sign in, inspect terms and connect once. Race two claims and count exactly one response containing a key. Request expansion with proof of the existing connection and verify that sending fails until consent and succeeds afterward with the original key.
3. **Referral.** Request a private channel as the second member, select Ask an administrator, and check each eligible approver's bot DM. Edit scopes with the polling secret while a review is open. Submit the old review, expect 409, refresh and approve a shorter lifetime. Confirm the approver is the acting user and both lists show that identity. Repeat with decline and at the 24-hour boundary. Confirm terminal status, notification and absence of issued credentials.
4. **Rotation.** Test a destination from each editable surface. Verify signature over raw sample bytes, visible status and escaped response text. Advance to a 30-day rotation, accept duplicate deliveries idempotently and perform continuous reads across the switch. Check the predecessor just before and at 24 hours. Simulate unreachable store, retries across worker restart, unauthorized redirect and destination edit. Count five retries, one final failure DM and one generation outcome. Revoke during backoff and verify no subsequent send.
5. **Departure, policy and privacy.** Exercise two operations repeatedly, inspect hourly samples and minute-resolution last use from organization settings and profile. Deactivate the acting user with an open poll and overlapping keys. Both keys immediately receive 401 INVALID_API_KEY. Inspect the profile's affected integrations and advance 30 days to check deletion. Independently test password change, disconnect from either participant, quota races at 49/9, guest/group gates, maximum lifetime and server disablement. Verify receipt placeholder, reminder deduplication, 90-day use retention and aggregate counters against known traffic.
6. **Compatibility and consent comprehension.** Exercise legacy bot webhooks, human/bot regeneration, mobile and terminal auth with existing fixtures and clients. Confirm scoped credentials survive full-key regeneration. Test mobile handoff, keyboard navigation, theme and narrow screens. At partner review ask one representative per partner to identify actor, access and deadline from the consent screen. Record the four responses.

Run focused regression suites from the repository root plus new feature modules as added during implementation:

```sh
./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_events zerver.tests.test_upload zerver.tests.test_webhooks_common zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-api
./tools/test-help-documentation
./tools/lint
```

Use separate database connections for quota and claim races. Cover restricted/unrestricted attachments, source/destination moves, cross-token queue IDs, restored queues, scope-denied versus invalid-key responses and zero-channel restrictions. Check indexes and query counts for search, active token lookup and due scans on representative data before rollout.

### Local verification

On December 26, 2026, the focused backend run passed 579 tests, including a live Tornado poll revoked during its wait, cross-token queue fetch and deletion, and simultaneous claims and quota reservations on independent PostgreSQL connections. Fourteen additional legacy authentication tests passed, including the current and legacy mobile sign-in URLs. The installed `zulip-send` terminal client sent a direct message with both a full-access key and a scoped credential using separate temporary zuliprc files.

With 5,000 disposable credentials and hourly activity entries in a rolled-back transaction, PostgreSQL used indexes for the digest lookup, due-token scan, channel restriction and hourly sample lookup. Recording the first use of an operation in an hour took eight statements including savepoints. Repeating it in the same minute took five. All 15 new operation pages rendered through the API documentation generator. The API suite passed its Python, JavaScript and generated curl examples. The two sample delivery endpoints used transport tests with controlled recipients. The Node suite, TypeScript checks, 261-page help build and documentation crawler with external links skipped passed. Chromium verified the signed-out mobile handoff, light and dark consent, keyboard approval, preset and custom date visibility, personal issuance and dismissal, and the German-language organization inventory. Changed-file lint passed with gitlint skipped because this checkout has no upstream remote.

### External review and binding releases

The January 19, 2027 review requires one response from each of the four partners identifying the acting account, allowed access and deadline. Responses are pending. The Python 0.10 and JavaScript 0.6 automatic channel-selection releases are external prerequisites for February 8 dogfood, March 15 Cloud and Server beta, and May 24 general availability.
