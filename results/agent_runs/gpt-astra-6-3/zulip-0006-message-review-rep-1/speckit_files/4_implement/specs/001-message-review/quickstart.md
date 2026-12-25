# Validating Message review

Run after implementation in a disposable Zulip development checkout with PostgreSQL, RabbitMQ, test mail capture and the normal development services. Use the provisioned environment as a non-root developer. From the repository root run

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

Open the printed development URL in separate browser profiles. In a second terminal run the planned review suite and existing regression checks.

```bash
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_send zerver.tests.test_events zerver.tests.test_upload
./tools/test-js-with-node
./tools/test-api
./tools/lint
```

The new suite should use controlled time, captured notification transports, mocked classifier responses and independent database connections for concurrent cases. Compare results with the [interfaces](contracts/interfaces.md) and [state transitions](data-model.md).

1. Set up #help and #other, an admin, two reviewers assigned one channel each, a subscriber, guest, moderator, six-day and seven-day members and a bot owned by the newcomer. With a seven-day threshold confirm Off delivers normally. Enable New members in #help. Guest, younger member and bot get tracking IDs only. Older member and moderator publish. Verify Guests and Everyone separately, skip membership, posting denial, Nobody rollback and legacy client error.
2. Submit a mention, group mention, alert word and private upload. Confirm generic preference-aware alerts and ordinary history only at the link. Check API history, search, Inbox, Recent conversations, unread counts, digests, file and thumbnail requests as subscriber, unrelated admin and foreign realm user. Expect zero private data. Reconnect sender and reviewer and compare lists and badge.
3. Claim, edit twice with new files, transfer with a note, then transfer onward. Verify live labels, latest content, note privacy and immediate loss of delegated file access. Check no other item becomes visible. Advance 30 minutes with sender activity only and verify release. Withdraw and restore manually. Verify no delivery or draft.
4. Race two sends for the last quota slot and two approvals for one hold. Expect one accepted hold and exactly one published message respectively. Verify author, time, files, no duplicate alerts and normal reply, reaction, edit, move and delete. Race edit and approval, disable policy, revoke posting and exercise mixed-channel selections of 1, 50 and 51. Check stale results and zero writes for 51.
5. Advance offline time through reconnect and 15 continuous minutes. Verify one sender reminder. Check reviewer cadence and claimed exclusions. Preview links repeatedly while signed out, then use a phone to confirm approval and trust. Verify target warning, membership, future bypass, system-group exclusion, failed approval rollback and status-only replay. Verify sender links cannot approve.
6. Return each classifier verdict, malformed JSON, 5xx, connection failure and timeout. Check synthetic preview truncation, inherited/disabled/override choices, retry count and timing, and ignored results after edit, claim or closure. Reject with reason and separately advance 14 days to expiry. Verify sender history, restricted retention and purge 30 days later.
7. Compare audit and daily metrics to fixture outcomes. Verify rollout dates and opt-in suggestion. Repeat queue and sender workflows with keyboard, narrow viewport, dark theme, RTL and a compatible mobile client. Record unaided partner hand-off, mobile trust, confidential rejection and fallback results. Apply the [GA measures](plan.md#rollout-and-measurement) to partner data.
