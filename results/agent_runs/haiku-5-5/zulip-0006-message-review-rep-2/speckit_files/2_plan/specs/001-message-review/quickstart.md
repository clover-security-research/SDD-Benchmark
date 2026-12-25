# Quickstart: Message Review validation

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide runs the feature end to end in a development server. It does not repeat implementation detail; see the contracts and data model for that.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). If the tool reports the environment is out of date, run `./tools/provision`; do not skip the check (AGENTS.md).
- If the environment runs in a container, run every command inside it (for example `vagrant ssh -c 'cd ~/zulip && ...'`).
- The feature branch checked out, with migrations applied (`./tools/provision` runs them).
- Optional for scenario 7: a small local HTTP service that returns `approve`, `reject` or `review` (see `contracts/classifier-http.md`).

## Setup

```bash
# Start the development server
./tools/run-dev

# Run the review backend tests
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_review_classifier zerver.tests.test_message_review_settings

# Run the web logic tests
./tools/test-js-with-node
```

In the development server, create these users in the development organization: one guest, one new member (account created today), one full member who has been around for a while, and one reviewer who will be a member of the channel's review group.

Create a channel `cs201-section-4`, set its review group to the reviewer's group, and set the review policy to `guests`.

## Scenarios

Each scenario maps to a user story in the spec. Expected results are in the table after each.

### 1. Turn on review for a channel (US1)

1. As a channel administrator, open the channel's Review section and set the policy to `guests`.
2. As the guest, send one message to the channel. As a full member, send another.

| Check | Expected |
|---|---|
| Guest's message | Not in the channel feed for other users. Shows "Waiting for review" for the guest. |
| Full member's message | Posted immediately to the channel. |

3. As an organization member who is not an administrator, try to set the review group to nobody while the policy is `guests`. Expected: refused with an explanation.

### 2. Sender edits and withdraws (US2)

1. As the guest, edit the held message twice. Confirm the label remains "Waiting for review".
2. In the reviewer's queue, confirm the latest content is shown (SC-003: within 5 seconds).
3. As the guest, withdraw with "Restore to compose box". Expected: text returns to compose; no one else sees the message.

### 3. Reviewer works the queue (US3)

1. As the reviewer, open the Review queue from the left sidebar. Confirm the count matches the held items.
2. Claim an item. Confirm the guest now sees "In review" and other reviewers see the claimer.
3. Approve it. Expected: posted to the channel with the original send time; the guest sees an ordinary message.
4. Reject another with a reason. Expected: the guest sees "Your message to #cs201-section-4 was not approved" and the reason; no one else sees it.

### 4. Email one-click actions without sign-in (US4)

1. Hold a message. Open the reviewer email (development email is written to the console or to the configured outbox; see `docs/subsystems/email.md`).
2. Open the Approve link in a private browser window. Expected: page shows the message; POST action approves it and reports "Approved — delivered to ...".
3. Open the same link again. Expected: shows the first decision, who and when, with no action that changes it.

### 5. Trust a sender (US5)

1. Approve & trust a held message from a sender who is not in the skip-review group.
2. Send another message from that sender to the channel. Expected: posted immediately.
3. Confirm the group "cs201-section-4 trusted senders" exists and contains the sender.
4. Send from the same sender to a second channel with review on. Expected: held there.

### 6. Hand-off (US6)

1. As reviewer 1, claim an item in channel A. Hand it to reviewer 2, who reviews channel B only.
2. As reviewer 2, confirm the item is in the queue as claimed by them, with the note.
3. Approve it as reviewer 2.

### 7. Classifier (US7)

1. Set the channel's classifier URL to the test service. Send two messages that the service answers with `approve` and `review`.
2. Expected: the first is posted automatically and recorded as resolved by the classifier; the second waits with the reason.
3. Stop the test service and send another message. Expected: the item stays pending with a connection error shown after the retry.

### 8. Test a classifier (US8)

1. As an administrator, press Test on the channel's classifier setting. Expected: status, time and body preview shown.

### 9. Notifications (US9)

1. With items unclaimed, confirm the Review queue count increases without reload.
2. Confirm any push or digest contains only counts and channel names, not content (digest content is allowed in the email body as the spec requires; push is not).

## Validation checklist

- [ ] No held message appears in search, unread counts, or recent conversations for anyone but the sender and reviewers (SC-002).
- [ ] Rejected messages stay invisible to everyone else (SC-002).
- [ ] A trusted sender's next message posts without review (SC-005).
- [ ] Existing channels with policy `off` behave as before (SC-008).
- [ ] UI checked in light and dark themes at narrow widths, with the visual test skill (`.claude/skills/visual-test/SKILL.md`).

## Troubleshooting

- A message is not held: check the channel's policy, the sender's role (admins and moderators are never held), and the skip-review group.
- Classifier results missing: check the queue worker is running and the classifier URL is reachable from the server (see `contracts/classifier-http.md`).
