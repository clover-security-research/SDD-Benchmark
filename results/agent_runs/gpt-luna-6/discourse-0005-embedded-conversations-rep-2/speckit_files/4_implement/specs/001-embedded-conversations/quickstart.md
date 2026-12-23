# Quickstart: Validate Embedded Conversations

This guide describes the end-to-end validation run after the feature is implemented. It assumes a Discourse development instance with PostgreSQL and Redis running, one admin account, one host group, one restricted category and an HTTPS-capable test host (or local HTTPS proxy).

## Prepare the development site

1. Apply database changes and start the Discourse development server using the repository's normal setup:

   ```bash
   bin/rails db:migrate
   bin/dev
   ```

2. Enable the proposed `embedded_conversations_enabled` site setting and configure the default credential age, minimum trust level and 15-minute feed interval.
3. In the admin embedding page, register the test host, assign its team group and category, then generate a host key. Copy the displayed key into the host test server's secret store; confirm it is not returned by a later host read request.
4. From a member of the assigned group, configure the sign-in destination, enable comments and set up the test feed. Confirm the same group cannot create/delete hosts or change team assignments.
5. Use the integration contract in [contracts/host-identity-and-embed-api.md](contracts/host-identity-and-embed-api.md) to issue the host reader credential and load the iframe on the registered origin.

## Validate reader identity and comments

Run the focused server and browser suites:

```bash
bin/rspec spec/requests/embed_conversations_controller_spec.rb spec/services/embeddable_host_reader_authenticator_spec.rb
bin/rspec spec/system/topic_embed_spec.rb
```

Expected results:

- A valid signed-in host reader resolves to an existing forum user with the same verified email or creates one account, and repeated credentials reuse that link.
- The iframe shows the forum username and avatar, allows a permitted comment, and renders the created comment immediately.
- A visitor can read and follow the host's configured sign-in route. An expired, invalid, wrong-audience or wrong-host credential remains a visitor and creates no account.
- The scoped embed token cannot read or write another host's topic or invoke general forum API actions.
- Edit and delete follow normal post age, trust, rate, spam and ownership checks.

## Validate restricted category access

```bash
bin/rspec spec/requests/embed_conversations_access_spec.rb
```

Load one restricted article as a permitted member and one unauthorized reader, then remove/add group access and reload. The authorized member sees content and can comment if enabled. The unauthorized reader receives only comment count and the members-only teaser, with no post content or author data. The next request reflects changed membership.

## Validate host management and moderation scope

```bash
bin/rspec spec/requests/embeddable_hosts_controller_spec.rb spec/requests/embeddable_host_moderation_spec.rb
bin/qunit frontend/discourse/tests/acceptance/embeddable-host-management-test.js
```

Use two hosts that share a category but have different assigned groups. Verify that each host team can manage its own host and moderate only its associated topics, that one group can manage multiple assigned hosts, and that staff retain existing access. Verify that team assignment, key rotation, setting changes and report downloads create audit history without recording secrets.

## Validate feeds and private-network controls

```bash
bin/rspec spec/jobs/embeddable_host_feed_check_spec.rb spec/services/embeddable_host_feed_importer_spec.rb
```

Configure RSS, Atom and sitemap fixtures containing a new in-scope article and a changed article. Check that topics are created/updated in the selected category, one run imports no more than 100 entries, responses over 5 MB are rejected while streaming, diagnostics stop at 2,000 characters, and malformed/unavailable/out-of-scope feeds leave existing discussions available. Verify public hosts cannot reach private/loopback addresses or redirects. Repeat with a host explicitly marked intranet and confirm only its configured feed/article requests use the scoped exception.

## Validate reporting and full-discussion handoff

```bash
bin/rspec spec/requests/embeddable_host_reports_controller_spec.rb spec/requests/embed_session_handoff_spec.rb
```

Download a report for a period containing several commenters. Expect one row per host reader with comment count, last-commented date, public profile fields and stable host reader ID; assert that email and IP columns/values are absent. Confirm the download is audited. From the iframe, open the full discussion and verify that a one-time ticket establishes the same forum account in a top-level browser context; replaying or altering the ticket fails.

## Validate compatibility and performance targets

With the feature disabled, load a pre-existing embedded discussion and verify that its read-only output is unchanged and no host comment controls or team management actions are available. In the production-like embed load profile, measure p95 embed response below 300 ms at expected traffic and compare normal forum response times with the same baseline: target no more than 5% increase at 40,000 embedded article views per minute. Under normal feed availability, confirm a new article is represented within the 15-minute polling interval.

## Execution record

Attempted on 2026-12-22 in the implementation worktree. The focused RSpec command and required `bin/lint --fix` could not start because this environment has no Ruby executable (`/usr/bin/env: 'ruby': No such file or directory`). The standalone frontend checks passed: ESLint, Prettier, Stylelint, `node --check frontend/discourse/scripts/js/embed-application.js`, `git diff --check`, and `pnpm build`. `pnpm lint:types` did not complete: its Ember content mapper could not start child Node processes and reported missing type libraries. The focused feature scenarios and target traffic performance measurements could not run without the Ruby-backed application and services; do not treat this record as a production performance result.
