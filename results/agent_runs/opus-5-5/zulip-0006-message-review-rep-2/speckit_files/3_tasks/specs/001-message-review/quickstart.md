# Quickstart: Validating Message Review

**Feature**: `001-message-review` | **Plan**: [plan.md](./plan.md)

This guide describes how to prove the feature works end to end once it is implemented. It does not
contain implementation code. Endpoint shapes are in [contracts/rest-api.md](./contracts/rest-api.md),
events in [contracts/events.md](./contracts/events.md), and fields and states in
[data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). In Vagrant/Docker, run commands inside it.
- Dev server: `./tools/run-dev` (in the background). Dev realm `zulip`, logins from `/devlogin`.
- Migrations applied (`./manage.py migrate`; `run-dev` does this).
- Background processing: `run-dev` starts queue workers. Run the sweeper in another shell:
  `./manage.py process_held_messages` (in production it runs under supervisor).
- Dev users: **iago** (admin), **shiva** (moderator), **hamlet** (member), **polonius** (guest),
  **cordelia** (member). Make hamlet a "new member" by setting the realm's waiting period:
  `./manage.py shell -c "from zerver.models import Realm; r=Realm.objects.get(string_id='zulip'); r.waiting_period_threshold=100000; r.save()"`.

## Automated checks (run first)

```bash
./tools/lint zerver/ web/src/ templates/ analytics/
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_review_classifier \
    zerver.tests.test_message_review_email_links zerver.tests.test_events zerver.tests.test_subs \
    zerver.tests.test_message_send zerver.tests.test_attachments zerver.tests.test_import_export \
    zerver.tests.test_openapi analytics.tests.test_counts
./tools/test-js-with-node
./tools/test-backend --coverage zerver.tests.test_message_review   # new modules must be 100% covered
./tools/test-migrations
```

Expected: all pass. `test_events` includes `check_held_messages_add/update/remove` and
`check_held_message_counts_update` for every action, and `test_openapi` validates the documented schemas.

### Leak tests (SC-002): must exist and pass

The backend suite must include a test that holds a message containing `@**all**`, a user mention, a group
mention and cordelia's alert word, then asserts that for every non-entitled user:

- `GET /messages` (all narrows, including search for a unique word in the content) returns nothing;
- no `message`, `held_messages`, or `held_message_counts` event with content was queued;
- no missed-message email, digest entry, or push notification was enqueued
  (`mock_queue_publish` / `self.captureOnCommitCallbacks`);
- `UserMessage` has no row for the content;
- the attachment URL returns 403/404.

It then repeats these checks after **reject**, **withdraw** and **expire**. After **approve**, it asserts
the normal notifications fire exactly once.

## Manual end-to-end scenarios

Use two browsers or private windows so you are signed in as two users at once.

### S1: Hold and approve (US1, US9)

1. As iago: *Channel settings* for **#Denmark** → *Permissions* → *Message review*: policy **New members**,
   review group **Moderators**. Save. → *Organization settings → Audit log* (or
   `./manage.py shell`, `RealmAuditLog` with `CHANNEL_PROPERTY_CHANGED`) shows old and new values.
2. As hamlet: send "hello review" to #Denmark > test. → The compose box clears. A *Waiting for review* row
   appears at the bottom of the topic. The API response has `held_message_id` and no `id`.
3. As cordelia (not a reviewer): #Denmark, search `hello review`, Inbox, Recent conversations, unread
   counts → nothing.
4. As shiva: the left sidebar shows **Review queue (1)**. Open it, select the item, and press **Approve**
   (two actions, SC-009).
5. The message appears in #Denmark for cordelia, with hamlet as sender and the original time. hamlet's
   held row disappears. All reviewers' counts go to 0.
6. As hamlet, send a message to a DM or to a channel with policy Off → it is delivered immediately (US1-5).
   As iago, send to #Denmark → it is delivered (US1-6).

### S2: Reject, withdraw, edit, version mismatch (US2, US3)

1. hamlet holds a message mentioning `@**all**`; shiva rejects it with a reason. → hamlet sees "Your message
   to #Denmark was not approved" with the reason. Nobody got a notification (check
   `/devtools/emails` and the dev push log).
2. hamlet holds a message, edits its content and topic in place → shiva's open queue updates live (version
   2, "edited" in history).
3. shiva opens the item (v2). hamlet edits to v3. shiva presses Approve → the error says the message changed,
   the v3 content is shown, and shiva approves again (US3-4).
