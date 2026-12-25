# Quickstart: validating Message Review

How to prove the feature works end to end in the Zulip development
environment. Interfaces are in [contracts/](./contracts/), entities in
[data-model.md](./data-model.md). This is a validation guide, not an
implementation guide.

## Prerequisites

- A provisioned development environment (`./tools/provision`); if a tool
  reports that provision is outdated, run it again rather than skipping
  the check.
- Development users in the `zulip` realm: Iago (administrator), Shiva
  (moderator), Hamlet and Cordelia (members), Polonius (guest).
- Feature switched on for the dev realm:

  ```bash
  # zproject/dev_settings.py sets MESSAGE_REVIEW_ENABLED = True
  ./manage.py change_realm_message_review -r zulip --enable
  ```

- `./tools/run-dev` running; it also runs the `process_held_messages` loop
  and the `message_review_classifier` queue worker. Outgoing email appears
  at `http://localhost:9991/emails`.

## Automated checks

Run these before and after each commit that touches the area:

```bash
./tools/lint zerver/ web/src/ web/templates/
./tools/test-backend zerver.tests.test_message_review \
    zerver.tests.test_message_review_queue \
    zerver.tests.test_message_review_email_actions \
    zerver.tests.test_message_review_classifier \
    zerver.tests.test_message_review_visibility
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_message_edit \
    zerver.tests.test_scheduled_messages zerver.tests.test_email_mirror \
    zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_subs \
    zerver.tests.test_attachments zerver.tests.test_import_export
./tools/test-js-with-node
./tools/test-migrations
./tools/test-api
```

Expected: all pass; `test-backend --coverage` reports full coverage for the
new backend files; `test_events` validates every new event against its
schema; `test_openapi` validates every new endpoint.

`zerver.tests.test_message_review_visibility` is the SC-002 suite: for one
held and one rejected message it asserts, for a subscriber who is neither
sender nor reviewer, that nothing appears in `GET /messages` (every narrow
including search), `/register` unread data, topic lists, the event queue,
missed-message email and push queues, attachment download, and a realm
export.

## Scenario 1 — hold, approve, reject (User Story 1)

1. As Iago: channel settings for **#Verona → Permissions → Review**. Set
   policy **Guests**, review group **Shiva**. Save.
   *Expect*: saved; the section shows "No classifier".
2. As Polonius (guest), send "hello" to #Verona > test.
   *Expect*: compose clears; the message shows in the conversation with
   **Waiting for review**.
3. As Hamlet, open #Verona > test, search for "hello", check Inbox and
   Recent conversations.
   *Expect*: nothing; no unread count; no notification.
4. As Shiva, open **Review queue** from the left sidebar (count 1).
   Approve.
   *Expect*: Hamlet now sees "hello" from Polonius with the original time;
   Polonius's label disappears; the count is 0.
5. Repeat step 2 with "buy stuff"; as Shiva, reject with reason
   "Please ask in #sales".
   *Expect*: Polonius sees "Your message to #Verona was not approved" with
   the reason; Hamlet never sees it.
6. As Hamlet (member, not held under **Guests**), send a message.
   *Expect*: delivered normally.
7. As Hamlet, try `PATCH /json/streams/<id>` with `review_policy`.
   *Expect*: refused.

API check for step 2:

```bash
curl -sS -u polonius@zulip.com:<api_key> http://localhost:9991/api/v1/messages \
  --data-urlencode type=stream --data-urlencode to=Verona \
  --data-urlencode topic=test --data-urlencode content=hello
```

*Expect*: `"code": "MESSAGE_HELD_FOR_REVIEW"` and a `held_message_id`.

## Scenario 2 — sender edits and withdraws (User Story 2)

1. As Polonius, hold a message; with Shiva's queue open, edit it.
   *Expect*: Shiva's queue shows the new text and "edited" without reload.
2. As Shiva, approve from a stale tab (or call approve with the old
   `expected_version`).
   *Expect*: `HELD_MESSAGE_CHANGED`; the new version is shown; nothing
   delivered.
3. As Shiva, claim the item. *Expect*: Polonius's label becomes **In
   review**; after release it returns to **Waiting for review**.
4. As Polonius, withdraw. *Expect*: gone for both; "Restore to compose box"
   offered; `HeldMessage.content` is empty in `./manage.py shell`.
5. As Polonius, send 21 held messages.
   *Expect*: the 21st fails with `HELD_MESSAGE_LIMIT_REACHED`.

## Scenario 3 — shared queue, claims, hand-off, bulk (User Story 3)

1. Make Shiva and Cordelia reviewers of #Verona; Shiva also of #Denmark.
   Hold messages in both.
   *Expect*: Shiva sees one combined list oldest first; Cordelia sees only
   #Verona items; Hamlet has no Review queue entry.
2. Shiva claims an item; Cordelia tries to approve it.
   *Expect*: `HELD_MESSAGE_ALREADY_CLAIMED` naming Shiva.
3. Shiva hands a #Denmark item to Cordelia with a note.
   *Expect*: Cordelia sees it claimed by her with the note; **Approve &
   trust** is not offered; History shows the hand-off. Cordelia releases
   it; it disappears from her queue.
4. Shiva tries to hand an item to Polonius (its sender) and to Hamlet (not
   a reviewer). *Expect*: each refused with its reason.
