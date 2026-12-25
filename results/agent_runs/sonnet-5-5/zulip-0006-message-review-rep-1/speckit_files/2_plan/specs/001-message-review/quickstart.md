# Quickstart: validating Message Review

Prerequisites: provisioned dev environment (`./tools/provision`), data in `./tools/rebuild-dev-database`.

## Automated

```bash
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_review_email zerver.tests.test_review_classifier
./tools/test-js-with-node message_review
./tools/lint
./tools/check-schemas && ./tools/check-openapi
```

Expected: all pass; backend coverage for the new modules is complete; the leak test (SC-001) walks every read path and notification path for a held, rejected, withdrawn and expired item.

## Manual (dev server, `./tools/run-dev`)

1. As an administrator, open a channel's permissions, set review policy "new members"; confirm a regular member cannot see the section.
2. As a new member (iago/hamlet with a young account), post; confirm "Waiting for review", and that cordelia (subscriber) sees nothing, including unread, search, Recent conversations, Inbox.
3. As a reviewer open the Review queue; claim, check the sender label becomes "In review"; approve and confirm delivery with original time.
4. Repeat with reject (reason shown to sender), hand-off, bulk (≤50), Approve & trust (next post delivered at once).
5. Open the reviewer email from `/emails` in a private window: GET changes nothing; confirm POST approves; second reviewer link shows "already resolved".
6. Point the channel at a stub classifier (verdicts approve, reject, review, 500, hang) and confirm outcomes; try a private address and confirm it is blocked by outbound protections where applicable.
7. Wait or fast-forward time (test clock) to check 30-minute claim lapse, 14-day expiry and 30-day purge.
