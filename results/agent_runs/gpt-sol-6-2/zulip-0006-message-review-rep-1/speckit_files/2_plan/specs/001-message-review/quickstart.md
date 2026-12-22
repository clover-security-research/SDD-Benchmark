# Validation guide — Message Review

Run after implementation in a provisioned Zulip development checkout. Use a local organization with an admin, two channel reviewers, a guest, members on both sides of the configured age threshold, a bot with a known owner and an ordinary subscriber. Create two review-enabled channels, including a private channel inaccessible to the second reviewer. Give that reviewer authority in the other channel. Use separate sessions for each actor, a signed-out browser, a supported mobile client, the development mail viewer and an operator-approved local classifier fixture.

From the repository root:

```sh
./tools/provision
./tools/run-dev
```

Open the development URL printed by the server and use the dev login accounts. Run the following in a separate shell after the feature tests have been added. The first test module is the planned review regression suite.

```sh
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_events
./tools/test-js-with-node
./tools/test-js-with-puppeteer
./tools/lint
```

Use a controlled clock in backend integration tests for deadline and retry cases. See the [client contract](contracts/client.md), [external contracts](contracts/services.md) and [data model](data-model.md) for expected request and state details.

| Scenario | Procedure and expected outcome |
|---|---|
| Eligibility and legacy compatibility | Configure each policy and send from the guest, six-day and seven-day members, privileged users, a selected-group member and the bot. Confirm expected holds, exempt delivery and ordinary permission errors. Test legacy calls and quota exhaustion concurrently at 19 pending, then verify exempt delivery at the cap. Repeat for scheduled and integration-originated posts. |
| Privacy and approved delivery | Submit a topic with an upload, mentions and an alert word. As the unrelated subscriber, check message fetches, feeds, Inbox, Recent conversations, unread counts, history/search, digest/push and media/thumbnail access. Expect no pending trace. Edit before approval, confirm sender and reviewer update live, then approve. Confirm one ordinary message with original identity/time, current attachments and normal notifications. Reply, react, edit, move and delete it as permitted. |
| Claims and resolution races | Claim concurrently as two reviewers. Hand off to the private-channel outsider and verify item, note and media access only for that item. Release, expire and remove eligibility in separate runs, verifying immediate denial and queue convergence. Race approve/reject/withdraw/expiry with controlled synchronization. Verify one terminal transition and stale versions refused. Test archive or permission loss before approval and verify no delivery. |
| Batch, trust and withdrawal | Submit 50 mixed-channel decisions with at least one stale or ineligible item and confirm 50 definitive results. Exercise channel group creation, existing shared group scope, and system-group unavailability. Withdraw and restore into compose, checking that withdrawal alone leaves the draft count unchanged. |
| Signed-out email and notifications | With opt-in reviewer preferences, verify digest content, metadata-only push, and per-type throttling. Verify the sender waiting email after continuous offline time and suppression after intervening activity. Preview links, confirm from a signed-out phone, then replay and try changed revisions or eligibility. Expect no mutation from preview and no content after terminal state. Check audit attribution. |
| Classifier and retention | Run synthetic Test, then exercise approve, reject, review, malformed output, timeout, one retry for connection failure or 5xx, superseded results and configuration changes. Compare queue state and recorded attempt count. At day 14 verify expiry despite edits and claims. At 30 days after expiry or rejection verify all content copies are purged and authorized audit metadata remains. |
| Client and rollout | Compare initial REST and event registration state, reconnect after missed changes, and confirm revoked items are evicted. Exercise the supported mobile queue and signed-out approval on a phone. Check web keyboard/focus, light/dark themes, responsive layouts and localized strings. Test Cloud gates on each boundary, self-hosted availability and the open-signup #general suggestion. Verify posted-message reporting and direct-message behavior. |

Review audit entries for settings and trust updates, test analytics aggregates against known fixtures, and use partner working hours, the 30-day moderator-deletion follow-up and mobile first-attempt sessions for the GA success measures.
