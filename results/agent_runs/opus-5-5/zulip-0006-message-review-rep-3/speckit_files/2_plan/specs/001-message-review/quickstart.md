# Quickstart: Validating Message Review

**Feature**: `001-message-review` | **Plan**: [plan.md](./plan.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/)

This guide lists the runnable checks that show the feature works end to end. It does not
contain implementation code. Endpoint and payload details are in the contracts.

## Prerequisites

- A Zulip development environment (`./tools/provision`, then `./tools/run-dev`), or Vagrant/Docker:
  `vagrant ssh -c 'cd ~/zulip && …'`.
- The dev server at `http://localhost:9991`, with the default `zulip` realm. The dev users
  `iago` (admin), `hamlet` (member), `othello` (member), `polonius` (guest) and
  `shiva` (moderator) are used below.
- Migrations applied (`./manage.py migrate`), which `provision`/`run-dev` handle.
- `run-dev` starts the `process_held_messages` loop and the `message_review_classifier` worker,
  through the dev process list in `tools/run-dev`.
- No feature-flag setup is needed in development: `MESSAGE_REVIEW_ENABLED_REALM_SUBDOMAINS = None`.

## Automated checks (run before each commit)

```bash
./tools/lint                                   # includes mypy + tsc
./tools/test-backend zerver.tests.test_message_review \
    zerver.tests.test_message_review_settings \
    zerver.tests.test_message_review_queue \
    zerver.tests.test_message_review_classifier \
    zerver.tests.test_message_review_links \
    zerver.tests.test_message_review_notifications
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi \
    zerver.tests.test_message_send zerver.tests.test_subs zerver.tests.test_attachments \
    zerver.tests.test_import_export analytics.tests.test_counts
./tools/test-backend --coverage <modules above>   # new files must reach full coverage
./tools/test-js-with-node                       # web/tests/held_messages*, review_queue*
./tools/test-js-with-puppeteer message_review   # end-to-end web flow
./tools/test-migrations                         # migrations are reversible/consistent
```

**Expected**: everything passes, and the coverage tool reports no missing lines in the new
modules.

## Required automated scenarios (mapped to spec)

| # | Scenario | Spec |
|---|---|---|
| 1 | Policy `off`: sends are unchanged, including the response shape apart from `held: false`. | US1 AS1 |
| 2 | The `guests`, `new_members` (threshold 7; accounts aged 3 and 8 days) and `everyone` policies, with exemptions for owner/admin/moderator, the review group, the skip-review group, bots (via owner), and system bots. | US1 AS2–5, FR-006 |
| 3 | **Visibility matrix**: after a hold, a non-reviewer subscriber sees nothing in `GET /messages` (all narrows, including search), unread counts, the register `unread_msgs`, `recent_private`/Inbox data, `message` events, or push/email/missed-message queues. The sender and reviewers see the item only through `held_messages`/`review_queue`. | US1 AS6, FR-010, SC-002 |
| 4 | Approve: exactly one `Message`, sender = the original sender, `date_sent` = the original time, the approved version's content, topic and attachments; mention notifications fire only now. | US1 AS7, US8, FR-025, FR-036 |
| 5 | Reject with a reason: the sender gets a `remove` event with the reason. Afterwards no `Message` exists and nobody was notified. | US1 AS8, US8 AS3 |
| 6 | Expiry after 14 days, the per-user limit (20, then the 21st send fails), no hold when the sender lacks post permission. | US1 AS9–11, FR-016, FR-008 |
| 7 | Settings: permissions, the nobody-group refusals, audit entries with old and new values, `stream/update` events, defaults for new and migrated channels, the threshold-0 UI note. | US2, FR-001–007 |
| 8 | Sender edit (version bump, live `review_queue` update, history), withdraw (restore payload, never delivered), the edit/withdraw refusals for non-senders and non-pending items. | US3, FR-012–014 |
| 9 | Claim, lapse at 30 minutes (time mocked), release by a realm admin vs. others, one-step claim and resolve, hand-off validity (including a private-channel non-member being refused), bulk resolve of 50 vs. 51, and per-item results. | US4, FR-017–022 |
| 10 | **Races**: two resolves, resolve vs. withdraw, resolve vs. classifier, email vs. queue. Exactly one succeeds and the others get `HELD_MESSAGE_NOT_PENDING` naming the winner. Never two `Message`s. | FR-023, SC-010 |
| 11 | Version mismatch is refused (`HELD_MESSAGE_VERSION_MISMATCH`). | FR-020 |
| 12 | Approve & trust: the dedicated group is created and named, its membership is audited, and the next send is delivered. Not offered for system groups, or for existing groups without add-members permission. Trust is per channel. | US5, FR-024 |
| 13 | One-click links: GET changes no state (a scanner simulation); POST approves and the audit log shows the recipient with `via=email`; reopening shows "Already approved by …"; links die when rights are lost; sender links can't approve; tokens are ≥256 bits and only their hash is stored. | US6, FR-037–040 |
| 14 | Reviewer email throttle (≤ 1 per 10 minutes), push payload content-free, settings respected; sender waiting email sent once after 15 minutes of inactivity. | FR-015, FR-034–035 |
| 15 | Classifier (mocked with `responses`): `review` shows the reason, `approve`/`reject` are applied, claimed → not applied, stale version → not applied, 5xx → one retry after 30 s, then the error is shown; timeout → error; proxy refusal → clear Test error; the Test response is truncated to 2,000 characters; only realm admins can set URLs. | US7, FR-029–033 |
| 16 | History events in order; audit entries per resolution; purge after 30 days keeps metadata; withdrawn content cleared immediately; attachment access for sender and reviewers only. | US9, FR-043, edge cases |
| 17 | Sender deactivated, channel archived → auto-reject with a reason; reviewer loses rights → claim released and their tokens are invalid. | Edge cases, FR-027 |
| 18 | Analytics counts and subgroups after a fixture of resolutions; median computation. | FR-044 |

