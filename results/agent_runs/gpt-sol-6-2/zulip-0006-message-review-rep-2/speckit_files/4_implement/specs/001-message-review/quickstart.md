# Validate Message Review

Run these checks after the implementation is present. Use a disposable development realm and synthetic posts and uploads. For API examples and expected fields, see the [review API](contracts/api.md) and [classifier contract](contracts/classifier.md). For time-based assertions, see the [state model](data-model.md).

## Setup

From the repository root, provision and start Zulip using the normal developer workflow.

```bash
./tools/provision
./tools/run-dev
```

Use distinct browser profiles for an organization admin, new member, established member, ordinary subscriber and two reviewers. Add a guest and an owned bot for policy coverage. Set up two channels with different reviewer groups, a user without posting permission, a channel-private upload and a shared group with an authorized group manager. Enable availability for the development realm via the deployment setting and turn on New members for one channel and Everyone for the other. Use a deliberately authorized local classifier fixture and local email/push capture. For mobile, connect a compatible Zulip Flutter build to the same realm. Capture a legacy client's send response as well.

## Focused automation

Run these planned suite targets once added by implementation. Use time controls for deadlines, a mocked transport for classifier results and independent database connections for races.

```bash
./tools/test-backend zerver.tests.test_message_review
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_events
./tools/test-js-with-node
./tools/lint
```

## End-to-end checks

1. **Hold and isolate.** Send from the new member. Expect a pending response and a sender-only Waiting for review entry at the original position. Confirm direct send for established users, applicable bypass roles and skip-group members, and posting error for the forbidden sender. Verify policy uses the bot owner's review rules and kept bot attribution on delivery. Try ordinary retrieval, search, unread, Inbox, Recent conversations, notifications, previews and digests as the ordinary subscriber. Confirm they expose neither the hold nor its file bytes, including on direct file and thumbnail requests. Hit the configured cap with concurrent requests and assert it is enforced across channels.
2. **Edit, withdraw and reconnect.** Edit topic, body and attachments. Check both authorized live views reflect only the current revision and losing access removes the item and files. Reconnect both clients. Withdraw and restore to compose, then send again as a new hold. Toggle intake Off and verify pre-existing holds are still reviewable. Check normal channel and DM editing still works.
3. **Claim and resolve.** Race two claims and verify one wins. Hand off to the other-channel reviewer and check that only the item becomes accessible, then release or revoke their reviewer membership and recheck details, files and queue state. Test lapse and explicit activity with a controlled clock. Edit during approval and retry with the current revision. Race approval, rejection and withdrawal. Assert one terminal result, one or zero delivered messages as applicable, and zero repeated trust changes. Remove sender posting permission and confirm approval yields a readable failure and leaves the item pending. Run mixed-channel bulk decisions with stale, inaccessible and eligible entries. Check only the approved revision creates a normal message with original time, sender and attachments, and its mentions/alert words notify at delivery.
4. **Email and retention.** Capture a reminder after 15 minutes continuously offline and verify exactly one. Leave work unclaimed and test notification preferences and 10-minute per-method throttling. Open digest links in a signed-out phone browser and confirm GET has no side effects. Try approval, rejection, and approve and trust for newly created, delegated shared and ineligible system groups. Use the sender link to view and withdraw only. Confirm with two browsers and verify winner receipt, stale revision failure and immediate loss of mutation authority after revocation. Advance past 14 days and then the 30-day content retention window. Verify Expired sender outcome, restricted history before purge, and content-free audit thereafter.
5. **Classifier.** Run Test against the authorized fixture and observe status, elapsed time and bounded diagnostics. Confirm synthetic content and absence of bytes and Zulip credentials. Exercise approve, reject, review, malformed verdicts, timeout, retryable failure and operator destination denial. Edit while a result is in flight and compare with the old revision. Verify no old verdict applies and a human can resolve while the worker is waiting.
6. **Client and rollout.** Check the web and supported mobile review queues, event/count recovery and revocation. Check permission and notification settings, focus and keyboard navigation, screen reader labels, light/dark themes, narrow/wide screens and long/RTL labels. Check that Off is the default on old/new channels, legacy normal sends retain their schema, and held IDs never appear as ordinary IDs. Exercise partner-only eligibility, default availability, intake rollback with pending work, and the open-sign-up #general suggestion. Confirm audit and analytics capture counts, latency and source without content, and validate the configured cohort and observation window.


## Implementation validation

- The checkout targets Zulip 14.0. The API change is recorded under
  `ZF-E421A0` for assignment of a feature level by the release tooling.
- Tested the sender overlay, reviewer queue at desktop and phone widths,
  keyboard focus, a dark RTL view, and signed-out email withdrawal in
  Chromium with a disposable realm.
- The focused backend suites and full Node suite passed. Lint passed with
  gitlint skipped because this checkout has no `upstream/main` reference.
- The rollout milestones remain 2027-02-01 for Cloud design partners,
  2027-03-08 for default availability, and 2027-05-17 for GA. Deployment
  settings control intake. The 12.0 backport requires separate coordination.
- Native queue, count, and reconnect verification requires a Flutter build
  implementing the review capability. This checkout contains the server and
  web app.
