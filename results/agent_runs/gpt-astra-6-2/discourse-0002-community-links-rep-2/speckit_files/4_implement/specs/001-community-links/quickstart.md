# Validate Community Links on two sites

Run this guide after implementation. Prepare two independent Discourse development installations A and B at mutually reachable HTTPS addresses with trusted certificates, distinct databases, Redis namespaces and upload stores. Each needs an admin, category manager, ordinary member, restricted category and running background jobs. Create an active account on both sites with the same primary email and a second author only on B.

In each configured development environment, from the repository root:

```sh
bundle install
pnpm install
bin/rails db:prepare
bin/dev
```

Run the plugin suites from a development checkout with its test database configured:

```sh
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test/javascripts
```

Use the [management contract](contracts/management.md) for roles and the [peer contract](contracts/peer.md) for expected responses. Use frozen time and controlled worker execution in job/request specs for multi-day boundaries.

1. **Pair and consent.** Confirm the plugin starts disabled. Attempt enablement with category group moderation off, follow its prompt, then enable it on both sites. Invite B from A. Verify B’s preview and confirm. Reuse the code and test a separate seven-day-old invitation. Both fail. There should be no posts exchanged yet. Seed 35 eligible topics per root and one excluded post of each kind. Propose receive-only from A, reject an ordinary member’s acceptance, then accept as B’s manager. Only B’s newest 30 eligible topics and their eligible posts appear on A. Post during backfill and verify one copy. Repeat on fresh roots with zero backfill and two-way sharing.
2. **Follow a conversation.** Start a topic with an image, reply from the matched account and from the unmatched author. Verify attribution, partner badge/profile, search, digest eligibility and preference-controlled notifications. Edit raw text and tags, reply to the imported reply and move the topic out and back. Compare ordered posts and parents, including simultaneous replies; unrelated destination topics stay local. Create a future subcategory and check its mapped path and local permissions. Disable the media origin and open the successful copy as an authorized viewer. Verify access is denied to a viewer outside the restricted category.
3. **Moderate.** Close, pin, unlist, archive, delete and recover on the two-way bridge. Compare state on both sites. Flag a shared post and resolve concurrently from each queue; exactly one outcome wins. Test a one-way bridge with a reverse-direction flag. Change the partner moderator role and deliver the next author update. Verify the bridge group loses that membership.
4. **Interrupt.** Pause with work in flight, add replies and run both workers. Expect no sends or applies after each peer acknowledges pause. Resume before seven days, then verify one delivery per reply. Repeat beyond retention and inspect the visible failure. Unlink with a signed event in transit; test events just before and at removal, and arrival just before and at 72 hours. Verify the strict boundaries, ended labels, retained reading and loss of bridge authority.
5. **Inspect health and failures.** Rotate credentials and test previous-key acceptance on either side of the 24-hour boundary. Force a media failure, a missing parent and a retryable send failure. Inspect sanitized errors, attempt intervals, daily totals, median latency and last success in each direction. A later edit should retry media import. Exercise approved private media and a redirect to an unapproved endpoint; unrelated links must receive no private access. Check staff actor attribution.
6. **Measure acceptance.** Drive 20 independent live text changes/second/site for ten minutes on healthy partners, including concurrent replies to the same topic. Record commit-to-visible p95 on synchronized clocks, verify ≤5 seconds and compare settled eligible thread state and ordering. Keep media duration and backfill separate. Repeat crash/restart between commit, send, receipt, apply and acknowledgement; verify one post, notification or review item per logical event.

For launch reporting, count distinct active site IDs, active bridges per link, mirrored posts per week and matched/shadow proportions. Compare creation-to-first-eligible-reply time for bridged and unbridged topics on the same site, reporting unanswered counts separately. Count Northwind partner-origin replies divided by all replies in its bridged categories. At GA+90 days compare active sites and reply share against 150 and 30%, and support-ticket volume against the preceding equal window using the same cross-post ticket classification (target 50% reduction). Local reports provide the inputs; the release team aggregates participating sites and support records.

## Qualification record, 2026-12-25

The self-hosted run used checkout `b69b9c02e63`, Ruby 4.0.10, PostgreSQL 18, trusted HTTPS certificates, and separate site databases and background queues. The two sites confirmed each other's identities, accepted a two-way bridge and each imported exactly 30 of 35 seeded topics. A second, zero-history receive-only/send-only agreement propagated pause, resume and removal. Two simultaneous invitations for one available slot returned one 201 and one 409.

An initial ten-minute run used four writer threads per site. North committed 5,587 changes during the window and South committed 5,601. At cutoff, North had applied 382 inbound text changes with p95 of 100.26 s and South had applied 1,633 with p95 of 187.32 s. These latency samples omit undelivered changes. Both the requested input rate and the latency target failed in this run. Development worker class-reload failures appeared in the retry queue. During the run, the delivery table and its indexes grew from 4,530,176 to 8,290,304 bytes on North and from 4,882,432 to 8,593,408 bytes on South between the intermediate and final readings.

