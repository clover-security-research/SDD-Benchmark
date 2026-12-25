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
