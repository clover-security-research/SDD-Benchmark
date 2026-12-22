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
