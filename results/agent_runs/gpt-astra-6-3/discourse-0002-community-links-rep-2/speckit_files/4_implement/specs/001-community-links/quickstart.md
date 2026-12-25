# Community Links validation

Run after implementation. Use two isolated development sites A and B with distinct databases, Redis namespaces, upload stores, verified HTTPS origins, synchronized clocks, mail capture and running workers. Use a third isolated site C for relay checks. Prepare admins, category moderators, ordinary members, matching active primary emails and a partner-only author. Use synthetic data.

## Setup and automated checks

From each checkout with repository Ruby and pnpm installed, PostgreSQL and Redis running and distinct site configuration, run:

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:migrate
bin/dev
```

In a separate shell with test databases configured:

```sh
RAILS_ENV=test bin/rails db:migrate
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test/javascripts
```

Expect green suites. Use frozen clocks and stubbed peer transport in job/request specs for exact boundaries below. Check the [contract](contracts/community-links.md) and [record invariants](data-model.md) after retries.

## End-to-end trials

1. Verify discovery is unavailable by default and enabling prompts for category group moderation. Enable both sites. Invite B, cancel preview, retry and confirm. Expect two active records and zero shared posts. Check expired, reused, wrong-target and incompatible codes, failed lookup retry, duplicate partner and eleventh reservation. Rotate and check old-key acceptance just before and rejection exactly at 24 hours.
2. Seed A with 31 active topics including a closed discussion and nested categories. Propose send-only. Verify reciprocal label, no pending transfer and ordinary member denial. Accept as B manager. Expect newest 30 with all eligible posts before a concurrent live update. Verify future child creation and blocked reverse flow. Repeat with zero history and a separate two-way pair.
3. Exchange replies, equal-time concurrent replies, title/raw/tag edits and reply targets. Move through a child, Archive, a C-linked category and back. Compare order and identities after retries. Expect no unrelated Archive imports or relay. Exercise close, pin, unlist, archive, delete and each reversal. Verify PMs, whispers, hidden posts, small actions, modified envelopes and unrelated topic references produce zero imports.
4. Check matched credit before and after primary email change, stable shadow reuse, handle collision, membership card, provenance, badge/stat effects and exactly one opted-in notification. Check unauthorized lists, search, digest, notification and file access. Confirm direct local posting restrictions still apply. Toggle partner moderator status and verify only category powers change.
5. Attach public and protected files, edit from both ends, then stop B. Verify successful A copies offline. Test over-limit, timeout, fourth redirect, unapproved host and private origin outside its grant. Expect original references, intact text and separate Activity failures. Fail daily discovery and verify last good branding persists.
6. Flag one post and race conflicting decisions. Verify one outcome and one set of effects per site. Pause one bridge, leave another live, resume before seven days and replay duplicates. Verify ordered single application, seven-day expiry, ten missing-parent retries, exhausted failure reporting, permanent removal and 30-day ledger cleanup.
7. Remove at noon. Deliver verified 11:59 work at 13:00, noon work immediately and distinct earlier work exactly 72 hours later. Only the first applies. Confirm dated notices, revoked roles, stopped outbound jobs and retained local reading. Compare audit actor/time and Activity counts and median against receipts.
8. Drive 20 eligible text changes per second per site for ten minutes with a test producer using ordinary authenticated posting APIs across multiple authors and topics. Measure enqueue to peer visibility with synchronized timestamps. Require p95 ≤5 seconds and exact eligible order and state after drain. Reconcile weekly attribution, cross-site share and first-reply cohorts against seeded counts.
9. Have Northwind, OpenGrid and Castell managers independently bridge, reply and resolve a flag after admin pairing. Record any extra admin help or second account as failure. At GA +90 days verify ≥150 distinct active sites, ≥30% opposite-origin Northwind replies and ≥50% fewer cross-post support tickets versus the preceding prelaunch 90 days.

## Implementation validation on 2026-12-25

The implementation uses the existing native post sort order for mapped replies. Stable post numbers remain the target of reply links. The review coordinator wraps native review execution through the plugin reload hook. Category managers use the same category-scoped screen from settings and category navigation. Private access requires an explicit private IP for the partner origin. The default remains off.

| Check | Result |
| --- | --- |
| Source checks | The standalone Ruby compiler accepted all 63 plugin Ruby files. The three YAML files parsed. Content-tag, Glimmer and Babel parsed 19 frontend and type files. Sass compiled the stylesheet. Git whitespace checks passed. |
| Isolated protocol checks | A temporary harness used Ruby 3.1, Active Record 7.2 and SQLite with migration version and JSON type substitutions. Two database shards and in-process transport exercised mutual confirmation. Replay, changed-body rejection, pause, resume, removal, private-address filtering, and the exact 24-hour previous-key boundary passed. These checks did not boot Discourse. |
| Repository checks | Test migration, plugin RSpec, plugin QUnit and changed-file lint with fixes all stopped at the Ruby launcher. The checkout requires Ruby 4.0. The environment has no project Ruby, Bundler, installed workspace JavaScript dependencies, PostgreSQL or Redis. A complete application build and type check remain unverified. |
| Trials 1–8 | No running HTTPS peers or worker cluster were available. Native posting, media permissions, notification delivery, concurrent moderation, replay under outages, and the 20 changes/second load target remain unverified. |
| Compatibility and beta | Discourse 3.7 compatibility has not been established. No independent sessions with Northwind, OpenGrid or Castell were available. Keep the feature off pending those checks. |

For rollback, turn off community links on each site to suspend discovery, requests and workers. Leave the plugin tables, maps, and locally created content intact. Before reenabling, review outstanding deliveries against their original retry deadlines and confirm category group moderation is enabled.

GA +90 measurements remain outstanding. Record distinct consenting active installations, Northwind's opposite-origin reply share with its denominator, and cross-post support ticket counts for both 90-day periods. No production results were inferred from simulated traffic.