## Manual end-to-end walkthrough (web app)

1. As **iago**, open **#Verona** → *Channel settings* → *Permissions* → *Message review*. Set the
   policy to **Guests**, and leave the review group as the channel administrators plus iago.
   **Expected**: the setting saves, and *Organization settings → Audit log* (or the
   `RealmAuditLog` rows) shows old → new values.
2. As **polonius** (guest, in a second browser), send a message to **#Verona > test**.
   **Expected**: the message appears in polonius's feed with a **Waiting for review** label. As
   **hamlet**, the message is absent from the channel, search, Inbox, Recent conversations and the
   unread counts.
3. As **iago**, the left sidebar shows **Review queue (1)**. Open it, then **Claim**.
   **Expected**: polonius's label changes to **In review** without a reload.
4. As **polonius**, edit the held message.
   **Expected**: iago's queue item updates live. Approving with the stale view is refused with
   "This message was edited; please review the latest version."
5. As **iago**, approve. **Expected**: hamlet sees the message from polonius, with the original
   timestamp, exactly once.
6. Send another message as polonius and reject it with the reason "Please use #off-topic".
   **Expected**: polonius sees "Your message to #Verona was not approved", with the reason.
7. **Email links**: hold a message and wait for the digest, or run
   `./manage.py process_held_messages --once` with time mocked in a test. Then open
   `http://localhost:9991/emails/` (the dev email log). Open the **Approve** link in a private
   window. **Expected**: a confirmation page that changes nothing until **Confirm**; after
   confirming, "Approved — delivered to #Verona > test"; reopening shows "Already approved by Iago
   at …".
8. **Classifier**: run a small local HTTP stub that answers every POST with
   `{"verdict":"review","reason":"contains a link"}`. In development `OutgoingSession` does not use
   the proxy, so `http://localhost:<port>/` works. Set it as the organization classifier and
   press **Test**. **Expected**: the status, time and response body are shown. Hold a message and
   check that the reason appears on the queue item.
9. **Visual checks**: use the `visual-test` skill on the channel settings Review section, the held
   label in the feed, and the Review queue view. Check light and dark themes, a narrow (mobile)
   width, and a long topic or content.

## Documentation checks

- `zerver/openapi/zulip.yaml` documents every endpoint, parameter and event in [contracts/](./contracts/),
  and `./tools/test-backend zerver.tests.test_openapi` passes.
- The `api_docs/unmerged.d/ZF-*.md` changelog entry exists. `API_FEATURE_LEVEL` is not edited
  by hand.
- The help center has a `message-review.mdx` page, and `channel-permissions.mdx` /
  `moderating-open-organizations.mdx` are updated. `docs/production/deployment.md` explains
  `[http_proxy] allow_addresses` for internal classifiers. `./tools/build-help-center` and
  `./tools/test-help-documentation` pass.
