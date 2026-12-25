# Validate Message review

Run these scenarios after implementation in an isolated, provisioned Zulip development checkout with PostgreSQL, queue workers, the development mail viewer, two browser profiles and a phone-sized signed-out browser. Use the development environment's local mail and notification capture, a permitted test classifier, a controllable test clock and separate database connections for races.

From the repository root, provision and start the server:

```sh
./tools/provision
./tools/run-dev
```

Create an open-signup test realm with a seven-day waiting period, channels #help and #other, an administrator, two reviewers (one for each channel), a six-day-old member and an ordinary subscriber. Enable the feature for this test realm. Start with review Off, send an ordinary post, then select New members on #help and the #help reviewer group. Leave skip group empty.

| Exercise | Expected observation |
| --- | --- |
| Send a topic post containing an upload and mention from the new member. Claim it, edit topic/text and replace the upload from the sender's browser. Reconnect both clients. | Sender sees one ordered placeholder that switches to In review. Reviewer sees the latest revision. Subscriber fetch/search, unread, Inbox, Recent conversations, ordinary digest, direct file URL and thumbnail reveal no held content. The mention alert contains only a safe conversation link and generic text. Removed file loses item access. |
| Race claims from two eligible reviewers using two independent requests. Transfer the winner's claim to the #other reviewer. Release, reassign and advance 30 minutes without reviewer activity. | One winner; both eligible reviewers see that owner. Recipient gets only the assigned item. Release, onward transfer and lapse remove that access. Sender edits do not postpone lapse. |
| Approve the corrected post while a second decision is submitted. Send another post and withdraw it while approval is attempted. | Exactly one terminal outcome per item. Approval creates one ordinary post with original author/time and latest revision. Normal reply/edit/reaction/move/delete permissions apply. Mention notifications already delivered are not repeated. A winning withdrawal leaves no post and offers explicit restore to compose. |
| Open reviewer digest links in a signed-out phone browser and preview them without submitting. Confirm Approve & trust, revisit the second reviewer's link and send again as the student. Repeat with an edit between digest and click. | Previews leave state unchanged. One confirmation publishes and adds membership; subsequent post passes. Later visit shows original outcome/time. Stale snapshot requires a fresh decision. A group-add failure rolls back both changes. |
| Reject with a reason. Keep a different sender offline for 15 minutes and use Withdraw in the waiting email. Advance a third item to day 14, then advance 30 days after each rejection. | Sender sees “Your message to #help was not approved” and reason. Waiting email arrives once. Withdrawal updates queue immediately. Expiry records Expired; purge removes retained content and exclusive files, and preserves content-free audit facts. |
| Test a proposed classifier, then submit/edit against approve, reject, review, slow, unavailable and 5xx responses. | Probe contains synthetic data and bounded plain-text output. Real calls match the [integration contract](contracts/integrations.md). A stale result cannot decide the new revision. Verify timeout, retry timing and human fallback with a fake clock. |
| Drive concurrent sends at the cap, send at exactly seven days, send as guest and bot, try Nobody with active policy, choose a role-based skip group and revoke a reviewer's membership. Bulk act on 50 mixed-eligibility items, then 51. | No extra pending row. Ordinary sends bypass the cap. Age/role/owner follow the configured policy. Settings reject invalid combinations. Trust control disappears for immutable groups. Current entitlement determines every read/action. Oversized bulk requests perform zero actions. |
| Compare daily report, reviewer badge and audit against the fixture's actual outcomes; repeat with an API reconnect, narrow screen, keyboard and dark theme. | Counts reconcile by channel and route. Reports count a terminal decision once. Reviewer-only notes are absent from sender history. Phone controls, focus, translated labels and notification preferences remain usable. |

Run targeted regression checks from a second terminal. Add the proposed review suite during implementation, including transaction races, attachment storage variants, timer boundaries, per-audience event replay and private email action tests.

```sh
./tools/test-backend zerver.tests.test_message_send zerver.tests.test_scheduled_messages
./tools/test-backend zerver.tests.test_message_review
./tools/test-js-with-node
./tools/test-api
./tools/lint
```

Run the new browser scenarios with tools/test-js-with-puppeteer. Validate the external native app against the same [client contract](contracts/client.md) when its build is available. Run additive migrations against a populated database while previous-version code still reads and writes ordinary messages.

## Verification in this checkout

The backend regression run covered 163 tests, including ordinary and scheduled
sends. The feature tests also exercise competing PostgreSQL transactions,
local and S3 upload access, stale email confirmations, classifier fallback,
retention and draining the queue after admission is disabled. During the
three additive migrations, previous-version code completed 33 ordinary
read-and-send iterations against a populated database.

The web and API client contract uses feature level `ZF-68fee0` on this
Zulip 14 development branch. The external native build, the Zulip 12
backport mapping and the dated partner, Cloud and Server rollout still
require release-owner verification. T039 and T042 remain open for those
steps. Production admission is disabled by default.
