# Message Review validation guide

Run after implementation in a provisioned Zulip development checkout. Use a disposable realm, two channels including a private channel, an admin, two reviewers with different assignments, a subscriber without review access, and guest, recent, established and trusted senders. Set the new-member threshold to seven days. Use a test mailbox or Django mail capture and an operator-approved classifier fixture. For timed paths use a controlled clock in automated tests.

```sh
./tools/provision
./tools/run-dev
```

Open the development server URL printed by run-dev. The commands below use the planned backend test module and existing web test runner.

```sh
./tools/test-backend zerver.tests.test_message_review
./tools/test-js-with-node
./tools/lint
```

| Scenario | Steps and expected result |
| --- | --- |
| Hold and bypass | Send as a guest, six-day member, exactly seven-day member and trusted sender. First two are held and last two deliver. Repeat for a bot, denied posting, an unsupported client, scheduled execution and a sender at quota. Confirm DMs and ordinary edits are unaffected. |
| Recipient privacy and approval | Include an attachment, mention and alert word. Compare ordinary fetch/search, feed, unread, recent conversations, inbox, digests, push, reconnect and direct file retrieval before approval. Expect zero disclosure. Edit and approve. Expect one ordinary message with original sender and time, latest revision and normal delivery notifications. |
| Claims and bulk | Race two claim requests. Transfer to an eligible reviewer who does not normally review the channel, then expire the lease and verify access removal. Try an ineligible private-channel recipient. Run 50 mixed-channel decisions including conflicting and stale items. Check one outcome per item and race human decisions against edits and repeat requests. |
| Trust and permission changes | Approve & trust with no skip group, then send again. Verify the new channel-admin-controlled group and bypass. Verify failures roll back trust and delivery for revoked posting, archived channel, name collision, and system groups. |
| Sender actions and retention | Edit topic and attachments and verify both views refresh. Claim and release and compare the sender labels. Withdraw and restore without altering existing compose text. Advance to the 14-day and 30-day deadlines and check expiry, reason, content removal and preservation of unrelated attachment references. |
| Email and mobile | Verify 15 minutes continuously offline, idle-connected suppression, reset on reconnect, and at-most-once waiting email. Verify reviewer per-type throttles and payloads. Open links in a signed-out mobile browser and simulate passive preview, stale revision, revoked access and replay. Check explicit valid approval once and verify the mobile queue refreshes. |
| Classifier | Exercise inherited, overridden and disabled settings, approved destinations and rejected redirects. Test each verdict, edited and already resolved revisions, ten-second timeout, one delayed retry and inert bounded test preview. Verify no attachment contents leave the server. |
| Rollout and reporting | Gate the feature by realm and toggle availability with existing held work. Verify Off defaults, admin suggestion, content-free audit records and daily metrics with known input. Verify moderator deletion attribution survives message deletion and review-content purge. |

Use the [interface contracts](contracts/interfaces.md) for request details and the [data model](data-model.md) for lifecycle boundaries. During browser acceptance, follow .claude/rules/ui-testing.md and the visual-test skill across sizes, themes, keyboard navigation and translated text. Partner acceptance also measures hold-to-approval under ten minutes in working hours, under 1% moderator deletion within 30 days and at least 90% unassisted first-attempt mobile email approval.

## Implementation evidence

The development checkout was provisioned and the review workflow was exercised in a disposable organization. The backend suite uses a controlled clock for the new-member boundary, captured mail for waiting notifications, and an approved classifier fixture with a mocked transport. The development organization needed an explicit reviewer group because its default channel administrator group was Nobody. Held messages stay off by default in migrated and new channels.

The focused backend suite covers the capability response, exact threshold, quota, scoped file downloads, approval, claim and sender mutations, scheduled holds excluded from exports, signed-out email grants, mixed-channel bulk results, trust, waiting email deduplication, classifier review verdicts, availability rollback, and reporting. The bulk test submits 50 items across a public and a private channel and checks the order of successful, inaccessible, and stale outcomes. The Node suite exercises the distinction between held and ordinary send responses, queue counts, and stale snapshot rejection after access loss.

The waiting mail worker uses the durable last-connected heartbeat and waits for a known offline interval. The signed-out action page permits referrers for same-origin form submissions so Django can check the origin and CSRF token. It suppresses referrers on cross-origin requests. The classifier destination registry and pending quota are deployment settings. Human review works with an empty destination registry.


Desktop Chromium runs verified the channel settings picker, placement of a held sender row before a later delivered message, the reviewer queue, approval, and sender outcome reconciliation. A signed-out 480-pixel Chromium run submitted an approval confirmation and reopened the grant to see only the approved status. These checks used the local Server checkout. Flutter acceptance remains pending.

The focused backend suite passed 27 tests. The full Node suite, TypeScript check, Django system check, migration consistency check, and changed-file lint passed. The lint run skipped the commit-message check because the checkout lacks `upstream/main`.

## Release gates

| Date | Gate | Evidence still required |
| --- | --- | --- |
| 2027-01-26 | Design-partner check-in | Confirm partner cohorts and working-hours calendars. |
| 2027-02-01 | Cloud partner access | Enable the selected realms and collect partner observations. |
| 2027-02-22 | Flutter queue milestone | Verify capability negotiation, fields, actions, reconnect and revocation including thumbnails, and signed-out phone approval in the shipped client. The Flutter client is maintained outside this checkout. |
| 2027-03-08 | Cloud and Server 12.0-beta1 availability | Verify packaged Server human review with the classifier registry empty and collect beta cohort measures. |
| 2027-05-17 | Target general availability | Evaluate a working-hours median hold-to-approval time below ten minutes, moderator deletion below 1% within 30 days, and at least 90% unassisted first-attempt mobile email approval. |

Full acceptance remains open for the external Flutter client, partner cohorts, and the expanded Node and backend race and revocation matrix in the task list. Moderator deletion attribution runs inside the existing archive transaction. Public classifier requests use Smokescreen. Explicitly approved private self-hosted destinations use literal addresses.
