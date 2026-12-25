# Validate Message Review

Use this guide on an implementation build in an isolated Zulip development realm. The [client contract](contracts/client-api.md) defines the proposed calls. The [email and classifier contract](contracts/email-and-classifier.md) gives the request and response examples.

## Prepare the environment

1. From the repository root in the development environment, run `./tools/provision`, activate its virtual environment and start `./tools/run-dev`. Apply the implementation migrations with `./manage.py migrate`. Enable the realm's `message_review` rollout flag on pre-beta builds. Use the development email outbox, test push sink and workers with a controllable test clock.
2. Create #help and a second private channel. Give a new member posting access in #help, subscribe an ordinary observer, and assign a reviewer to each channel. Create a second #help reviewer for concurrent actions. Keep the second channel's reviewer outside #help; use private #help when testing hand-off. Set the organization waiting period to seven days.
3. Verify an ordinary send before enabling review. Enable new-member review in #help, choose its reviewer group and leave the skip group unset. Use separate browser sessions or API credentials for each actor. Generate credentials from the development accounts, never production accounts.

## Walk through a held send

With the dev realm origin, credentials and channel ID exported in the environment, send from the newcomer's account:

```bash
curl --fail-with-body -u "$SENDER_EMAIL:$SENDER_API_KEY" \
    "$REALM_URL/api/v1/messages" \
    --data-urlencode type=stream --data-urlencode "to=$CHANNEL_ID" \
    --data-urlencode topic=Equipment --data-urlencode 'content=Can I borrow a monitor?' \
    --data-urlencode allow_message_review=true
```

Expect success with `held:true` and `held_message_id`. Set `HELD_ID` to that identifier. Fetch the current version as a reviewer:

```bash
curl --fail-with-body -u "$REVIEWER_EMAIL:$REVIEWER_API_KEY" \
    "$REALM_URL/api/v1/message_review/items/$HELD_ID"
```

Use the following scenarios with fresh items where a preceding action resolves one.

| Scenario | Procedure and expected observation |
| --- | --- |
| Sender and privacy (US1, SC-003) | Submit a file and mention a subscriber. Reconnect as sender and see Waiting for review in place. Check ordinary fetch, search, unread, Inbox, Recent conversations, digests and file/thumbnail access as the observer. Only a generic attention alert can arrive. Claim as reviewer, edit text/topic/file as sender, observe In review and the new revision in the queue. Withdraw while claimed and optionally restore locally. Refresh both sessions; no ordinary message or draft should have been created by withdrawal. |
| Publication and rejection (US2) | Approve an edited item. Compare sender, original timestamp, latest content and file to the saved submission; verify normal replies/reactions, edits and deletion. Check that a previously notified mention receives no repeat attention alert. Reject a second item with a reason and verify the private sender notice, redacted sender history and absence of ordinary delivery. Remove posting permission between hold and approve; the item stays pending with a reviewer-visible failure. |
| Ownership (US3, SC-004) | Submit two items. Hand one off with a note to the reviewer outside #help. Check detail, file access and decision controls on a phone. The second item and channel history stay private. Let the lease reach 30 minutes without activity and verify loss of detail/file access and return to the original queue. Repeat with reassignment, explicit release, realm-admin release and removal from the last qualifying group. |
| Mail and trust (US4, SC-004) | Enable digests for both #help reviewers. Preview a digest link while signed out; observe no state change. Explicitly approve and trust. Verify the selected group, channel administrators' management rights, audit entry, one publication and the next eligible send bypassing review. Replay the other email; see outcome/time only. Test stale revisions, a sender-only withdraw link, a reused group and a role group. Verify reminder only after 15 offline minutes while pending and reviewer throttling per transport at ten minutes. |
| Classifier (US5) | Configure a development test service with the contract's synthetic replies. Inspect escaped test status, timing and excerpt limit. Test inherited, overridden and disabled modes. Exercise each verdict, a ten-second timeout, invalid JSON and a 5xx followed by recovery after 30 seconds. Edit or resolve before a delayed reply; no stale decision may apply. Verify unauthorized destinations are refused for live and test calls. |
| Admission and bulk | Exercise off, guest, member just below and exactly at the waiting threshold, moderator, administrator, skip group and bots with different owners. Deny posting before evaluating exemptions. Race admissions at 19 pending; exactly one slot remains. At 20, ordinary sends succeed, the next hold fails, and withdrawal frees one slot. Bulk decide 50 entries spanning channels with stale/unauthorized items and inspect individual results. Reject a 51-entry envelope before mutation. |
| Concurrency and retention (SC-005) | Use independent DB connections and a barrier for claim vs claim, approve vs withdraw, classifier vs human, and expiry vs decision. Check one terminal history entry, at most one Message and all-or-nothing trust membership. Advance the clock to 14 days and then 30 days after rejection. Verify expiry while claimed, authorized audit before purge, and removal of retained bodies and exclusive files after purge. A file also referenced by a published message survives. Replay due jobs and verify counts and outcomes. |
| Compatibility and reporting | Check web desktop and mobile widths, keyboard navigation, light/dark themes, supported native client, and an older send client. Reconnect during a transfer and compare state to fresh registration. In a fixture with known timestamps, differing decision sources, moderator deletion and a partner timezone boundary, compare daily counts, ratios, median, partner hours and GA deletion fraction to hand-calculated values. |

## Automated regression checks

From the provisioned checkout run these existing entry points alongside the new feature-specific tests added by the implementation. The API command runs the repository's documented examples.

```bash
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_events zerver.tests.test_upload
./tools/test-backend zerver.tests.test_upload_local zerver.tests.test_upload_s3 zerver.tests.test_openapi
./tools/test-api
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

Use transaction-aware tests with actual PostgreSQL locks for races. Freeze time in worker tests and assert recipient payloads, database rows and post-commit events separately. Run browser and device acceptance against the implementation before enabling a partner realm.


## External release validation

Native acceptance requires a compatible build of the separately released mobile client on a device.
Record the mobile build and server feature level when testing sender placeholders, queue decisions,
delegated access, reconnect, settings, history and signed-out email flows. The browser phone-width
check exercises the responsive web client.

Partner validation requires the participating realms, their declared time zones and working
schedules, the pilot interval and the evaluation cutoff. The statistics page computes aggregate
metrics for configured partners. Record the observed median and moderator-deletion fraction
at the GA cutoff. The local fixtures verify calculations but cannot establish the GA outcome.

The web onboarding suggestion treats an open-signup organization as new during its first
seven days. Selecting the suggestion fills in the policy for #general. The administrator
must save the change to activate it.

The repository test runs exercise PostgreSQL races, migrations, registration snapshots,
local and S3 attachments, mocked classifier transport, API schema, Node, and Chromium
at desktop and phone widths. The rollback test disables the realm flag with pending items,
then transfers and approves an item. Production scheduler execution, device parity, and
partner outcomes still require their respective environments.
