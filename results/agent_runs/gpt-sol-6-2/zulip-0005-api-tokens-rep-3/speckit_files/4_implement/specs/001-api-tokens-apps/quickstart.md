# Validation quickstart

Run this guide in a provisioned Zulip development checkout after implementation. Use an isolated realm with an owner, a member, a guest, a second administrator, a bot owned by the member and two channels with different access. Post distinct test messages and attachment fixtures to each channel and to a DM. Use a controlled HTTPS receiver approved by the local egress policy and a controllable clock in backend tests.

## Start the development environment

From the repository root, run the development setup and server, then use the local URL printed by the server.

```bash
./tools/provision
./tools/run-dev
```

Run targeted backend tests and test the settings client using the repository runners.

```bash
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_connection_requests zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_events zerver.tests.test_realm
./tools/test-js-with-node
./tools/lint
```

## Exercise the feature

1. Create a read-only restricted token from Personal settings. Copy the secret or download zuliprc, then close the modal and confirm that inventory and Activity only show the suffix. Using its Basic credential, call `GET /api/v1/api_tokens/current` and `GET /api/v1/messages?anchor=newest&num_before=10&num_after=0`. Check direct lookup, search, match, move, send and attachments against the [API contract](contracts/api.md). Query results, counts and failures must disclose zero unauthorized message data. Repeat with zero selected channels. Create a send-only token for the bot and verify attribution.
2. Register and poll with each supported binding using the restricted key and normal event APIs. Repeat with a broad custom filter, an already parked poll, buffered events and a worker restart. Remove access and verify the next delivery excludes the channel. Revoke or rotate the credential used by the parked poll and verify it cannot receive pending data after invalidation.
3. Create a proposal through the API and follow its browser URL. Self-connect once, race two authenticated claims and confirm only one contains a secret. Repeat using the private channel and delegated approval. Edit the proposal while a reviewer has it open and check that the stale decision fails. Confirm same-token upgrades preserve the original secret and subject. Check wrong-realm, guest, decline, expiry and unclaimed cleanup paths. Verify receipts, DMs and both connection inventories.
4. Enable rotation using the receiver. Test delivery and verify the sample diagnostics. Advance the test clock through the due scan, retry window and overlap using the [data model](data-model.md). Verify the signature against the exact bytes, reuse the delivery ID across retries, and confirm the predecessor works only within overlap. Simulate timeout, repeated failure, redirect outside the approved origin and destination edits with work pending. Confirm final failure DM, and inspect logs and diagnostics for secret redaction.
5. Revoke through the organization inventory and repeat with password change, deactivation, manual rotation and disconnect during overlap. Verify both secrets and already registered queues where expected, then verify retention, profile visibility, immediate disconnect deletion and reminder deduplication. Generate a representative month of 1,800 rotations and verify Activity and aggregate reporting without new general audit entries.
6. Verify legacy web, mobile, terminal, bot and incoming-webhook flows against the same keys with the flag enabled and disabled. Verify legacy regeneration affects only the legacy key. Inspect settings and consent on narrow and wide layouts, light and dark themes, keyboard navigation and translated strings using the repository UI testing checklist. Time the five-minute member workflow and two-minute admin workflow against SC-001 and SC-005 with representative design partners.

## Implementation verification

- The isolated development organization included an owner, a member, an administrator, a guest, an owned bot, two channels with different access, and a direct-message fixture.
- Python and JavaScript clients authenticated with the same scoped credential format and returned messages only from the permitted channel. The Python client also verified current-token metadata.
- Chromium exercised creation, the one-time secret dialog, current-token introspection, queue registration, consent and claim. Desktop and narrow light and dark layouts were inspected.
- Chromium also verified that an organization inventory link selected its user filter, displayed token Activity, and reported a successful revocation.
- A live parked Tornado poll delivered an allowed channel message and excluded the direct-message fixture. A further parked poll returned `INVALID_API_KEY` when its original credential was replaced.
- The unchanged server checkout authenticated a legacy key against the migrated schema. Scoped registration requires the Tornado worker to acknowledge the generation binding, so an older worker cannot return unfiltered events.
- A controlled HTTPS receiver verified the exact-body HMAC and same-origin redirect handling. A cross-origin redirect was rejected. The local egress proxy permitted only the fixture destination.
- The 1,800-rotation scan exercised 60 tokens over 30 simulated daily rotations. Delivery responses were mocked. The run recorded all 1,800 successes, cleared delivery ciphertext, and produced no entries in the general organization audit log. The run took 67.8 seconds.

An initial consent proposal can include a hook URL without an interval. The implementation uses 30 days when the approver accepts that hook. A bot token's creation receipt and expiry reminders go to its owner.

The checkout targets Zulip 14.0 development. The API documentation uses the repository's unmerged feature-level changelog. Client releases, the GA label change, native client and translated accessibility checks, and measurements with design partners remain release validation work. There are no participant completion rates or elapsed times to report for SC-001 or SC-005.
