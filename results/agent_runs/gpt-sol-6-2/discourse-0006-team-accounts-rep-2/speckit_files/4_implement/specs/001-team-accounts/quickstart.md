# Quickstart — Validate Team Accounts

Run after the implementation lands. Use a local Discourse development checkout with the repository-pinned Ruby, Node and pnpm, and running PostgreSQL and Redis. Use a disposable site, a local mail catcher and, for mobile checks, a compatible DiscourseHub build authorized against a reachable test site.

From the repository root, install dependencies, apply the schema and run the dev server.

```bash
bundle install
pnpm install
bin/rake db:migrate
bin/dev
```

Create an admin, an existing non-admin moderator with posts and established credentials, two writers, an owner and an outsider. Create a team group with an incoming address, a team category, a second accessible category and a restricted category. Enable Team Accounts in site settings. Keep independent browser sessions open for each role.

| Scenario | Steps and expected result |
|---|---|
| Convert and recover | Convert from the admin user page. Compare ID, profile, staff presentation, groups and post history. Exercise the old browser session, direct password login, email-link login and configured social and DiscourseConnect paths. Each fails. Verify a duplicate group, ineligible account and cap collision leave the account unchanged. Revert with a fresh email, verify switching ends and recover via the captured reset email. |
| Publish and edit | As a writer pick the team and create a topic and reply. Check avatar, authorship, history and counters. As the second writer open edit text and edit a team post after it moves to the accessible second category. Verify revision grace and actor visibility, and keep a personal post as a control. Remove a writer with a composer open, then submit and reload. Submission is denied, draft is retained and the unavailable option disappears. |
| Review | Enable review, submit a topic and reply as a writer and verify that an unrelated reviewer and public viewer cannot see them. Approve one concurrently from two authorized sessions and reject the other. Expect one publication with approval time and original attribution. Repeat with the author removed before approval and with a destination that loses team access. Confirm pending items survive disabling review and cannot publish while the feature is disabled or after reversion. |
| Switch and roster | Switch as owner, reply to an inbox PM, change a preference, verify the session listing names the owner and switch back. Verify staff actions use the owner's authority. Remove owner status during browser and device sessions, then make another team request. Expect the personal identity with writer actions if still a member. Exercise automatic domain membership and a 140-member roster. |
| Notifications and delivery | Mention two teams and generate a restricted notification. Compare personal Team tabs and badge totals for roles with different access. Mark one visible item read and verify other eligible sessions update without changing personal read state. Check captured group email, missing-address suppression and authorized manager push on a compatible phone. |
| Attribution and integration | Compare post and revision responses, Team tab, and captured webhooks as public, writer, manager and authorized staff. Check legacy posts without recorded actors. Use scoped credentials to repeat create, edit-text, edit, configuration and admin lifecycle calls from [the interface contract](contracts/interfaces.md). |
| Reporting | Compare known fixture counts, distinct writers, review setting share and approval latency against the staff report. Collect the beta survey, support comparison and first-attempt measures separately. |

Run the feature's focused specs once present. These are the planned feature entry points.

```bash
bin/rspec spec/requests/team_accounts_spec.rb spec/system/team_accounts_spec.rb
bin/qunit frontend/discourse/tests/acceptance/team-accounts-test.js
pnpm lint:types
```

Run focused auth, post, review, group, notification and webhook regressions alongside the new tests. Run `bin/lint --fix` with the changed implementation files before handoff. See the [data model](data-model.md) for lifecycle and attribution invariants.

## Implementation verification and release inputs

- The Ember build and TypeScript checks pass with Node 22.22.0 and pnpm 12.11.2.
- The focused Rails run passed 145 examples on Ruby 4.0.7, PostgreSQL 16 and Redis. The clean structure check passed. The request fixtures include two credentials for one manager, a 140-member roster and known reporting values.
- The three browser system specs passed for conversion and recovery, review submission and decisions, and ownership loss during a switch. The focused QUnit run passed, including team selection, draft retention after revocation, and the Team notification tab.
- Two independent PostgreSQL connections raced approval of the same submission. One published and preserved the original writer, and one received an update conflict. Two conversions raced for the last available slot. One completed, and the other left no new group.
- The broader Rails run exercised 1,345 examples. The browser-token query-count check and the BBCode timing check failed on the first run and passed on retry after the browser-token lookup fix.
- Leave Team Accounts disabled by default for the design-partner beta. Enable it explicitly for each participating site. Flip the default in the GA release after acceptance and partner review.
- Device smoke is pending a matching DiscourseHub build and a reachable test site. On that build, verify switch, return, ownership loss, credential revocation, feature suspension, and delivery to a registered device that retains access. Treat these checks as a release dependency.
- Record the design-partner survey, comparable 2026 and 2027 support-ticket counts, and unassisted first attempts in the release review. These are field measurements.
