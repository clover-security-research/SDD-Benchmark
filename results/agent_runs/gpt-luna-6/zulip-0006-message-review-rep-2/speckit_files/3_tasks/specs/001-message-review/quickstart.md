# Quickstart: Message Review Validation

This guide is for validating the implementation after the feature is built. It does not create users or alter a database by itself.

## Prerequisites

- A provisioned Zulip development environment with PostgreSQL, RabbitMQ, and the normal server workers running.
- A browser session for a test organization with an organization administrator, two channels, a channel reviewer, a sender subject to review, and an unrelated channel member.
- A configurable test classifier endpoint or the test suite's mock classifier.

## Run focused checks

From the repository root, after implementation:

```bash
./tools/lint zerver/models/message_review.py zerver/actions/message_review.py zerver/views/message_review.py zerver/worker/message_review.py
./tools/test-backend zerver.tests.test_message_review
./tools/test-js-with-node
```

Run the frontend lint/test commands documented for the changed web files, plus the relevant browser/UI checks from `.claude/rules/ui-testing.md`. The concrete changed-file list may differ if implementation follows adjacent modules.

## Validate the main workflows

1. Configure two channels with different policies and reviewer groups. Confirm both settings persist, a policy with no effective reviewer is rejected, and review remains off for channels without settings.
2. Send a message as a covered sender and confirm the sender sees “Waiting for review.” Confirm the unrelated member cannot see its content via channel history, message fetch, search, unread counts, recent conversations, inbox, or digest. Confirm normal channel/post permission failures are still returned before review handling.
3. Edit text, topic, and attachments while pending; confirm the sender and reviewers see the newest version. Withdraw one item and confirm it leaves all queues and is never delivered.
4. Claim an item and confirm sender status changes to “In review.” Verify claimant-only actions, handoff to another organization reviewer, admin claim release, and claim lapse after 30 minutes.
5. Approve an item and confirm the standard message appears once with the original sender, latest content/topic/attachments, and original send time. Reject another with a reason and confirm only the sender and review/audit roles see its result. Repeat concurrent and repeated actions to confirm one terminal transition.
6. Use approve, reject, and review classifier responses; simulate timeout, malformed response, a stale response after an edit, and a blocked private-network destination. Confirm only current-version clear verdicts resolve items and failures remain human-actionable.
7. Exercise sender and reviewer email links, including link scanning via GET, valid POST confirmation, revoked/expired links, repeated clicks, and post-resolution behavior.
8. Verify mention/alert notifications contain no held content; test one sender reminder at 15 minutes, reviewer digest interval of at least 10 minutes, 14-day expiry, 30-day rejected-content deletion, pending cap 20, and bulk limit 50.
9. Inspect organization audit log entries for setting changes, claims, handoffs, classifier decisions, human/email resolutions, expiry, source, actor/review team, and prior/current settings. Confirm logs never include message content or classifier credentials.

## Expected result

Only the sender and currently authorized reviewers can retrieve pending content. Approval routes the latest validated version into normal Zulip delivery once; rejected, withdrawn, expired, and unresolved items never reach ordinary message feeds. Classifier or worker failure leaves human review available.
