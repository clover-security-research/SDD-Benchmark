# Quickstart: Message Review Validation

This guide describes validation to run after implementation. The relevant implementation details and contracts are in [data-model.md](data-model.md), [review-api.md](contracts/review-api.md), and [classifier.md](contracts/classifier.md).

## Prerequisites

- A provisioned Zulip development environment with PostgreSQL, Redis, and RabbitMQ available.
- The feature migrations applied and the Django server, queue workers, and web app running.
- A test organization with a channel administrator, channel reviewer, ordinary member, guest, and a sender outside the skip-review group.
- For classifier validation, a mock or test HTTPS endpoint that returns the response contract.

Set up or refresh the development environment if needed:

```bash
./tools/provision
```

Run the development application using the repository's normal workflow:

```bash
./tools/run-dev
```

## Backend behavior and privacy

Run the focused backend tests:

```bash
./tools/test-backend zerver.tests.test_message_review
./tools/test-backend zerver.tests.test_message_review_events
```

Expected coverage includes:

1. With policy off, send and retrieve messages through the existing behavior.
2. Enable guest/new-member review; verify existing posting permission checks still reject unauthorized senders and trusted users bypass only the configured review policy.
3. Send a held message; verify only its sender and authorized reviewers can fetch its text and attachment metadata. Verify other channel members cannot obtain it through ordinary fetch, web-public history, search, recent conversations, inbox, unread counts, exports, or event queues.
4. Claim, lapse, hand off, edit, approve, reject, and withdraw items. Verify current state, sender status, event history, original author/time, latest approved content, and attachment handling.
5. Attempt concurrent human and email resolutions; verify one terminal outcome and that later requests report it.
6. Exercise the 20-item sender limit, 50-item bulk limit, 14-day expiry, and 30-day rejected-content cleanup.

## Frontend and event validation

Run web unit tests:

```bash
./tools/test-js-with-node
```

Use the running web app to verify the sender sees a pending item at its original timestamp with “Waiting for review” / “In review” state; reviewers see a unified oldest-first queue across channels; claims, handoffs, edits, and resolutions update without reload; and each action presents its per-item result. Check the queue and message feed at narrow and wide viewport widths and in light and dark themes. Verify the queue count and action links update when another reviewer acts.

Run the event schema checks for new event types and confirm event payloads are delivered only to authorized reviewers, handoff recipients, or the sender. Verify pending messages do not produce ordinary channel message events; approval does.

## Email and classifier validation

Use the development `/emails` page and backend tests to confirm:

- An offline sender receives one waiting message after 15 minutes with view and withdraw actions.
- Reviewers receive eligible digests no more often than once per 10 minutes, with action links scoped to each item.
- Email action links work without sign-in, respect item/token state, report the winning outcome on repeat visits, and never allow a second resolution.
- Classifier `approve`, `reject`, and `review` verdicts behave as specified. Test edits, delayed stale responses, timeout, connection/server errors and retry, malformed replies, and invalid endpoint URLs. Failed classifiers leave items in the human queue with an error.

