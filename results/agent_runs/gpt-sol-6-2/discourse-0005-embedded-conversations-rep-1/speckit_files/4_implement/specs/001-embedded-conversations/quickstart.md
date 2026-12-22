# Embedded Conversations Validation

Run after implementation in a Discourse development checkout with the pinned Ruby and pnpm toolchain, PostgreSQL, Redis, and a browser profile with third-party cookies blocked. Use HTTPS for the forum and distinct publisher origins, with locally trusted certificates. Give the worker access to test publisher endpoints. Use a self-hosted dev instance for the approved intranet scenario.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
bin/ember-cli -u
```

Run the existing embed request suite and new feature specs through `bin/rspec`; run the corresponding frontend suites through `bin/qunit`. Use `bin/lint --fix` on implementation files before handoff.

```sh
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/reviewables_controller_spec.rb
bin/qunit frontend/discourse/tests/unit/services/embed-auth-flow-test.js
```

Run a Sidekiq worker with `bundle exec sidekiq` in a separate terminal if the development launcher does not start one.

## Seed and exercise

1. Create two hosts targeting one shared public category, a restricted category, a team assigned to only one host, and user accounts covering existing links, new readers, authorized subscribers, visitors and independent moderators. Seed an article and flagged replies for each host. Verify legacy embeds with the site flag off, then turn the flag on and verify commenting remains off until enabled per host.
2. Issue a key and use a Node, PHP or Python example to publish a test credential server-side. Exercise first-time and returning identity, existing-account proof, changed email claim, concurrent initial linking, expired and wrong-host credentials, overlap and revocation. Verify in-frame commenting, post ordering, pending moderation, edit/delete time limits, draft recovery and the category reply exception. Confirm unrelated restrictions still apply and continuation respects both active account switching and login eligibility.
3. Warm the public cache, then move the topic to a restricted category. Load with an authorized reader, remove membership and load again as that reader and a visitor. Inspect response bodies, headers and network requests for restricted content and author fields. Confirm private no-store on protected and count-only responses, and test write and continuation authorization after the move.
4. As the assigned editor, change allowed settings and handle an assigned flag in the standard queue. Check unrelated host and topic access directly and through queue counts, detail and action endpoints. Remove team membership and confirm the old grant disappears while any independent moderator grant still works. Inspect staff and review histories for actor, host and secret redaction.
5. Serve fixtures for RSS 2.0, Atom 1.0 and sitemap with last-modified values. Set an eligible host due and run the scheduled worker with the test clock. Verify each format creates a topic on the first successful check without page traffic and updates the original first post on a revision. Repeat with concurrent visits/checks, duplicate entries, more than 100 new entries, malformed data and responses over 5 MB. Verify status and sanitized excerpts. With approved intranet origin, test feed, article and image retrieval including denied destinations, while retaining standard outbound controls for avatars.
6. Seed activity in and out of a chosen UTC period across hosts and restricted topics. Confirm dashboard calculations and export row counts, timestamps and public field allowlist against [host contract](contracts/host.md). Verify that a revoked reader's articles are still governed by report-viewer visibility and that revoking the editor's team access blocks downloads.
7. Against a representative seeded deployment, warm one public article and send 40,000 visitor views per minute. Record p95 and origin render counts for at least several cache windows. Run representative signed-in traffic and measure its p95 independently. Acceptance is below 300 ms for both and at most one warm public origin render per minute. Confirm all four partners complete the cookie-blocked scenario and one editor per partner completes setup and flag handling after initial delegation. Review 30-day conversion against the 8% target with the differing historical 3.1% denominator labeled. Compare Embedding-tagged tickets across the two full quarters before and after GA against the 50% reduction target.

See the [reader contract](contracts/reader.md) for credential and response expectations and the [data model](data-model.md) for state and attribution.

## Rollout and measurement

- Coordinate the WordPress companion release with WP Discourse maintainers. Core's PHP signing example can be exercised independently.
- Target beta on 15 February 2027 with Meridian, Northwind, Fieldnote and Larkspur. Schedule weekly partner check-ins during beta. Track the cookie-blocked reader run and the delegated editor setup and flag-handling run per partner.
- Target GA on 29 March 2027 in Discourse 3.7. Capture the two full pre-GA quarters of Embedding-tagged support tickets and compare them with the first two full post-GA quarters.
- For the 30-day partner cohort, measure unique signed-in embedded readers who made an accepted embedded comment divided by unique signed-in embedded readers. The historical 3.1% rate used unique **Continue discussion** clickers as its denominator.

The partner runs, traffic measurements and release-window results are pending. No partner acceptance or conversion and ticket outcomes have been recorded.

## Implementation verification

- Local validation used Ruby 4.0.0, Node 22.22, pnpm 12.11.2, PostgreSQL, Redis, and Chromium. All four migrations applied to the pre-feature schema. The migrated embedding tables and indexes matched the checked-in SQL when loaded into a separate database.
- The Rails request and service coverage exercised legacy embeds with the feature off, credential expiry and revocation, existing-account proof, cross-host writes, category permission exceptions, restricted output after a category move or membership removal, delegated flag handling, key and settings audit redaction, feed retries, reporting, and CSV isolation across UTC boundaries.
- Two local HTTPS publisher tabs with third-party cookies blocked converged on one reader identity. The reader created, edited, and deleted a comment, saw the list refresh, and opened the discussion in a first-party tab signed in as the same reader.
- A local approved private origin served RSS, Atom, sitemap, an article, and its image. The checks reused the original discussion, rejected an out-of-origin redirect and a decoded response over 5 MB, and ignored stale configuration. Concurrent imports reused one canonical discussion.
- The production frontend build, TypeScript checks, QUnit, and repository linting passed. The public and signed-in p95 and warmed origin render counts require representative traffic. The partner acceptance and conversion and support-ticket measurement windows remain open.
