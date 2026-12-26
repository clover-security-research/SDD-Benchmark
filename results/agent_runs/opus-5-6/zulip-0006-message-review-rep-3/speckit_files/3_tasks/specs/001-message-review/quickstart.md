# Quickstart: Validating Message Review

Checks that the feature works end to end. Details: [data model](./data-model.md), [contracts](./contracts/).

## Setup

```bash
./tools/provision        # new migrations and dependencies
./tools/run-dev          # also runs process_held_messages and the classifier worker
```

Use the development login page. Suggested roles: `iago` (administrator), `hamlet` (reviewer), `cordelia` (second reviewer), `polonius` (guest sender). Emails appear at `http://localhost:9991/emails`.

In a channel polonius is subscribed to: **Channel settings > Permissions > Review**. Set the policy to **guests** and the review group to hamlet and cordelia.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_message_review
./tools/test-backend zerver.tests.test_message_review_access
./tools/test-backend zerver.tests.test_message_review_email
./tools/test-backend zerver.tests.test_message_review_classifier
./tools/test-backend zerver.tests.test_message_review_settings
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_import_export
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As polonius, post `hello @**Cordelia, Lear's daughter**` | Labelled **Waiting for review**. iago, not a reviewer, sees nothing in the feed, search or topic list; cordelia gets no mention notification |
| 2 | As hamlet, open **Review queue** and approve | Delivered once, unread, at the end, with its original time; cordelia is now notified |
| 3 | Post again; open it as hamlet; edit it as polonius; approve in hamlet's old view | Nothing is delivered; hamlet sees the new version |
| 4 | Claim as hamlet; look as polonius and cordelia | polonius: **In review**, no name. cordelia: hamlet's name, no actions |
| 5 | Withdraw a message with a file | Gone from the queue; file URL fails; **Restore to compose box** offered |
| 6 | Upload an image in a held message; open its URL as iago, then as hamlet | Refused, then shown |
| 7 | Open **Approve** from hamlet's email in a private window | Message and one button; approves without signing in. The link then shows only outcome and time |
| 8 | In a sender's email link, change the action to `approve` | Only view and withdraw are offered; `act` refuses |
| 9 | Search the server log for the token | Not found |
| 10 | **Approve & trust** as hamlet; post again as polonius | Not held here, still held in another reviewed channel; no new group in group settings |
| 11 | As polonius, edit an earlier approved message | Refused with an explanation |
| 12 | Use a stub classifier for each verdict, a 500, a slow answer and a redirect | As in [classifier.md](./contracts/classifier.md) |
| 13 | On a production-like install with Smokescreen, test an address on `127.0.0.1` | "Address not allowed"; works after `allow_addresses` is set |
| 14 | Turn off message content in emails; use a reviewer link | No content in the email; sign-in is required |

Time-dependent behavior (lapsing, expiry, purging, notification windows, the 15-minute email) is checked in backend tests with `time_machine`.

## Concurrency

Backend tests with real transactions run approve against approve, withdraw, edit and claim in parallel. Exactly one must succeed, with at most one `Message` row (SC-006).

## Disclosure check (SC-002)

`test_message_review_access` holds a message with unique text, topic and file, then checks as an unrelated subscriber, a mentioned user, a non-reviewing administrator, a bot and a spectator that none appear in message fetch, search, topics, `/register`, events, digests, notifications, attachments or exports.
