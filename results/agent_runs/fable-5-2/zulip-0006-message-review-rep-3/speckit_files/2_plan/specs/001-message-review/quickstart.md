# Quickstart: validating Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

How to prove the feature works once it is implemented. It contains no implementation; file names of tests are the ones the plan proposes.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`; never `--skip-provision-check`).
- Migrations applied (provision does this; otherwise `./manage.py migrate`).
- The development database's users in the `zulip` organization: Iago (administrator), Shiva (moderator), Hamlet and Othello (members), Polonius (guest).

## Setup

```bash
./tools/run-dev                      # web app at http://localhost:9991, emails at /emails
```

Turn review on for the organization (operator switch, FR-053):

```bash
./manage.py shell -c "
from zerver.models import Realm
from zerver.actions.realm_settings import do_change_realm_message_review_enabled
realm = Realm.objects.get(string_id='zulip')
do_change_realm_message_review_enabled(realm, True, acting_user=None)
"
```

(`do_change_realm_message_review_enabled` is the dedicated action this feature adds; the switch is deliberately not one of the properties that `PATCH /realm` accepts.)

For the timed scenarios, run the periodic job by hand instead of waiting:

```bash
./manage.py process_held_messages --once
```

## Automated checks

Run these before each commit that touches the corresponding area (`AGENTS.md`, "Testing Requirements").

```bash
./tools/lint                                             # includes mypy and TypeScript checks
./tools/test-backend zerver.tests.test_message_review    # hold decision, access, resolve, claims, hand-off, trust
./tools/test-backend zerver.tests.test_held_message_email_links
./tools/test-backend zerver.tests.test_message_review_classifier
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_message_edit \
    zerver.tests.test_scheduled_messages zerver.tests.test_email_mirror \
    zerver.tests.test_upload zerver.tests.test_subs zerver.tests.test_import_export
