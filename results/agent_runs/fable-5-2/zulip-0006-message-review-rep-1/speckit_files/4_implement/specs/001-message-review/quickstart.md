# Quickstart: Validating Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) |
**Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide says how to prove the feature works end to end once it is implemented. It contains
no implementation code. Test module and command names are the ones the plan proposes.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`; do not use
  `--skip-provision-check`).
- In `zproject/dev_settings.py` or `zproject/custom_dev_settings.py`:
  `MESSAGE_REVIEW_ENABLED = True`.
- Migrations applied (`./manage.py migrate`), then `./tools/run-dev`.
- Development users of the `zulip` organization: Iago (administrator), Shiva (moderator),
  Hamlet, Othello, Cordelia (members), Polonius (guest). Outgoing email appears at
  `http://localhost:9991/emails`.

## Automated checks

Run these in the background; each takes minutes.

```bash
./tools/lint
./tools/test-backend zerver.tests.test_message_review \
                     zerver.tests.test_message_review_visibility \
                     zerver.tests.test_message_review_email_links \
                     zerver.tests.test_message_review_classifier \
                     zerver.tests.test_message_review_settings
./tools/test-backend zerver.tests.test_events zerver.tests.test_message_send \
                     zerver.tests.test_scheduled_messages zerver.tests.test_upload \
                     zerver.tests.test_subs zerver.tests.test_import_export \
                     zerver.tests.test_openapi zerver.tests.test_migrations
./tools/test-backend --coverage zerver.tests.test_message_review
./tools/test-js-with-node
./tools/test-api
```

Expected: all pass; new server files have complete coverage; the OpenAPI checks accept the new
endpoints and events.

## Scenario 1 — Hold, see, approve, reject (Stories 1 and 6)

1. As Iago: *Channel settings → #Verona → Permissions → Review*. Set **Review policy** to
   *Guests*; leave the review group as it is. Expect it to save, and a second administrator's
   open settings to update live.
2. As Polonius (guest, subscribed to Verona): send "hello" to *Verona > test*.
   - Expect: the message appears in Polonius's feed labelled **Waiting for review**; the
     `POST /messages` response has `held: true` and no `id`
     ([contracts/rest-api.md](./contracts/rest-api.md) §1).
3. As Hamlet (not a reviewer), check *Verona > test*, search for "hello", Recent
   conversations, Inbox and unread counts.
   - Expect: nothing anywhere. `GET /held_messages/<id>/review` as Hamlet returns
     "Invalid held message", the same as for an ID that does not exist.
4. As Iago: the left sidebar shows **Review queue** with count 1. Open it; expect channel,
   topic, sender, time and content. Press **Approve**.
   - Expect: the message appears in *Verona > test* for everyone, from Polonius, with its
     original time; Polonius's label disappears; the queue count is 0.
5. Repeat step 2, then **Reject** with the reason "Please post this in #marketplace".
   - Expect: Polonius gets a Notification Bot message "Your message to #Verona was not
     approved" with the reason and no reviewer name; Hamlet never sees anything.
6. As Hamlet, try `PATCH /streams/<Verona id>` with `review_policy`.
   - Expect: refused. As Iago, try policy *Everyone* with the review group set to nobody:
     refused.
7. Set `MESSAGE_REVIEW_ENABLED = False`, restart: no Review section, nothing is held.

## Scenario 2 — Sender edits and withdraws; stale approval (Story 2)

1. Hold a message as Polonius. As Iago, open the queue (note the content).
2. As Polonius, edit the held message through the normal edit box.
   - Expect: the queue shows the new text without reloading.
3. Using the API as Iago, `POST /held_messages/<id>/resolve` with `action=approve` and the
   **old** `version`.
   - Expect: error `HELD_MESSAGE_VERSION_MISMATCH` with the current item; nothing delivered.
4. As Iago, **Claim**. Expect Polonius's label to read **In review**; release, and it reads
   **Waiting for review** again.
5. As Polonius, **Withdraw**. Expect it to vanish from the feed and the queue, an offer to
   restore the text to the compose box, and approve by ID to fail as already resolved.
6. Send 21 messages as Polonius: the 21st returns `TOO_MANY_HELD_MESSAGES`.

## Scenario 3 — Team work: claim, hand-off, bulk, self-approval (Story 3)

1. Set policy *Everyone* on #Verona and #Denmark; make Hamlet and Cordelia the review group
   of #Verona and Othello the review group of #Denmark.
2. Hold messages from Othello in #Verona. As Hamlet, claim one.
   - Expect: Cordelia sees "claimed by Hamlet" and her approve is refused
     (`HELD_MESSAGE_CLAIMED`).
3. As Hamlet, hand the item to Othello with a note.
   - Expect: refused, because Othello is the sender. Hand it to Cordelia instead: it moves to
     her queue with the note, and History shows the hand-off.
4. Hold a message from Hamlet in #Verona (Hamlet is a reviewer but not exempt under
   *Everyone*). As Hamlet, approve it.
   - Expect: `HELD_MESSAGE_SELF_APPROVAL`. Cordelia can approve it.
