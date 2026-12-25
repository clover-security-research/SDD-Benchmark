# Quickstart: Validating Message Review

Interfaces are in [contracts/](contracts/), states in [data-model.md](data-model.md). Test modules named here are created during implementation.

## Prerequisites

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

Use the development login page to switch users: Iago (administrator), Hamlet and Cordelia (members), Polonius (guest). Sent emails are at `/emails`.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_review_queue \
    zerver.tests.test_message_review_email zerver.tests.test_message_review_classifier \
    zerver.tests.test_message_review_notifications
./tools/test-backend zerver.tests.test_events zerver.tests.test_channel_permissions \
    zerver.tests.test_user_groups zerver.tests.test_upload zerver.tests.test_import_export \
    zerver.tests.test_message_edit zerver.tests.test_openapi analytics
./tools/test-migrations
./tools/test-js-with-node
./tools/test-js-with-puppeteer message-review
./tools/lint
```

## Scenarios

### 1. Hold and decide (Story 1)

1. As Iago, set a channel's policy to **Everyone** and its review group to Iago and Cordelia.
2. As Hamlet, post a message mentioning Cordelia, with an image.
3. As another subscriber, check the feed, search, unread counts, topic list and the image link.
   **Expected**: no trace, and the link is refused.
4. Approve as Cordelia. **Expected**: delivered once from Hamlet with the original time; the mention notifies now.
5. Repeat and reject with a reason. **Expected**: Hamlet sees the reason; nobody else sees anything.

### 2. Edit, withdraw, stale decision (Story 2)

1. As Hamlet, send a message. Open it in Cordelia's queue.
2. Edit it as Hamlet. **Expected**: Cordelia's queue shows the new text within 2 seconds.
3. Resolve with the old `version` through the API. **Expected**: `HELD_MESSAGE_CHANGED`, nothing delivered.
4. Withdraw. **Expected**: gone from the queue; **Restore to compose box** returns the text and image.

### 3. Shared queue (Story 3)

Claim, release and hand off between two reviewers. **Expected**: a second claim fails; hand-off for a private channel is refused if the recipient cannot read it; after 30 minutes (mock the time in tests) the claim is gone. Bulk-approve a mix of current, edited and resolved items and check each result.

### 4. Trust (Story 4)

Use **Approve & trust** as a reviewer who cannot manage groups. **Expected**: the sender's next message is delivered at once here, and still held in another reviewed channel. The trusted group is not in user group settings, mentions or `GET /user_groups`.

### 5. Email (Story 5)

1. Hold a message while the reviewer is signed out. Open the email at `/emails`.
2. Fetch every link with `curl`. **Expected**: nothing is resolved.
3. Open **Approve** in a private window and press the button. **Expected**: delivered; the audit log has the recipient and source `email`.
4. Change `withdraw` to `approve` in the sender's link. **Expected**: only view and withdraw are offered.
5. Remove the reviewer from the group and open an old link. **Expected**: no content.
6. Search the server logs for the token. **Expected**: no match.

### 6. Classifier (Story 6)

Run a stub that returns each verdict, a 500, a redirect, invalid JSON, or sleeps 11 seconds. Compare with the table in [classifier.md](contracts/classifier.md#outcomes). The development server has no outgoing proxy, so check the denial of `http://127.0.0.1/` on a production-style install with Smokescreen; automated tests simulate the 407 answer.

### 7. Notifications (Story 7)

Hold 12 messages in five minutes with an idle reviewer. **Expected**: one email. Disable message content in the organization's email settings. **Expected**: the next email has only a sign-in link.

### 8. Bypass attempts

As a held user, try a scheduled message, an owned bot, a channel email address, editing a delivered message, changing its topic, moving a message in, and changing the question of an approved poll. **Expected**: the first three are held and the rest are refused.

## Visual check

Use the `visual-test` skill for the queue, channel settings, the held message in the feed, and the email page. Cover light and dark themes, narrow width and long names, following `.claude/rules/ui-testing.md`.