./tools/test-backend --coverage                          # before finishing; new files at 100%
./tools/test-js-with-node
./tools/test-api
./tools/test-migrations
```

Expected: all pass; `zerver/lib/message_review.py`, `zerver/actions/held_messages.py` and the new views have complete coverage.

## Scenarios

Each scenario names what must be observed. "Nobody else" always means: check as Othello (a member who is neither sender nor reviewer) in the channel feed, search, recent conversations, inbox, unread counts, `GET /messages`, `GET /held_messages`, `GET /held_messages/{id}` and the attachment URL.

### 1. Hold, approve, reject (User Story 1)

1. As Iago, in #Verona → Channel settings → Permissions → **Review**: policy **Guests**, review group Shiva.
2. As Polonius, send "question one" to #Verona with an uploaded file.
   - The send succeeds; Polonius sees the message labelled **Waiting for review**.
   - Nobody else sees the message, a changed unread count, or the file (the file URL gives the normal "not found/forbidden" answer).
   - As Hamlet, a message to #Verona is delivered immediately.
3. As Shiva, open the review queue; the item shows channel, topic, sender, time, content and file. Approve.
   - The message appears for everyone in #Verona, from Polonius, with the original time; notifications go out now.
4. Polonius sends "question two" mentioning @**Othello**; Shiva rejects with "Please ask in #licensing".
   - Othello was never notified. Polonius gets a Notification Bot message with the reason and no reviewer name. Nobody else ever sees the message.
5. As Othello: `curl -u othello… /api/v1/held_messages/<id>` and `/resolve` → "Invalid held message ID", identical to the answer for an ID that does not exist.
6. Set #Verona's posting permission so that guests cannot post; Polonius's send fails with today's error and no held message is created.

### 2. Sender edits and withdraws (User Story 2)

1. Polonius sends, then edits the held message; Shiva's open queue shows the new text without reloading.
2. Shiva opens an item; Polonius edits it; Shiva presses Approve → refused, the new version is shown, a second Approve works.
3. Polonius withdraws another item → gone from Shiva's queue, text back in Polonius's compose box, `resolve` on it fails.
4. Shiva claims an item → Polonius's label becomes **In review** with no name; release → **Waiting for review**.
5. Polonius logs out; move the item's send time back 15 minutes or wait, run the periodic job → exactly one email at `/emails` with View and Withdraw links; a second run sends nothing.

### 3. Team work (User Story 3)

1. Make Shiva and Hamlet reviewers of #Verona, Shiva only of #Denmark; hold items in both.
2. Each queue lists only that reviewer's channels, oldest first.
3. Shiva claims a #Verona item → Hamlet sees "claimed by Shiva" and his `resolve` fails with `HELD_MESSAGE_CLAIMED`.
4. Hamlet tries to claim a #Denmark item → "Invalid held message ID".
5. Shiva hands a #Denmark item to Hamlet with a note → it appears in Hamlet's queue with the note; Hamlet can approve or reject it but **Approve & trust** is not offered and is refused by the API. Hand-off to Polonius when Polonius is the sender → refused.
6. Let a claim pass 30 minutes (or shorten the setting), run the periodic job → unclaimed again.
7. Select several items including one that was edited meanwhile → bulk approve reports per-item results; the others are delivered.
8. As Iago (not a reviewer): release a claim via `GET /realm/held_message_claims` and `DELETE …/claim` → succeeds; `GET /held_messages/<id>` still fails for Iago.

### 4. Settings (User Story 4)

1. As Hamlet (not a channel administrator): `PATCH /streams/<id>` with `review_policy` → refused.
2. As Iago, on a private channel Iago is not subscribed to: changing `review_policy` or the review group → "Channel content access is required."
3. Policy on with review group Nobody → refused with an explanation.
4. Policy **New members** with `waiting_period_threshold` 3: a member who joined today is held, Hamlet is not.
5. Skip-review group containing Polonius, policy **Everyone** → Polonius is delivered immediately.
6. Every change appears in the audit log with old and new value (`RealmAuditLog`).

### 5. Trust (User Story 5)

1. Shiva chooses **Approve & trust** on Polonius's item in #Verona → delivered; Polonius's next message to #Verona is not held; in #Denmark (also reviewed) it is held.
2. With the skip-review group set to an existing group, Approve & trust leaves that group's membership unchanged (check the group's members and `USER_GROUP_*` audit entries: none).
3. Iago removes Polonius from #Verona's trusted senders → next message held. Audit log has both trust entries.

### 6. Email links (User Story 6)

1. Hold an item; run the periodic job; open Shiva's email at `/emails`.
2. `curl` the Approve link (a plain `GET`, as a scanner would) → page returned, item still pending.
3. In a private browser window with no session: open the Approve link, choose Confirm → delivered; audit entry has Shiva as actor and `via: email`.
4. Open the same link again, and Hamlet's link for the same item → "Already approved by Shiva at …", no content.
5. Take the link from the sender's "waiting" email and add `?action=approve`, then `POST` `action=approve` to it → refused; only view and withdraw work.
6. Remove Shiva from the review group, then use an older link of Shiva's → "This link is no longer valid", same page as for a random token.
7. Edit the item after the email was sent, then confirm from a page loaded before the edit → not applied, new version shown.

### 7. Classifier (User Story 7)

Use a small local HTTP server that answers with a configurable verdict (the development environment has no outgoing proxy, so local addresses are reachable there; production behaviour is covered by the automated tests with a mocked session).

1. Set the channel's classifier to the test server. Verdict `approve` → delivered, recorded as decided by the classifier; `reject` → rejected; `review` → stays, reason shown as plain text (try a reason containing `<b>` and Markdown: shown literally).
2. Edit a held item while the server delays its answer → the late verdict for version 1 is ignored; version 2 is classified.
3. Stop the server → after the retry the item shows "classifier failed" and is still reviewable.
4. **Test** button → status, duration and the start of the response; repeated quickly → rate limited.
5. Automated test only: with production settings and the proxy refusing the destination, saving, testing and calling `http://127.0.0.1/…`, `http://169.254.169.254/…` and a 302 redirect to them make no request and report "destination not allowed" / classifier failure.
6. On a private channel, with an organization default set by Iago, the channel does not use it until someone with content access selects it.

### 8. Other routes (FR-034, research R2)

As Polonius with policy **Guests** on #Verona, each of these must be held or refused, never delivered unreviewed: a scheduled message when it comes due; an email to #Verona's channel email address generated by Polonius; a message from a bot Polonius owns, including through an incoming webhook URL; editing an already approved message; renaming a topic; moving a message from another channel into #Verona; adding a poll option to his approved poll.

## UI checks

For every web change follow `.claude/rules/ui-testing.md` and use the `visual-test` skill: light and dark theme, narrow widths, long channel and topic names, long content, a non-English language, and the empty queue.