4. hamlet withdraws a pending item → it disappears for everyone. The web app offers "Restore to compose box".
5. hamlet tries `PATCH /json/held_messages/{id}` on an approved item → `HELD_MESSAGE_NOT_PENDING`.

### S3: Claim, lapse, hand-off, bulk (US4)

1. shiva claims an item → in a second reviewer's window (make cordelia a moderator temporarily), it shows
   "Claimed by Shiva", and cordelia's Approve is refused.
2. Lapse: in `./manage.py shell`, set `claimed_at` back 31 minutes. Within a minute the sweeper releases it
   and both queues update.
3. Hand-off to a user without access to a private channel → refused. Hand-off to an eligible reviewer → it
   appears claimed by them, with the note.
4. Select 3 items and bulk approve. Edit one of them first from another window → the per-item results show
   2 successes and 1 version mismatch.

### S4: Approve & trust (US5)

1. Leave #Denmark's skip-review group as Nobody. shiva → **Approve & trust**. → The group "Denmark trusted
   senders" exists, managed by the channel's administrators, and is the skip-review group. hamlet is a
   member. The audit log has a membership entry with actor shiva.
2. hamlet sends again → delivered immediately.
3. Set the skip-review group to *Moderators* → Approve & trust is no longer offered.

### S5: Email one-click links (US6)

1. Hold a message and wait more than 10 minutes, or run a sweeper iteration with the time mocked
   (`./manage.py process_held_messages --once`). Open `/devtools/emails`. → The reviewer digest has
   Approve/Reject/Open buttons, and hamlet's "waiting for review" email (hamlet is offline) has View/Withdraw.
2. Fetch the Approve link with `curl -s -o /dev/null -w '%{http_code}'` → 200, and the item is still pending.
3. Open the link in a signed-out window → press **Approve** → "Approved — delivered to #Denmark > test". The
   audit log entry has shiva as actor and `via: email`.
4. Open a second reviewer's link for the same item → "Already approved by Shiva at HH:MM".
5. In hamlet's waiting email, change `?action=withdraw` to `?action=approve` → only View/Withdraw are offered.
   A forged POST with `action=approve` is refused.

### S6: Classifier (US7)

1. Start a toy classifier on the host, e.g. a small HTTP server on port 9999 that returns
   `{"verdict":"review","reason":"unsure"}`.
2. As iago: *Organization settings* → classifier URL `http://localhost:9999/` → **Test**. → The status
   code, the elapsed time, "valid verdict", and the body are shown.
3. Hold a message → the item shows "Classifier: review — unsure". Switch the toy server to `approve` and edit
   the message → it is delivered automatically, `via=classifier`.
4. Make the toy server sleep 15 s → the item shows "Timed out after 10 seconds". Return 503 → one retry
   about 30 s later, then an error.
5. Address policy (production-like only, because dev bypasses the proxy): on a test install with Smokescreen,
   set the URL to `http://10.0.0.5/` → Test shows "Address not allowed by this server's outgoing request
   policy" with no body. Add `allow_addresses = 10.0.0.5` under `[http_proxy]` in `/etc/zulip/zulip.conf`,
   run `zulip-puppet-apply`, and Test now reaches it. In the backend tests, this path is covered by mocking
   the proxy refusal.
6. As a channel admin who is not a realm admin (e.g. hamlet as a channel admin of a new channel): the
   classifier URL field and Test are not available, but inherit/off are.

### S7: Lifecycle (FR-027, FR-025, FR-043)

1. Set a pending item's `date_sent` back 15 days → the sweeper expires it, and the sender sees reason "Expired".
2. Set a rejected item's `resolved_at` back 31 days → the sweeper purges `content`/`rendered_content`, and
   its tokens are deleted. The audit record remains.
3. `./manage.py export -r zulip` → the export contains `zerver_heldmessage`. Import into a new realm with
   `./manage.py import`, and held items appear with remapped ids.

### S8: Visual / UI checklist

Follow `.claude/rules/ui-testing.md` and the `/visual-test` skill. Take screenshots of: the feed row
(waiting, in review), the review queue (empty, 1 item, 50+ items, long topic, image attachment), the
reject-reason modal, the hand-off typeahead, the channel settings subsection (admin and non-admin), the
personal notification settings (reviewer and non-reviewer), and the landing page in all states. Check
light and dark themes, a narrow (mobile) width, and a long-string language (e.g. German).

## Done when

All automated checks pass, S1–S8 behave as described, and the leak test exists and passes. Those are the
expected outcomes for SC-002, SC-003 and SC-009, which are verifiable in development. SC-001 and SC-004 through
SC-008 are measured in the beta via the analytics in research R-20.