5. Select several items and bulk-approve, including one Cordelia has
   claimed. *Expect*: per-item results; the claimed one reported.
6. In `./manage.py shell`, set a claim's `claim_expires_at` to the past.
   *Expect*: within about 10 seconds it shows as unclaimed.
7. As Iago (not a reviewer), `GET /json/held_messages/claims` and release
   one. *Expect*: works; the response has no content; `GET
   /json/held_messages/<id>/review` as Iago fails.

## Scenario 4 — Approve & trust (User Story 4)

1. #Verona has no skip-review group. As Shiva, **Approve & trust** a
   message from Polonius.
   *Expect*: delivered; a group "Verona trusted senders" exists with
   Polonius; the channel's skip-review group is that group.
2. As Polonius, send again to #Verona. *Expect*: not held.
3. As Iago, set the skip-review group to **Moderators**.
   *Expect*: Approve & trust is not offered to Shiva, and
   `approve` with `trust_sender=true` returns
   `HELD_MESSAGE_TRUST_NOT_PERMITTED` and delivers nothing.
4. Pre-create a group named "Denmark trusted senders", then Approve &
   trust in #Denmark. *Expect*: a new group "Denmark trusted senders (2)";
   the pre-existing group is untouched.
5. *Expect*: `RealmAuditLog` has the membership addition with
   `acting_user` Shiva.

## Scenario 5 — email actions (User Story 5)

1. Hold a message from Polonius; wait for the digest (or run
   `./manage.py process_held_messages --once --ignore-digest-interval`).
   Open `http://localhost:9991/emails`.
   *Expect*: one email to Shiva with Approve / Reject / Open per item.
2. Open the Approve link in a private window (no session).
   *Expect*: a confirmation page with the current content; **nothing has
   changed** (item still pending). Fetch the same URL with `curl` several
   times: still pending.
3. Confirm. *Expect*: delivered; the page says where; History shows
   "approved via email" by Shiva; Polonius sees no reviewer name.
4. Open the link again. *Expect*: "Already approved … at HH:MM", no
   content.
5. Take the link from Polonius's "waiting for review" email and POST
   `action=approve` to it.
   *Expect*: refused; item unchanged. Change `?action=withdraw` to
   `?action=approve` on GET: the page offers only View/Withdraw.
6. Remove Shiva from the review group; use an older reviewer link.
   *Expect*: "This link no longer works."
7. Edit the held message after the digest was sent; follow Approve.
   *Expect*: the page shows the new version with an "edited" notice.
8. Turn off "Include message content in email notifications" for the
   organization; trigger emails.
   *Expect*: no content; buttons open the web app sign-in.
9. Inspect response headers of the page.
   *Expect*: `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.

## Scenario 6 — classifier (User Story 6)

1. Start the sample classifier used by the tests:

   ```bash
   ./tools/message-review-test-classifier --port 9996
   ```

   It answers `approve` / `reject` / `review` when the content contains
   "ok" / "spam" / anything else, and fails when it contains "boom".
   In dev, `MESSAGE_REVIEW_CLASSIFIER_INTERNAL_HOSTS = ["localhost"]`.
2. In #Verona's Review section set the classifier URL to
   `http://localhost:9996/classify`; press **Test**.
   *Expect*: success, status 200, time, start of the answer as plain text.
3. Send held messages "ok", "spam", "hmm", "boom".
   *Expect*: delivered; rejected; in queue with verdict and reason; in
   queue with "Classifier failed" after one retry about 30 seconds later.
   History shows `classified` entries; resolutions show route
   "classifier".
4. Claim an item, then edit it as the sender to "ok".
   *Expect*: the verdict is shown, the item is not auto-approved.
5. Set the URL to `http://169.254.169.254/latest/meta-data/` and to
   `http://10.0.0.5/`; press Test or Save.
   *Expect*: refused with an explanation; the sample classifier's log and
   the server log show no outgoing request.
6. Set an organization default classifier as Iago. A public reviewed
   channel shows "Organization default"; a private channel shows "None"
   until a channel administrator with access opts in.

## Scenario 7 — oversight and rollout (User Story 7)

1. `./manage.py shell`: set a pending item's `date_held` 15 days back.
   *Expect*: within 10 seconds it is `EXPIRED`; the sender is told.
2. Set a rejected item's `resolved_at` 31 days back.
   *Expect*: content, topic and attachments deleted; file gone from
   `var/uploads`.
3. *Expect* in **Organization settings → Audit log** (or
   `RealmAuditLog`): settings changes with old/new values; each
   resolution with route; no message content anywhere in `extra_data`.
4. `/stats` as Iago. *Expect*: held per day, median time to resolution,
   approve/reject, classifier and email shares.
5. `./manage.py change_realm_message_review -r zulip --disable`; reload.
   *Expect*: no Review section, no queue entry; Polonius's messages are
   delivered directly; the review API returns "not enabled".

## Visual checks (web app)

Follow `.claude/rules/ui-testing.md` and use the `visual-test` skill for:
the Review section in channel settings (edit and create), the Review queue
overlay (empty, one item, many items, claimed, classifier failed, narrow
width), the held message in the feed (waiting, in review, rejected banner),
and the left sidebar row — each in light and dark themes and with a
right-to-left or long-string language.
