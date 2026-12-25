# Validation quickstart

Use after implementation on an isolated development site. These scenarios describe expected results, not completed tests. See the [contract](contracts/embedding.md) and [data model](data-model.md).

## Setup

With repository Ruby, Bundler, Node, pnpm, PostgreSQL and Redis available, run from the checkout root.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/rake admin:create
bin/dev
```

Use two HTTPS publisher origins on different sites from the forum, a browser blocking third-party cookies, a controlled feed server and the approved intranet gateway. Set forum timezone explicitly. Create two ordinary desk groups and editors, a subscriber group, a read-only subscriber category and a public category. Assign two hosts sharing a destination to different desks. Leave a third legacy host unassigned.

## Automated checks

Run existing regression coverage and proposed feature suites in a second terminal once implemented.

```sh
bin/rspec spec/requests/embed_controller_spec.rb spec/models/topic_embed_spec.rb spec/system/admin_embeddable_hosts_spec.rb
bin/rspec spec/requests/embedded_conversations spec/services/embedded_conversations spec/jobs/regular/poll_embedded_feed_spec.rb spec/system/embedded_conversations_spec.rb
bin/qunit --filter "Embedded Conversations"
```

## Walkthroughs

1. Check legacy rendering and custom styling with defaults. Enable the feature. Have each editor generate a key, configure sign-in and enable comments. Verify no key on reload. Approve trust for one host. Use publisher examples for Node, PHP and Python with identical claims. Confirm untrusted existing users require forum proof.
2. **SC-05** Test existing, new and anonymous readers. Verify account continuity, failed avatar fallback, concurrent first loads, changed email, visitor callback precedence and URL fallback. Submit Markdown without a popup. Check ordering, edit and delete windows, moderation queue and rejection messages. Explicit continuation alone opens the exact topic logged in. Repeat for all four partners.
3. **SC-06** Freeze time around issuance, expiry and the one-hour rotation boundary. Test invalid signatures, future, excessive lifetime, two rotations and established grants. Expect visitor-only fallback without mutations. Alternate subscribers and visitors on a 40-reply topic. Verify only count and teaser for excluded readers in every response. Revoke membership, close the topic or disable commenting mid-draft. Expect refusal and unchanged posts. Confirm normal category posting remains denied.
4. **SC-04 and SC-06** Have all four desks independently resolve a flag. Exercise every scoped action, swap host, topic and post identifiers, then remove membership, reassign and delete a host. Check immediate denial outside scope, preserved staff access, both histories and absence of secrets or private profile fields. Change destination and verify only future imports move.
5. **SC-07** Publish dated Atom, RSS and sitemap fixtures without opening articles. Measure publication to topic within 15 minutes at defaults. Verify approved internal images, denied unrelated redirects, disabled intranet mode, duplicate links, concurrent visits, revisions preserving replies and 101 new articles across two runs. Try malformed and oversized responses. Check safe truncated status and intact topics.
6. **SC-01** Seed one reader with three replies split 2 and 1 across articles plus another host and out-of-window activity. Expect total 3 and one commenter. Check inclusive export boundaries, exact public columns, zero-reader null and one continuation among two readers yielding 50%. Over 30 days measure distinct signed-in readers who comment divided by distinct signed-in readers per partner, targeting at least 8%. Keep historical click-through cohort 3.1% separate.
7. **SC-03** Replay a representative mix of hot public, private and personalized articles for ten minutes at 40,000 views/minute with browser probes timing frame start through visible comments. Record p95 below 300 ms and instrument fragment generation per article across workers. Verify at most one anonymous render per rolling minute including cold bursts and privacy changes.
8. Disable while jobs and grants are active. Verify writes, sign-ins, delegation and polling stop, restricted content stays protected and legacy embeds work. **SC-02** Check the one-time GA assignment notice and compare embedding ticket counts for the full quarters immediately before and after GA, targeting at least a 50% reduction.
