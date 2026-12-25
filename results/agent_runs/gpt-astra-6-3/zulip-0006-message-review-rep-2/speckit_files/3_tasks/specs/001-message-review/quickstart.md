# Validate Message Review

Run after implementation in a disposable Zulip development checkout with PostgreSQL, RabbitMQ, local email capture, test push transport and a controlled classifier. Use a feature-enabled development realm. From the repository root run:

```sh
./tools/provision
./manage.py migrate
./tools/run-dev
```

In another terminal run the planned suite and regression checks:

```sh
./tools/test-backend zerver.tests.test_message_review zerver.tests.test_scheduled_messages zerver.tests.test_events
./tools/test-js-with-node
./tools/lint
```

Use separate browser profiles for an owner, guest, members aged six and seven days, two #help reviewers, a #legal-only reviewer and an unrelated subscriber. Use test fixtures and a controlled clock for ages and deadlines. Compare responses with the [contract](contracts/message-review.md) and stored state with the [model](data-model.md).

1. Set the owner threshold to seven days. Compare #help New members with an Off channel. Guest and six-day sends alone wait in #help. Exercise Guests, Everyone, exemptions, bots, denied posting, Nobody and unauthorized settings. Fill 20 holds across channels. Verify the next hold preserves composition, ordinary posting works and withdrawal frees a slot.
2. Hold a file and mention a subscriber individually, by group and via alert word. Inspect raw events and notification bodies for generic activity only. Edit twice while claimed. Check original feed position, reconnect counts and latest reviewer files. Try ordinary retrieval, search, feeds, digests, thumbnail and file URLs as the subscriber. Expect zero content. Advance offline time to 15 and 75 minutes for one waiting email. Repeat with intervening presence for none.
3. Transfer with a note to #legal and back. Check item-only access, sender note filtering, revocation on release or role loss and automatic release after 30 idle minutes. Race two independent database connections approving the same revision, then repeat against edit, withdrawal and expiry. Require one winning transition, exactly one ordinary message for each approval, original time and author, current files and no duplicate alert. Verify reactions, replies, moves, edits and deletion. Remove posting rights and confirm approval fails while rejection remains available.
4. Exercise trust with unset, shared, role and failing groups. Verify channel scope, warning, disallowed role trust and independent delivery success. Reject with a reason, expire at day 14 and advance 30 more days. Verify sender notices, audit metadata, private file cleanup and zero publication. Check withdrawal restore without a saved draft.
5. Capture repeated reviewer notifications over ten minutes. Verify throttling and three-item digest snapshots. On a signed-out phone preview, open, approve and replay links. Verify preview safety, team attribution, stale revision rejection and sender-only scope. Bulk reject 50 across channels with one concurrent conflict and check individual results. Reject 51 before changes. Repeat queue flows on mobile and web, narrow and wide, keyboard, light and dark themes.
6. Test synthetic input, malformed and oversized output and blocked destinations. Exercise inherited, custom and disabled classification. Return each verdict, delay past ten seconds, fail connection and return 5xx. Check one retry after 30 seconds only for eligible errors, human fallback for every failure and obsolete results ignored after edit or resolution.
7. Verify daily holds, median resolution, approval/rejection counts and ratio (undefined with zero rejections), classifier and email shares of decisions against fixture events. At GA evaluate each partner's local working-hours submission cohort using its supplied calendar. Require median approval under ten minutes, moderator deletions below 1% of pilot approvals and at least nine of ten reviewers completing hand-off, signed-out approval and owner identification independently. Check rollout dates and suggestion visibility with a simulated clock.
