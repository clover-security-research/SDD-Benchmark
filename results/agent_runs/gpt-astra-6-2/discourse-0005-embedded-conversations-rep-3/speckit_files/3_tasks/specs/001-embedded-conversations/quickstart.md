# Validate embedded conversations

Run these checks against the implementation in a disposable development site, then run the browser and load trials on a production-like deployment. The planning checkout contains the design artifacts.

## Environment and baseline

Use the repository-supported Ruby, Node and pnpm versions, PostgreSQL and Redis. From the repository root with a configured local database user:

```sh
bundle install
pnpm install
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/rspec spec/requests/embed_controller_spec.rb spec/models/topic_embed_spec.rb spec/lib/topic_retriever_spec.rb spec/requests/admin/embeddable_hosts_controller_spec.rb
bin/qunit frontend/discourse/tests/unit/services/embed-auth-flow-test.js
bin/dev
```

Run a Sidekiq worker with scheduled jobs enabled for the feed trial. Serve the forum and two publisher fixtures on separate HTTPS sites with trusted certificates. Provide an admin, a desk editor, a verified linked subscriber, a signed-in nonmember and a clean visitor profile. Give the two hosts distinct teams but the same destination category. Create one unrelated forum topic there. Configure a separate group-restricted category and an article with 40 visible replies. Supply each publisher with a server-side signing key and article configuration from the [reader contract](contracts/reader.md).

## Validation runs

| Run | Procedure and expected observation |
| --- | --- |
| Legacy and setup | Start with the flag off. Load an existing article and verify its read-only embed. Enable the site flag in admin Embedding, assign an ordinary team, open its host page and enable commenting. An unassigned host still shows the legacy view. |
| Public reader | Block third-party cookies. Load a public article as a visitor and use **Sign in to comment**. Verify both configured URL and host callback integrations. As Ana, publish Markdown where category posting alone is denied. Verify immediate post order, username, avatar and badges. Edit and delete within normal windows. Open full discussion in a new tab and verify Ana's normal forum account and same topic. Repeat with each partner browser. |
| Identity boundaries | Present expired, future, overlong and wrong-host assertions. Verify visitor state. Open two simultaneous first visits for a new verified email and check there is one link and account. Change the asserted email for that subject and verify the linked ID persists. With an unapproved issuer claiming an existing address, complete forum-controlled ownership proof. Rotate twice and check retired-key overlap, earliest-key retirement and established-session expiry using a test clock. |
| Restricted reader | Alternate warm-cache loads as subscriber, guest and nonmember. Only the subscriber sees replies. Inspect response bodies for the others: only 40 and the localized membership teaser. Remove membership after opening the composer and try submitting. Repeat after closing the topic, disabling the host and changing article ID. Confirm no new post. Lower trust below the threshold and verify authorized reading still works. |
| Desk | Use the [management probes](contracts/management.md). Give one group two hosts and another group a third. Verify menu discovery and removal, destination change, shared-category queue boundaries and actor-attributed audit history. Use dates on both sides of the CSV interval; check exact public columns and aggregates, including repeated readers and no activity. |
| Feed | Serve small RSS, Atom and sitemap fixtures over approved test origins. Publish without visiting and check for a topic within the default 15 minutes. Add a reply, edit the entry and poll again; verify the same topic, revised opener and retained reply. Run the backlog, image, redirect and failure cases in the [feed contract](contracts/feed.md). Observe sanitized status as the desk editor. |
| Disable | With a frame open and a poll queued, turn off the site flag and retry. Verify normal read-only embedding, no new delegated work, and intact accounts, forum permissions and topics. |

## Performance and release evidence

In staging, use a constant-arrival load generator at 667 views/second for at least five consecutive one-minute windows. Model a complete anonymous view (shell plus view request), using one article, locale and style. Include network response and client render time in browser samples. Capture p95 render latency, origin shared-render counts per window, cache misses and database query timings. Verify p95 below 300 ms and at most one shared render per minute. Repeat member/guest alternation during an access change at load, checking bodies for disclosure. Test successful posts against the freshly loaded response under the same load.

Record the browser matrix, partner desk outcomes, feed publication/import timestamps, load profile and measured results for SC-003–006. Use the event definitions and observation windows in [plan.md](plan.md) and the [management contract](contracts/management.md) for SC-001–002. These two outcomes require beta and post-GA observations.
