# Quickstart: Validating Message Review

How to show, end to end, that the feature works and that held content
does not leak. This is a validation guide, not an implementation guide.
Contracts: [rest-api](./contracts/rest-api.md),
[events](./contracts/events.md),
[classifier](./contracts/classifier-protocol.md),
[one-click links](./contracts/one-click-links.md). Model:
[data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
  If it runs in Vagrant/Docker, run the commands below inside it.
- Dev server: `./tools/run-dev` (in the background). The dev realm
  `zulip` has an owner (Desdemona `desdemona@zulip.com`), an admin
  (Iago), a moderator (Shiva), members (Hamlet, Cordelia, Othello) and
  a guest (Polonius).
- In development, `MESSAGE_REVIEW_REALM_ALLOWLIST` is `None`, so review
  is available.
- In development, `OutgoingSession` does not use Smokescreen. Proxy
  behavior is validated by unit tests with a mocked proxy and by the
  production-install check below.

## Automated checks (run before every commit)

```bash
./tools/lint zerver/ web/ templates/ analytics/
./tools/test-backend zerver.tests.test_message_review \
    zerver.tests.test_message_review_links \
    zerver.tests.test_message_review_classifier \
    zerver.tests.test_events zerver.tests.test_message_send \
    zerver.tests.test_attachments zerver.tests.test_subs \
    zerver.tests.test_audit_log zerver.tests.test_openapi \
    zerver.tests.test_home zerver.tests.test_export \
    analytics.tests.test_counts
./tools/test-backend --coverage zerver.tests.test_message_review  # new lines must be 100% covered
./tools/test-js-with-node
./tools/test-migrations
```

Expected: all pass, with no coverage regressions
(`tools/coveragerc`; see the `fix-backend-coverage` skill). The OpenAPI
tests confirm every new endpoint and event is documented (FR-046).

### Leak-proof suite (SC-003)

`zerver/tests/test_message_review.py::HeldMessageVisibilityTest`
creates one pending, one rejected and one withdrawn held message in a
public channel, a private channel and a web-public channel. For a
non-reviewer subscriber, a non-subscriber, a spectator, and a reviewer
of a *different* channel, it asserts that none of them appear in:

- `GET /messages` (all narrows, including `search` and channel/topic
  narrows), `GET /messages/{id}`, `/messages/matches_narrow`;
- `/register` `unread_msgs`, `recent_private_conversations`, the
  Inbox/Recent data (they are derived from messages);
- digest email content (`zerver/lib/digest.py`), missed-message
  emails, and push payloads (mocked);
- the events received by each user's queue (no `message`,
  `held_messages` or `review_queue` events);
- `GET /user_uploads/...` for the held message's attachment (403 for
  each of them; 200 for the sender and the channel's reviewer);
- data export of another user.

Expected: zero appearances. This suite is a merge gate.

## Manual end-to-end scenarios (dev server, `http://localhost:9991`)

Use the `visual-test` skill for screenshots in light and dark themes
and at a narrow width (`.claude/rules/ui-testing.md`).

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US7 | As Iago: *Channel settings → #design → Permissions → Review*. Set policy **Guests**. Leave the review group at its default. As Hamlet (not a channel admin), try the same change. | Iago: saved; the review group shows the channel administrators. Hamlet: the controls are disabled and the API returns an error. `/activity`-style audit log query shows the old and new values. |
| 2 | US1 | Subscribe Polonius (guest) to #design and send as Polonius. | `POST /messages` returns `held_message_id`. Polonius sees the message labeled **Waiting for review**. Cordelia (subscriber) sees nothing in the feed, unread counts, Inbox or Recent conversations. |
| 3 | US3 | As Iago, open **Review queue** in the left sidebar (badge = 1). Claim. In another browser as Desdemona (if made a reviewer), view the item. | Desdemona sees "Claimed by Iago" and cannot resolve. Polonius's label changes to **In review** within 2 s (SC-009). |
| 4 | US2 | As Polonius, edit the held message's content and topic. As Iago, click Approve on the version on screen. | Iago's queue updates live. An approve request with a stale version is refused and the new version is shown. Approving again succeeds. |
| 5 | US1 | Approve. | The message appears in #design for everyone, with Polonius as sender and the original time. Mentions inside it notify only now. |
| 6 | US1 | Send another message as Polonius and reject it with reason "Please post this in #off-topic". | Polonius gets a Notification Bot DM "Your message to #design was not approved" with the reason. Nobody else sees anything. |
| 7 | US2 | Send and withdraw as Polonius, and choose "Restore to compose box". | The item disappears from the queue. Compose is filled with the content. |
| 8 | US3 | Hand off a claimed item to Othello (a reviewer of another channel, not subscribed to a private #design). | Refused for the private channel. For a public channel it is allowed, and the item appears in Othello's queue claimed by them. |
| 9 | US4 | Approve & trust a Polonius message in a channel with no skip-review group. | The group "design trusted senders" is created, Polonius is in it, the next message is delivered directly, and an audit log membership entry has Iago as actor. |
| 10 | US5 | Hold a message, run `./manage.py process_message_review_jobs --once` after moving time forward (or set the digest state in the shell), then open `http://localhost:9991/emails/` and use the Approve link in a private window. | GET shows the landing page and changes nothing. Confirm → "Approved — delivered to …". A second reviewer's link shows "Already approved by Iago at …". In the sender's email, changing `?action=withdraw` to `approve` offers no approve action. |
| 11 | US6 | Run a local test classifier (e.g. `python3 -m http.server` replaced by a tiny script that returns `{"verdict":"approve"}`), configure the channel to use it, press **Test**, then hold messages while the script answers `approve`, `reject`, `review`, a 500 error, and a sleep of 15 s. | Test shows status, time and body. The items are auto-approved, auto-rejected, left with a reason, retried once and then left with an error, and timed out with an error, respectively. |
| 12 | Edge | Archive #design with pending items; deactivate a sender with pending items; remove Iago from the review group while they hold a claim. | Items are rejected with "Channel archived"; items are withdrawn; the claim is released and the items disappear from Iago's queue. |
| 13 | SC-010 | With review `off` everywhere, run `./tools/test-backend zerver.tests.test_message_send` with `--verbose` query-count assertions. | Query counts for sending are unchanged (`assert_database_query_count` in existing tests). |

## Production-install validation (FR-032, R8)

On a test production install, configure a classifier URL of
`http://127.0.0.1:9991/` and of `http://169.254.169.254/` and press
**Test**. Expected: a proxy-denied error and no request made. Add
`[http_proxy] allow_addresses = <internal classifier IP>`, run
`scripts/zulip-puppet-apply`, and Test again. Expected: success.

## Analytics (FR-045)

After scenarios 5, 6, 10 and 11, run
`./manage.py update_analytics_counts`. Expected: the
`message_review_held::day` and `message_review_resolved:*:day`
`RealmCount` rows match the actions taken, and
`get_message_review_stats(realm)` returns the median resolution time
and the classifier and email shares.