5. Select several items and **Approve selected**: expect a per-item result; more than 50
   items is refused.
6. Remove Hamlet from the review group while he holds a claim: the claim ends, the item leaves
   his queue live.
7. Wait 30 minutes (or shorten `MESSAGE_REVIEW_CLAIM_TIMEOUT_MINUTES`) with a claim untouched
   and `./manage.py process_message_review` running: the claim lapses.

## Scenario 4 — Email links without signing in (Story 4)

1. Run `./manage.py process_message_review` (supervisor runs it in production). Hold a message
   in a channel Hamlet reviews.
2. Open `http://localhost:9991/emails`. Expect one reviewer email to Hamlet listing the item
   with **Approve**, **Reject**, **Open**.
3. In a private browser window (no session), open the **Approve** link.
   - Expect: a page showing the message and a confirm button. Check the database or the queue:
     nothing has changed yet.
4. Fetch the same URL with `curl`. Expect no change (a scanner opening the link does nothing).
5. Press **Approve** on the page. Expect "Approved — delivered to #channel > topic"; the
   audit log and History show Hamlet as the actor, via email.
6. Open the link again: "Already approved at …", no content.
7. Hold another message, wait for the sender's email (shorten
   `MESSAGE_REVIEW_SENDER_EMAIL_DELAY_MINUTES`; the sender must be offline). Take the sender's
   link and POST `action=approve` to it.
   - Expect: HTTP 403, nothing changes. Appending `?intent=approve` also changes nothing.
8. Remove Hamlet from the review group, then use one of his earlier links: "no longer valid",
   message not shown.
9. Turn off *Allow message content in email notifications* for the organization: the next
   reviewer email has no message content.

## Scenario 5 — Approve & trust (Story 5)

1. With no skip-review group on #Verona, hold a message from Othello; as Hamlet choose
   **Approve & trust**.
   - Expect: a group "Verona trusted senders" exists, managed by the channel's
     administrators, containing Othello, and is the channel's skip-review group. The audit log
     records the membership change by Hamlet.
2. As Othello, post again in #Verona: delivered at once. Post in #Denmark: still held.
3. Set #Verona's skip-review group to *Moderators*: **Approve & trust** is not offered, and
   the API returns `HELD_MESSAGE_TRUST_NOT_ALLOWED`.
4. Set it to an ordinary group Hamlet cannot add members to: not offered, API refused.
5. Hand an item to a person who does not review #Verona: they can approve or reject, and
   Approve & trust is not offered.

## Scenario 6 — Classifier (Story 7)

1. Start a small local HTTP service that returns a chosen verdict (the test suite uses mocked
   responses; for manual testing any stub that answers the contract in
   [contracts/classifier-webhook.md](./contracts/classifier-webhook.md) will do). The
   development server does not use the outgoing proxy, so a local address is reachable in
   development only.
2. As Iago, enter the address in the channel's Review section and press **Test**.
   - Expect: status code, time taken and the start of the response.
3. Hold messages with the stub answering `approve`, `reject`, `review` (with a reason), HTTP
   500, invalid JSON, and a 15 second delay in turn.
   - Expect respectively: delivered and recorded as resolved by the classifier; rejected and
     the sender told without the reason; stays queued with the reason shown; stays queued with
     the error shown after one retry; stays queued with the error; stays queued with a timeout
     error. Never approved on failure.
4. Edit a held message as its sender: a second request with the next `version` arrives.
5. As Hamlet (a member who cannot configure the channel), `GET
   /streams/<id>/review_classifier`: refused; the address is in no `/register` or event payload.
6. On a production-like install (Smokescreen running), set the address to
   `http://127.0.0.1:9991/` and to `http://169.254.169.254/`: Test reports "Destination not
   allowed" and nothing reaches the address. After the server administrator adds the address
   to `http_proxy.allow_addresses`, it works.

## Scenario 7 — Automatic outcomes

| Do | Expect |
|----|--------|
| Deactivate a user with waiting messages | They are rejected with "Sender deactivated"; nothing delivered |
| Archive a channel with waiting messages | They are rejected with "Channel archived" |
| Restrict posting so the sender may no longer post, then approve | `HELD_MESSAGE_NOT_DELIVERABLE` with the reason; reject still works |
| Leave an item 14 days (shorten `MESSAGE_REVIEW_EXPIRY_DAYS`) | Rejected with "Expired"; sender informed |
| Wait 30 more days (shorten the retention setting) | Content and attachments of the rejected item are gone; history remains |
| Hold a message with `@**all**` and an attachment | Nobody is notified; a non-reviewer gets 403 for the file URL; after approval, mentions notify and the file opens for channel members |
| Schedule a message as a guest for a reviewed channel | Held when it comes due |

## Visual checks

For every web change follow `.claude/rules/ui-testing.md` and use the `visual-test` skill:
Review queue (empty, one item, many, claimed by self and by others, classifier error), held
rows in the message feed, the Review section of channel settings, the email action pages on a
phone-width viewport, light and dark themes, and a long-translation language.
