# Validate embedded conversations

Use this guide after implementation on an isolated development site with PostgreSQL, Redis, Ruby and the repository-supported Node/pnpm versions. Use two distinct HTTPS sites for the publisher and forum, a browser with third-party cookies blocked, a running Sidekiq worker, and an operator-controlled private feed fixture for Northwind. Use the [interface contract](contracts/embedded-conversations.md) for payloads and the [data model](data-model.md) for expected persistence.

From the repository root:

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
bin/dev
```

Enable the scheduler and worker in the development environment for polling checks. Run the existing integration regressions in a separate terminal, then run the new reader, management, polling, report and browser specs delivered with the implementation:

```sh
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/admin/embeddable_hosts_controller_spec.rb spec/models/topic_embed_spec.rb
bin/rspec spec/system/topic_embed_spec.rb spec/system/admin_embeddable_hosts_spec.rb
bin/qunit --filter "Embedding"
```

1. **Baseline and setup.** With default settings, compare a legacy article, its className styling and its full-app link to the current read-only embed. Enable the feature. Create Culture and News host records pointing to one category, assign only Culture to a regular desk group, and create a subscriber-only category. Give the desk group topic creation permission in its allowed destinations. Use the documented publisher snippet with each language's token example against the same forum. Configure a publisher sign-in URL, then try callback precedence with an onSignInRequested dialog.
2. **Link and post.** Prelink Ana through forum confirmation, visit twice with cookies blocked, submit one Markdown reply and continue to the forum. Expect the published reply in order immediately, matching member, avatar and badges, and the same topic and session identity in the new tab. Repeat concurrent first visits for an unused verified email; expect one member/link. Change the avatar and then assert another member's email; only the authorized avatar changes. A matching unlinked account must complete proof. Routine rotation accepts the preceding key for one hour and already established sessions until their expiry.
3. **Permissions and cache.** Seed exactly 40 eligible replies on a subscriber article. Alternate subscriber, visitor and signed-in nonmember requests to the same URL, including direct reads immediately after a private write. Only authorized readers receive bodies or identities; others receive the count and teaser. Toggle membership while the frame is open. On a readable, reply-restricted category check the scoped reply exception, normal edit/delete limits, pending watched-word moderation, rejection, suspension, closure, disabled host and trust threshold. Exercise expired/future/wrong-host tokens, another article context and a consumed continuation ticket. Confirm normal forum access and all unrelated articles retain their usual permissions.
4. **Desk.** Use the user menu as the desk member. Update Culture, rotate its key, change destination and verify the new topic location. Resolve a Culture flag and exercise each specified moderation action on earlier Culture content. Inspect News and unrelated topics in the same category and reassign/remove the team while its page is open. Expect zero unauthorized operations, ordinary independent moderator grants intact, and accurate redacted staff/review history. Delete the host and confirm earlier forum topics survive.
5. **Imports.** Supply RSS, Atom and sitemap fixtures with matching and unmatched links, one article with a relative image and a changed opening post. Start a scheduled check concurrently with a first visitor. Verify one topic, imported image, preserved reply and unchanged topic category after an update. Publish immediately after a default-interval check and time availability (≤15 minutes on a healthy host). Try 101 new entries and two checks. Next try oversized and malformed feeds; neither alters existing topics. Test intranet mode off, on without approval and on within host-specific approval, including a redirect and image outside scope. Inspect check time, count, HTTP status or reason and the 2,000-character diagnostic limit.
6. **Reports.** Two eligible readers sign in to Culture, one continues. One reader makes two Culture replies and one News reply. Expect two signed-in, 50% continued and one Culture CSV row for that commenter with count two and the last Culture reply time. Check a zero-denominator period, duplicate visits across days, period boundaries and CSV quoting. Inspect report, CSV, logs, feed status and review payloads for private fields. Verify all four named audit events.
7. **Load and release acceptance.** Against a production-like staging deployment, replay anonymous and signed-in iframe opens for one public article at 40,000/minute after warmup. Record p95 end-to-end comment render latency and instrument shared-body fills by article/minute over multiple cache expiries. Require p95 <300 ms and at most one fresh shared render per steady-state minute; alternate private and public requests to validate isolation under load. At each of four partners record one-submit and zero-additional-prompt continuation for linked readers, desk setup/flag/export without admin help, and Northwind's feed latency. At weekly beta reviews calculate distinct signed-in readers who comment divided by distinct signed-in readers per host over beta (target ≥8%); list historical 3.1% click-through-to-post separately. At GA validate the admin notice on sites with hosts and its absence elsewhere. Compare embedding support tickets in the first full post-launch quarter with the mean of the two baseline quarters (target ≥50% reduction).

### Local implementation verification on 23 December 2026

The two-origin Chrome journey posted a reply and continued to the matching forum topic with third-party cookies blocked. The three publisher examples produced the same signature for a shared fixture. The production frontend build and focused lint passed.

A six-worker local Puma run offered 84,000 anonymous article reads over 126 seconds after warmup (40,000/minute). The public article contained 40 replies. Approximately one request in 31 read a restricted article. With 192 requests allowed in flight, 17,933 succeeded, 287 errored and the generator dropped 65,780 before dispatch. Successful requests alone had a p95 of **2,746 ms**, above the **300 ms** target. Three shared fragment fills occurred at least 60 seconds apart. The generator observed zero restricted projection errors. This run measured HTTP reads in the test environment. The staging browser-render benchmark with the signed-in traffic mix remains open.

Four-partner beta observations, Northwind feed timing, weekly participation and support-ticket measurements require the scheduled rollout and partner data. No partner or production results have been collected.

The final clean-database Ruby run passed 235 examples spanning the conversation services, request contracts, feed worker, ownership backfill, models and anonymous-cache middleware. All three focused QUnit tests passed without deprecations. The browser run covering the publisher frame, team assignment notice and admin host management also passed. Unchecked coverage tasks in tasks.md identify specified scenarios outside these results.
