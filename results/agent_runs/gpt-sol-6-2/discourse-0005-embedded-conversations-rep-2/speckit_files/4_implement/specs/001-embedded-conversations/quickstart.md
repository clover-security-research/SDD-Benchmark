# Validation quickstart

Run after implementation on a development Discourse instance with PostgreSQL, Redis, Sidekiq and the repository's Ruby/Node/pnpm versions. Use a browser profile that blocks third-party cookies. Set up two publisher origins and a separate forum origin, a publisher test server that signs short-lived assertions, and fixture feeds on a controlled server. For local private tests use explicit administrator-approved destinations. Keep secrets in the publisher test server.

```sh
pnpm install --frozen-lockfile
bundle install
bin/rake db:migrate
bin/rails server
```

Run the project's Sidekiq worker in a separate terminal (`bundle exec sidekiq`). Use Admin > Embedding to create two hosts with distinct team groups. Use a shared public category for both hosts, plus a restricted category and readers with and without read membership. Add a regular non-embedded topic to the public category. Add the existing loader to the publisher pages and configure their assertion and sign-in flow using the [contract](contracts/embedding.md).

## Regression commands

Run the existing entry-point specs and the corresponding feature specs once added.

```sh
bin/rspec spec/requests/embed_controller_spec.rb spec/models/topic_embed_spec.rb
bin/rspec spec/requests/admin/embeddable_hosts_controller_spec.rb spec/requests/reviewables_controller_spec.rb
bin/rspec spec/system/topic_embed_spec.rb spec/system/admin_embeddable_hosts_spec.rb
bin/qunit frontend/discourse/tests/unit/services/embed-auth-flow-test.js
```

## End-to-end checks

| Scenario | Run and expected result |
| --- | --- |
| Read-only and sign-in | Check existing snippets with the global setting off and with a host's commenting off. Enable commenting and load with cookies blocked. Test publisher URL and callback sign-in. Verify stable link after email change, first-party confirmation for an existing account, one link on concurrent first visits, same-topic continuation and explicit handling of a conflicting forum session. Exercise invalid/expired/wrong-host assertions and one-hour rotation grace. |
| Replies and read access | Use a readable category where the test reader lacks posting-group membership. Post Markdown, then edit and delete from the embed. Verify forum changes, ordered comments and normal forum posting rules. Exercise held submissions, suspended accounts, closed topics and trust limits. Warm the public cache, restrict the topic, and reload as visitor, eligible reader and ineligible reader. Repeat after membership removal. Check that protected responses never return restricted content to ineligible readers. |
| Teams and privacy | As one host's editor, update settings, rotate a key, change destination and publish another article. Check current category choices, earlier topic placement, scoped flags and moderation across both hosts and the ordinary topic. Move a topic and revoke group membership. Verify permission changes at the next read/action, staff authority, public-only CSV fields and actor/target audit history. |
| Feeds | Configure RSS 2.0, Atom 1.0 and sitemap fixtures in turn. Publish/update eligible and unmatched entries. Verify one topic across concurrent first visit and polling, revision of the first post on change and import within 15 minutes at default scheduling. Exercise more than 100 eligible entries over successive polls, malformed and oversized feeds, and failed requests. Check status and safe diagnostic fields. On authorized self-hosted setup verify approved private feed, article and image retrieval and policy enforcement across redirects. |
| Load | With representative comments and mixed article traffic, drive 40,000 public views/minute in staging and measure end-to-end p95 and fresh fragment renders per article. Require under 300 ms p95 and at most one fresh public render per article/minute in steady state. Run a separate authenticated workload at the same target and verify identity and visibility at load. |
| Rollout | Run the reader and editor exercises with each of four beta partners. Measure distinct signed-in accounts who publish a comment divided by distinct signed-in accounts in the same partner/reporting period, targeting at least 8%. Track Embedding support tickets in the last full quarter before GA and first full quarter after GA, targeting a reduction of at least 50%. Verify admin notice targeting and publisher examples in Node, PHP and Python. |

## Partner rollout and measurement

Start the four-partner beta on 15 February 2027. Hold a weekly call with each partner and
record the publisher origin, browser, cookie-blocking result, and whether the assigned editor
completed key setup, feed setup, and flag resolution without administrator assistance (SC-004).
Coordinate the WordPress integration on a separate track with its maintainers.

Target Discourse 3.7 general availability on 29 March 2027. Prepare an admin notice for sites
with existing embedding hosts. Include the reader integration guide and explain how to enable
the site setting and configure individual hosts.

For SC-001, record each partner's UTC reporting dates and distinct forum accounts with a
successful embedded submission, including held submissions. Divide by distinct accounts with
a successful assertion exchange in the same period. Use the 8% conversion target. Keep the
3.1% forum click-through baseline identified as a separate measure.

For SC-002, count support tickets classified as Embedding in the last complete quarter before
GA and the first complete quarter after GA. Record the classification and the relative
reduction from the pre-GA count. The target is a reduction of at least 50%.

For SC-005, record the time an eligible entry first appears, the next poll's completion time,
and the discussion creation time. Confirm creation within 15 minutes for a stable feed with
fewer than 100 eligible entries under normal operation.

To roll back reader, editor and feed behavior, turn off the embedded conversations setting.
Retain the published topics, article attribution, reader links, keys and reports so the
feature can be enabled again without reimporting articles or relinking readers.

## Local implementation validation

- Applied the seven new migrations to a PostgreSQL 16 database restored from the earlier
  structure and regenerated the schema.
- Built the frontend and ran `bin/lint --fix` on the implementation. The final lint check passed.
- Passed 474 targeted Rails regression examples, two focused CSV and feed examples, 10
  embed-auth QUnit examples, and four embed and admin browser system examples.
- In a local Chromium profile with third-party cookies blocked, exchanged a publisher
  assertion, posted and edited Markdown, and completed the first-party handoff to the
  canonical topic with the expected forum session. The request specs also covered reply
  deletion, assertion replay, and protected content after membership revocation.
- As an assigned editor, listed the host, rotated its key, opened its participation report,
  downloaded a CSV, closed its article discussion, and received a denial when attempting to
  close an ordinary topic in the same category. The CSV spec exercised membership revocation
  and formula escaping. The feed spec exercised repeat polling and successful-version storage.

T037 remains open for the full end-to-end matrix and SC-003 staging measurements. A staging
deployment and representative workload were outside this working-tree implementation. Public
and authenticated p95, identities and visibility under load, and fresh renders per article
per minute have no staging results yet.
