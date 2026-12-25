# Quickstart: Team Accounts validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/team-accounts-http.md](./contracts/team-accounts-http.md) | **Data model**: [data-model.md](./data-model.md)

This guide runs the feature end to end on a local development site. It does not repeat implementation detail; see the data model and contracts for that.

## Prerequisites

- A working Discourse development environment (Ruby 4.0 via `bundle`, PostgreSQL, Redis, Node with `pnpm`).
- The feature branch checked out, with migrations for `team_accounts`, `team_account_categories`, `team_post_attributions` and `team_account_switches` applied.
- Two or more test users: an admin, one team manager (group owner), one writer (group member), and one community member who is not on the team.
- One ordinary account to convert (for example `support`), with a staff badge and at least one post.
- Enable the feature for local testing: set `team_accounts_enabled` to true in the admin Settings or the Rails console.

## Setup

```bash
bin/rails db:migrate
bin/rails runner 'SiteSetting.team_accounts_enabled = true; SiteSetting.team_accounts_max_count = 10'
```

Start the app with the usual development command, then open the admin area in a browser.

## Scenario 1: Convert an account (User Story 2)

1. As admin, open the account `support`, choose Convert to team account, select a team group and team categories, and confirm.
2. Expect: the account keeps its id, username, avatar, title, badges, trust level, group memberships, staff status and posts (FR-002).
3. Expect: sign-in as `support` by password, email login link, social login and SSO is refused (FR-004).
4. Expect: converting another account to the same group is refused (FR-005). Converting when the cap is reached is refused with the limit message (FR-007).
5. Expect: a StaffActionLogger entry for the conversion (SC-008).

## Scenario 2: Write as the team (User Story 1)

1. As `writer` (a member of the team group), open a topic in a team category.
2. Expect: the reply composer's author picker offers "Me" and the team (FR-014).
3. Choose the team and post. Expect: the post shows the team name and avatar, the team's post count increases, and the writer's name is not shown to the community (SC-002).
4. Open a topic outside the team's categories. Expect: the picker does not offer the team (US1 scenario 4). Posting as the team there through the API is still allowed (FR-015).
5. As the community member, view the team post. Expect: no "written by" line (FR-040).
6. As `manager`, view the same post. Expect: "written by writer" under the post (US8 scenario 1).

## Scenario 3: Staffing through the group (User Story 3)

1. As manager, add `community-member` to the team group. Reload. Expect: team author option appears for them (writer access).
2. Make them an owner. Reload. Expect: Team tab and switch option appear (manager access).
3. Remove them from the group. Reload. Expect: no team author option, no Edit option on team posts, no switch option (FR-011, SC-005).
4. Check the group's action log. Expect: each add, remove, promote and demote with the actor (FR-013).

## Scenario 4: Edit a team post (User Story 4)

1. As `writer`, open a team post written by another team member. Expect: Edit option and the current raw text (FR-023).
2. Save an edit. Expect: the new text shows, and the revision history lists `writer` as editor (FR-022).
3. As the community member, open the same post. Expect: no Edit option.

## Scenario 5: Review before publish (User Story 5)

1. As manager, turn review before publish on in the team's Team tab. Expect: the setting shows on the tab (FR-024).
2. As `writer`, post a reply as the team. Expect: it does not appear publicly and appears in the review queue with the writer's name (FR-025, FR-027).
3. As `writer`, open the review queue. Expect: no approve or reject actions (US5 scenario 5).
4. As manager, approve it. Expect: it publishes under the team at the approval time, still attributed to `writer` (FR-028).
5. As manager, post a reply as the team. Expect: it publishes immediately (FR-026).
6. As `writer`, edit a published team post. Expect: the edit publishes immediately and is not queued (FR-029).
7. Close the topic, then approve a queued post for it. Expect: the approval is refused with a message and the post stays queued (US5 scenario 8).

## Scenario 6: Switching (User Story 6)

1. As manager, open the user menu. Expect: "Switch to" the team (FR-031). As writer, expect no switch option (US6 scenario 2).
2. Switch. Expect: the banner "You are working as [team] — Switch back" on every page (FR-033).
3. Reply to a team personal message and change the team avatar. Expect: both act on the team account (FR-032).
4. In the team's sessions list, expect the session shown as signed in by `manager` via switching (FR-035).
5. Switch back. Expect: own account, banner gone (FR-033).
6. Remove the manager from the team group while switched, then reload. Expect: the switched session ends and the browser returns to the manager's own account (FR-011).

## Scenario 7: Team notifications (User Story 7)

1. As the community member, mention the team account in a post.
2. As `writer`, open the notification menu. Expect: a Team tab listing the mention with its title and excerpt (FR-036).
3. Mark it read as `writer`. Expect: it is read for the team and for `manager`'s Team tab (FR-037).
4. Expect: the badge shows the combined personal and team unread count (FR-038).
5. Set the team group's incoming email. Expect: team notification email goes to that address (FR-039).

## Scenario 8: API access (FR-042, FR-043)

1. With a user API key for `writer`, create a reply with `team_account_id` set to the team. Expect: `201` and a post authored by the team (FR-043).
2. With a key for the community member, the same request. Expect: `403`.
3. Read a team post as an API key without the writer-data scope. Expect: no writer in the payload (FR-042).

## Automated checks

Run after implementation. These are the commands the tasks phase should use; the specs themselves are created in tasks.

```bash
# Ruby: models, guardian, services, requests, notifications
bin/rspec spec/models/team_account_spec.rb
bin/rspec spec/services/team_accounts
bin/rspec spec/requests/team_accounts_controller_spec.rb
bin/rspec spec/lib/guardian/team_account_guardian_spec.rb

# JavaScript: composer picker, Team tab, switch banner, notification tab
bin/qunit frontend/discourse/tests/integration/components/team-accounts
bin/qunit --filter "team account"

# Lint changed files once implementation is complete
bin/lint --fix --recent
```

## Expected outcome

All eight scenarios behave as described, the automated checks pass, and no team account can be signed into by any method listed in FR-004.
