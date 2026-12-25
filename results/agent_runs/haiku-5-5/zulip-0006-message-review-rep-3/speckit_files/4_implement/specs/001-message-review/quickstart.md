# Quickstart: Validate Message Review

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/README.md](contracts/README.md) | **Data**: [data-model.md](data-model.md)

This guide describes how to run the feature end to end in a development environment and what to expect. It does not repeat the implementation.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). If the tool reports that provision is outdated, run `./tools/provision` again; do not skip the check.
- Run commands inside the development container if the environment uses one (see AGENTS.md).
- Branch `001-message-review` checked out.
- The `MESSAGE_REVIEW_ENABLED` server setting turned on for the development server. It is off by default.
- Test users: one channel administrator, one reviewer who reviews channels A and B, one new member (account younger than the realm's `waiting_period_threshold`), and one established member.
- For classifier scenarios: a local test classifier that returns `approve`, `reject` or `review` depending on the message text. Its address must be reachable under the development proxy setting (see research R-5).

## 1. Start the development server

```bash
./tools/run-dev
```

Enable the feature for the development server by setting `MESSAGE_REVIEW_ENABLED = True` in the development settings (default is `False`, per research R-8), then reload.

## 2. Configure review on a channel (Story 9)

1. Sign in as the channel administrator.
2. Open channel settings, then Permissions, then Review.
3. Set the policy to "new members". Choose a review group with at least one user.
4. Save.

Expected: the settings persist after reload. An audit entry exists with old and new values, and the review group is required before saving a non-off policy. Confirm in the organization's audit log.

## 3. Hold and deliver (Story 1)

1. As the new member, post in channel A.
2. As the established member, post in channel A.
3. As another member who is not a reviewer, watch the channel.

Expected:
- The new member's message shows *Waiting for review* only in their own feed.
- No other member sees it. Its content is not in search or unread counts.
- The established member's message is delivered immediately.

## 4. Edit and withdraw (Story 2)

1. As the new member, edit the held message twice.
2. Open the reviewer queue as the reviewer.

Expected: the queue shows the latest text without a page reload, within 5 seconds (SC-005).

3. Post a second held message and withdraw it.

Expected: nobody else can see it, and the sender is offered *Restore to compose box*.

## 5. Review queue across channels (Story 3)

1. Hold one message in channel A and one in channel B.
2. As the reviewer, open the Review queue.
3. Claim the first item. Confirm the sender label changes to *In review*.
4. From a second reviewer's session, try to approve the claimed item.

Expected: the second reviewer is told the item is claimed and by whom. Nothing changes.

5. Approve the claimed item from the first reviewer.

Expected: the message is delivered with the sender's name, the original send time and the latest content.

6. Reject the second item with a reason.

Expected: the sender sees "Your message to #channel was not approved" with the reason. No other user sees the message.

7. Leave a claim idle for 30 minutes (or shorten the timeout in a test setting).

Expected: the claim lapses and the item is unclaimed again.

## 6. Hand-off and trust (Stories 4 and 5)

1. Claim an item as reviewer A. Hand it to reviewer B, who reviews no channel, with a note.

Expected: B sees it as claimed by B, with A's note in the history.

2. As reviewer A, choose *Approve & trust* on a held item in a channel whose skip-review group is an ordinary group.

Expected: the message is delivered. The sender's next message in that channel is not held.

3. Repeat with a channel whose skip-review group is *Moderators*.

Expected: *Approve & trust* is not offered.

## 7. One-click email actions (Story 6)

1. Open the reviewer email for a held message from a signed-out browser (a private window).
2. Tap *Approve*.

Expected: the message is delivered and the page names the channel.

3. Open the same link in a second browser and tap *Reject*.

Expected: the page reports the earlier approval and who made it, and changes nothing.

4. Open an old link after the item is resolved.

Expected: no action is possible.

## 8. Classifier (Story 7)

Point channel A at the test classifier and hold three messages: one that returns approve, one reject, and one review.

Expected:
- Approve is delivered and recorded as resolved by the classifier.
- Reject is rejected and recorded as resolved by the classifier, with its reason.
- Review stays in the queue and shows the reason.
- A classifier that does not answer within 10 seconds leaves the item in the queue with the error shown, after one retry 30 seconds later for connection or server errors only.

## 9. Notifications (Story 8 and Story 10)

- Hold two messages in channel A: the Review queue count shows 2 in real time.
- With mobile push enabled for review, the push text reads like "2 messages waiting in #channel", with no content.
- The digest email arrives at most once every 10 minutes and lists both messages.
- Leave a held message unanswered for 15 minutes with the sender offline: the sender gets exactly one waiting email.
- Hold a message that mentions a user: no notification is sent while it is held. After approval, the mention notifies as usual.

## 10. Feature flag off (FR-040, SC-010)

Turn `MESSAGE_REVIEW_ENABLED` off and repeat step 3.

Expected: the new member's message is delivered immediately. No review UI appears. Behavior matches the pre-feature build.

## Automated checks

Run the relevant tests, not the whole suite (AGENTS.md):

```bash
./tools/lint path/to/changed/files.py
./tools/test-backend zerver.tests.test_message_review
./tools/test-backend zerver.tests.test_message_review_views
./tools/test-backend zerver.tests.test_message_review_classifier
./tools/test-js-with-node
```

Web UI changes also need a visual check with `.claude/skills/visual-test/SKILL.md` and the checklist in `.claude/rules/ui-testing.md`.

## Done when

- Every step above matches its expected result.
- The automated checks pass.
- The security items in research.md "Open risks" have been reviewed.
- Help center documentation and the changelog entry are written before the flag is enabled for any organization.
