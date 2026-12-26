# Message Review validation guide

Run after implementation in a disposable provisioned Zulip development checkout with PostgreSQL, queue workers, scheduled jobs, test mail and push sinks. Use a local synthetic classifier fixture approved by the development deployment. Never send real submissions to a test service. The proposed test_message_review suite will be added during implementation.

## Setup and regression checks

From the repository root, provision if needed, activate the development environment and run migrations against the development database.

```bash
./tools/provision
source /srv/zulip-venv/bin/activate
./manage.py migrate
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_send zerver.tests.test_events zerver.tests.test_openapi
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

Use the development login page in separate browser profiles. Prepare #help and a private second channel, an administrator, guest, members exactly six and seven days old, two #help reviewers, a specialist reviewing only the second channel and a subscriber. Use frozen time in backend tests for deadlines and independent database connections for races. Compare actual payloads with the [client](contracts/client.md) and [classifier](contracts/classifier.md) contracts.

## Acceptance checks

1. Set the threshold to seven days. Verify Off delivers immediately, Guests holds only guests, New members holds the guest and six-day member, Everyone holds eligible nonexempt users. Check moderators, admins, skip groups, bots by owner, denied sends, direct messages and legacy clients. Saving Nobody while active fails atomically. Race two submissions at 19 pending and expect only one new hold.
2. Submit Markdown with a file, personal and group mentions and an alert word. Compare the sender placeholder with the reviewer queue and subscriber views. Verify generic alerts obey preferences and reveal no identifying fields. Check ordinary retrieval, search, Inbox, unread, Recent conversations, digests, history, direct downloads and previews across roles and realms. Require zero unauthorized reads including after rejection (SC-03).
3. Claim in two sessions simultaneously. Verify one owner, live In review and blocked competing decisions. Edit topic, body and file twice. Old selections and digest decisions fail. Transfer with a note to the specialist. Verify access to exactly one item, no sender-visible note, immediate revocation on transfer back or loss of rights, admin release and timeout at 30 inactive minutes. Disable review and confirm old work remains actionable. Withdraw while claimed and check immediate disappearance, optional restore, no automatic draft and failed approval.
4. Approve the latest revision. Verify one normal message, original author/time, current files, sender replacement, new triggers without repeat alerts and ordinary replies, reactions, edits, moves and deletion. Revoke posting before approval and verify no delivery or trust. Exercise first trust concurrently, shared group warning, role-group prohibition and next-send bypass. Check rejection reason, expiry at day 14 and private payload deletion 30 days after either decision.
5. Race withdrawal, expiry, automatic and manual decisions with duplicate worker runs. Require one terminal record and exactly one delivery only for approval (SC-04). Mix changed, inaccessible, claimed, decided and eligible items across channels in a 50-item selection. Compare every result and untouched control row. Reject 51 before any mutation (SC-06).
6. Reset sender offline time with activity, then advance 15 uninterrupted minutes. Expect one waiting mail unless resolved. Check digest spacing of at least ten minutes, unclaimed items only, count-only pushes with channel names and live badge reconciliation after reconnect. Open links signed out on a phone. Preview must be inert. Check role limits, switching actions, optional reason, team attribution and repeat outcome/time only.
7. Exercise inherit, override and disable. Test synthetic payload, status, elapsed time and 2,000-character truncation with no hold. Return each verdict, malformed JSON, timeout, connection failure and 5xx. Confirm ten-second bound, human fallback and only one eligible retry after 30 seconds. Delay a response across edit, claim, release and resolution. Verify [transition rules](data-model.md).
8. Check keyboard navigation, narrow and wide layouts, both themes, translated labels and mobile client parity. Observe five volunteers finding, transferring, explaining ownership, deciding and approving signed out on a phone. Require at least four independent successes and correct ownership explanations (SC-05).
9. Compare body-free audit entries and daily aggregates with seeded decisions. Group holds by submission day and resolutions by decision day. Report median elapsed resolution, approve/reject counts and ratio, classifier and email shares of deliberate decisions, separate withdrawals and expirations. Mark zero denominators unavailable. Simulate rollout boundaries and verify defaults and onboarding. From beta through GA require each partner's median submission-to-approval under ten minutes for local working-hours submissions (SC-01). Divide distinct approvals subsequently deleted by moderators through GA by all period approvals. Require below 1% (SC-02).
