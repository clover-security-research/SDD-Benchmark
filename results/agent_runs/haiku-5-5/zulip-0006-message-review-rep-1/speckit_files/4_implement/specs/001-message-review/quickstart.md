# Quickstart: Message Review Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

A validation guide, not an implementation. Use it to check the feature end to end after implementation. Implementation details live in tasks.md and in the code.

## Prerequisites

- A provisioned development environment: `./tools/provision` (do not use `--skip-provision-check`).
- The development server running: `./tools/run-dev`.
- The feature flag enabled for the development realm (research R9).
- Four test users in one organization: a channel administrator, a reviewer (member of the channel's review group), a full member, and a guest. A second channel with a different reviewer is useful for the cross-channel check.
- Optional: a local classifier stub that returns `approve`, `reject`, or `review` by message content (for User Story 9).

## Setup commands

```bash
./tools/provision
./tools/run-dev
```

## Scenario 1: Hold, edit, withdraw (User Stories 1 and 2)

1. As the channel administrator, set the channel's review policy to `guests`.
2. As the guest, send a message to the channel. Expect: the sender sees it marked "Waiting for review" in the feed. Another member sees nothing in the feed, unread counts, search, recent conversations, or inbox.
3. As the guest, edit the held message twice. Expect: the reviewer's queue shows the latest text, and no other member ever sees the earlier text.
4. As the guest, withdraw a second held message. Expect: it disappears for everyone, and the composer offers to restore the text.

Expected: no held content is visible outside the sender and reviewers (FR-042, SC-002).

## Scenario 2: Review loop (User Story 3)

1. As the reviewer, open the Review queue. Expect: the pending item, oldest first, with channel, topic, sender, content and history.
2. Approve one item. Expect: it appears in the channel with the sender as author and the original send time (FR-026).
3. Reject another item with a reason. Expect: only the sender sees "Your message to #channel was not approved" and the reason (FR-029).
4. Select two or more items from one channel and resolve them together (FR-024).

## Scenario 3: Claim and hand-off (User Story 4)

1. Reviewer A claims an item. Expect: reviewer B sees A's name and cannot claim it.
2. A hands the item to reviewer C with a note. Expect: C sees it as claimed by C, and the history shows the hand-off with from, to, and note.
3. Try to hand off to a user who is not a reviewer of any channel. Expect: refused.

## Scenario 4: Approve and trust (User Story 5)

1. As a reviewer with no group-management rights, choose "Approve & trust" on a held message.
2. Send another message from the same sender in the same channel. Expect: it is delivered without being held.

## Scenario 5: One-click email, no session (User Story 6)

1. Trigger a reviewer email for a held message. Open the Approve link in a private browser window with no session.
2. Expect: the result page reads "Approved — delivered to #channel > topic" (FR-044).
3. Open the same link again. Expect: it shows who resolved the item and when, and changes nothing (FR-045).

## Scenario 6: Mentions while held (User Story 8)

1. Hold a message that mentions a user group. Expect: group members are notified at once, with no message text, and the link opens the conversation without showing the held message (FR-041).

## Scenario 7: Classifier (User Story 9), optional

1. Point the organization's classifier address at the local stub. Use the Test action. Expect: status, time taken, and the first 2,000 characters of the response (FR-036).
2. Send three messages that the stub answers `approve`, `reject`, and `review`. Expect: the first is delivered, the second is rejected with the reason, and the third stays in the queue with the reason shown (FR-034).
3. Stop the stub and send a message. Expect: the item stays in the queue with the error shown, and one retry about 30 seconds later (FR-035).

## Automated checks

```bash
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_review_api \
  zerver.tests.test_message_review_email zerver.tests.test_message_review_classifier
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_message_edit \
  zerver.tests.test_channel_permissions zerver.tests.test_message_fetch
./tools/test-js-with-node
./tools/lint
```

Before merging, also run the visual test skill against the queue, the sender's labels, and the one-click page, per `.claude/rules/ui-testing.md`.

## Known limits to verify

- A held message is never visible in public-channel history for non-subscribers (research R1).
- Reviewers never see the sender's approval history in this release (spec Assumptions).
- Mobile behaviour is verified in the mobile repository, not here.