The repeat run isolated Redis databases and worker pools for each site and restored both sites from the same paired fixture. Four independent writers per site each committed five title edits per second across disjoint subsets of 30 local topics. Each site also posted a reply to the same thread while the writers ran. Both replicas preserved the two distinct replies, their parent and the same causal display order.

In that run, South committed 12,000 changes and North committed 11,504. All settled. Inbound p95 was 0.448 s on North and 0.522 s on South. A local writer lost a database deadlock with an incoming reply. The implementation now acquires the native topic lock before the replication map when applying incoming changes.

The two HTTPS sites also exchanged close, pin, unlist and archive changes. Competing flag decisions settled to the same approved outcome in both native review queues. An attachment copied to destination storage, survived soft deletion and recovery, and remained linked after a move into a new child, out of scope and back. An edit made outside the tree reached the existing copy in its last mapped category. An unmatched moderator received a staged local identity and bridge group membership. The next reply after demotion retained its parent and author while removing that membership. The destination indexed the post for search and included the topic in the native digest query after the editing grace period.

For the final measurement, join delivery rows to activity by link ID and event ID, select inbound settled live `state` events, and filter on the sender's `queued_at` in the half-open ten-minute window. Use `percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)` on the receiving site. Compare the resulting count with the source outbox count for the same window. After draining, compare titles by origin site and topic, inspect pending rows and count retained payloads. The database size includes both directions, receipts and indexes. On each receiving database, bind the two UTC timestamps and the stream IDs of the 60 benchmark topics before using this query. The stream filter keeps parallel moderation and attachment checks out of the latency sample.

```sql
SELECT count(*) AS visible_changes,
       percentile_cont(0.95) WITHIN GROUP (ORDER BY a.latency_ms) / 1000 AS p95_seconds
FROM community_links_deliveries d
JOIN community_links_activities a USING (link_id, event_id)
WHERE d.queued_at >= :window_start AND d.queued_at < :window_end
  AND d.stream_id = ANY(:benchmark_stream_ids)
  AND d.kind = 'state' AND NOT d.history
  AND a.direction = 'in' AND a.outcome = 'settled';
```

On the final implementation all eight writers completed 3,150 edits each over 630 seconds, producing 12,600 live changes per site at 20/s. In the ten-minute UTC interval [12:29:45, 12:39:45), North committed 11,999 changes and South committed 12,000. All were visible on the opposite site. Inbound p95 was **0.491 s on North and 0.497 s on South**, below the five-second target. The respective maxima were 2.741 s and 2.213 s. Concurrent replies converged in the same order, all 60 final topic titles matched, both outboxes drained and zero settled deliveries retained their payloads. The delivery tables with indexes reached 27,369,472 and 27,459,584 bytes respectively. Both sites then acknowledged credential generation 2 and unlink, retained the 60 topics, and South served the attachment with matching bytes after the North origin was stopped.

A separate database run killed worker processes with SIGKILL before source commit, after source commit, after the send lease, after inbox commit, during native post creation and immediately after successful apply. Restarting and resubmitting produced one native post, one settled activity and an empty receipt payload. The source transaction that died before commit left no topic or outbound delivery.

The recovery suite exercises replay after native transaction rollback, loss of a sender response, deferred receipt polling and duplicate submission after settlement. It checks native post, watching-user notification and review-score counts. The secure-media cases exercise the restricted upload store, cross-host redirects, size and timeout failures, edit-time repair and reuse when the peer is unavailable.

The North reporting fixture returned one active peer, one active bridge and 30 matched imports in the preceding week. Its 60 bridged topics and six unbridged topics were unanswered, producing a null response-time mean for each cohort. Both reply-share counts were zero. After the conversation checks, North reported 32 matched imports, 2 partner-origin replies out of 6, and 61 unanswered topics among 63 bridged topics. Its answered bridged topics averaged 741.67 seconds to first reply, and all seven unbridged topics were unanswered. South reported 35 matched imports, two shadow imports and 4 partner-origin replies out of 6. Each site reported one active peer and one active bridge. A release-wide 90-day result requires participating-site and support-ticket data.

All six plugin migrations ran against a checkout schema with no Community Links tables. The final checkout passed 127 RSpec examples (plugin and core HTTP suites), eight QUnit acceptance tests, the plugin TypeScript build and repository lint. Five existing staged-user and slow-mode regression examples also passed. A local multisite run with two databases under one Rails process verified independent enablement settings, site identities and partner directories.

Hosted deployment and release 3.7 qualification remain open. This checkout identifies itself as 2026.12, and the available upstream refs contained no Discourse 3.7 release tag or branch. No hosted qualification deployment was supplied.
