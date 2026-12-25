# Quickstart: Validating Message Review

Contracts: [REST](contracts/rest-api.md), [events](contracts/events-and-state.md), [classifier](contracts/classifier-protocol.md), [email and push](contracts/email-and-push.md). Entities: [data-model.md](data-model.md).

## Setup

```bash
./tools/provision
./manage.py migrate
./tools/run-dev        # also starts process_held_messages and the classifier worker
```

Sign in as Iago (administrator), Hamlet (member) and Polonius (guest) in separate browser profiles. Emails are at `http://localhost:9991/emails`.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_held_messages zerver.tests.test_held_message_confidentiality \
  zerver.tests.test_held_message_classifier zerver.tests.test_held_message_action_links \
  zerver.tests.test_held_message_notifications zerver.tests.test_channel_review_settings
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_scheduled_messages \
  zerver.tests.test_email_mirror zerver.tests.test_events zerver.tests.test_attachments \
  zerver.tests.test_retention zerver.tests.test_openapi zerver.tests.test_import_export
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

Expected: all pass. Query-count assertions in `test_message_send` must not rise for channels with review off (SC-010).

## Scenarios

| # | Do | Expect |
|---|----|--------|
| 1 | As Iago set *Review* on #Verona to *Guests*. As Polonius, subscribed there, post a message mentioning Hamlet | Polonius sees *Waiting for review*. Hamlet sees nothing in feed, search, topics or unread counts. Iago's count rises without a reload |
| 2 | Iago approves | Hamlet gets one mention; the original send time is shown |
| 3 | Post again; open the queue; edit as Polonius; submit the earlier version through the API | `HELD_MESSAGE_VERSION_MISMATCH`; nothing delivered |
| 4 | Reject with a reason | Polonius sees it; Hamlet sees nothing |
| 5 | Hold a message with an image; open its URL as Hamlet | Access denied. Iago can open it |
| 6 | Claim as Iago; look as Polonius | *In review*, with no name |
| 7 | Open the Approve link from the review email signed out | Message shown, still pending. One confirm delivers it |
| 8 | In the sender's email link, change to `action=approve_and_trust`, and also POST it | Page only offers view and withdraw; POST refused |
| 9 | Approve & trust Polonius, then post again as Polonius | Delivered at once; no other permission or visible group membership changed |
| 10 | Turn the policy on with *Nobody* as review group, then in the other order | Refused both times |
| 11 | Point the classifier at a local stub returning each verdict, 500, and nothing for 11 seconds | Results as in the classifier contract; never approved on failure |
| 12 | Move a delivered message into #Verona as Polonius, where permitted | Refused |

## Checks that need more than the development server

- **Blocked addresses**: the development server does not use the outgoing proxy. On a production-like installation, test a classifier at `http://127.0.0.1/` and expect `blocked`; then set `allow_addresses`, apply puppet, and expect a response.
- **Logs**: on the same installation, open an action link and search `/var/log/nginx` and `/var/log/zulip` for its key. Expect no match.
- **Concurrency**: the automated race tests use separate database connections (`ZulipTransactionTestCase`). Run them repeatedly in a shell loop before beta, since races may not show in one run.
- **Older clients**: post to a reviewed channel from released mobile and terminal apps; the send must succeed without a retry.
- **UI**: follow `.claude/rules/ui-testing.md` for the queue, feed rows, settings and landing page: light and dark themes, narrow screens, long names and translations.
