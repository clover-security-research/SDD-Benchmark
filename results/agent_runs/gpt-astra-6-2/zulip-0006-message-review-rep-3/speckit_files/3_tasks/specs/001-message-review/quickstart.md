# Quickstart: Validate Message Review

Run these scenarios in a disposable development realm after implementation. Use the [contracts](contracts/) for request shapes and the [data model](data-model.md) for transitions.

## Environment and checks

From a supported Zulip development environment at the repository root, provision and start the app and workers.

```sh
./tools/provision
./tools/run-dev
```

In another terminal run the relevant regression suites plus the planned review-specific tests. The first two module names in the second command are proposed test modules.

```sh
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_upload
./tools/test-backend zerver.tests.test_message_review zerver.transaction_tests.test_message_review
./tools/test-js-with-node
./tools/test-api
./tools/test-help-documentation
./tools/lint
```

Give a realm administrator, a six-day-old member, a full member at the seven-day boundary, a guest, two reviewers and an ordinary subscriber separate browser sessions. Create #help and a second channel with different reviewer groups. Set the organization waiting period to seven days. Enable availability, observe an ordinary send, then turn on new-member review for #help. Use development email capture at `/emails`. Exercise timed jobs with controlled clocks in the backend suite.

## Acceptance trials

| Trial | Actions and expected results |
| --- | --- |
| Admission and sender feed | Send as each member, guest, exempt moderator and bot with a guest owner. Verify the permission matrix and the two send response shapes. Deny posting and confirm neither delivery nor hold. Reload the sender feed after a hold, edit topic/content and replace the file. Observe one row at original time and live reviewer updates. |
| Disclosure | Mention the subscriber individually and via a group, and trigger an alert word. Check enabled desktop, email and push outputs for a generic conversation link. Inspect initial sync, event stream, search, Inbox, Recent conversations, digest, unread, thumbnails and file URLs as subscriber and another realm’s user. Expect zero held bodies or file access. Approve and verify a single normal message with original author/time and no duplicate ping. |
| Claims and hand-offs | Claim then release while watching sender and badge. Hand off across channels with a note, verify item-only access and history, then pass it on. Reopen the former assignee’s detail and attachment URLs. They lose special access immediately. Advance inactivity through 30 minutes, and exercise administrator release. |
| Races and limits | Race two approvals with separate DB connections, and race an edit, withdrawal, expiry and classifier result against stale decisions. Verify one winning transition and matching history, message, group membership and event counts. Send concurrent holds at 19 pending. Exactly one fills slot 20; withdrawal makes it reusable. Submit a mixed-eligibility batch of 50 then 51 and check individual outcomes and limit validation. |
| Trust and rejection | Approve and trust with no group, with an existing named group, then try a role group. Verify group ownership, scoped delegation and next-send eligibility. Reject with a reason, inspect the private sender notice, then withdraw a different item and explicitly restore it to compose. Check that lost posting permission blocks approval. |
| Phone and email | Enable reviewer digests; keep items unclaimed across two ten-minute windows. Check current content, count-only/channel mobile alert and preference opt-out. Open a digest action in a signed-out phone browser, preview without deciding, confirm trust and repeat. Expect prior disposition/time on replay. Hold while offline, verify one sender reminder after 15 continuous minutes and that reconnecting interrupts the interval. Exercise View and Withdraw. |
| Classifier | Use an operator-approved local fixture in a self-hosted test deployment. Test with sample data and check status, elapsed time and 2,000-character truncation. Use controlled responses for approve, reject, review, malformed JSON, connection failure, 5xx and a ten-second timeout. Check only eligible failures retry once after 30 seconds. Edit or resolve during the delay. Stale replies leave current content untouched. Test inheritance, override and explicit disable. |
| Lifecycle and reporting | Advance the clock to the 14-day pending boundary and 30 days after rejection. Observe “Expired,” restricted audit access, and removal of retained body, history payloads and review-only files. Compare daily metrics against a small known cohort including a classifier approval, email rejection, expiry, withdrawal and later moderator deletion. |
| Client and release | Check narrow/wide layouts, keyboard and screen reader actions, both themes and long translated labels. Compare fresh registration with continuously connected and reconnected client state. Repeat queue/claim and email trials on a phone and against coordinated native clients. Turn off new holds with items outstanding and finish them from the queue. |
