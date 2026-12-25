# Quickstart: Team Accounts validation

**Feature**: `001-team-accounts` | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/http-api.md](contracts/http-api.md), [contracts/services-and-guardian.md](contracts/services-and-guardian.md) | **Data**: [data-model.md](data-model.md)

This guide walks through the feature end to end on a local development site. Each scenario lists the setup, the steps, and the expected outcome. The scenarios match the spec's user stories (US1 to US8). Run the automated specs listed at the end for the full check.

## Prerequisites

- A local Discourse development checkout on the feature branch, with dependencies installed (`pnpm install` for the frontend, `bundle` for Ruby).
- A local PostgreSQL and Redis, as the repo's development setup requires.
- The development site running (`bin/rails s` and `pnpm start` in `frontend/discourse`, per the repo's development docs).
- Four accounts on the local site:
  - `admin` — an admin.
  - `support_person` — an existing account to convert (give it a post, a badge and a staff flag so the identity checks apply).
  - `writer` — a member of the team group.
  - `manager` — an owner of the team group.
  - `reader` — an ordinary member with no team role.
- A category `Help` and a second category `Off-topic` that is not a team category.

## Setup

1. Migrate the database: `bin/rake db:migrate`.
2. Turn the feature on for local testing. In the admin settings, set `enable_team_accounts` on (it is off in beta; it is on at general availability).
3. Confirm `team_accounts_max_count` is `10` in site settings.
4. Create a team group named `support-team` (or use an existing group) and add `writer` as a member and `manager` as an owner.

Expected: the admin settings show the feature on; the group page has a Team tab (for managers and staff).

## Scenario 1 — Convert an account (US1, FR-001 to FR-008)

1. As `admin`, open the admin user page for `support_person`. Choose **Convert to team account**, select the team group and the `Help` category.
2. Confirm the conversion.

Expected:
- The account keeps its username, avatar, posts, badge, staff status and trust level (SC-009).
- Password sign-in as `support_person` is refused with the standard refusal.
- Email login, social login and SSO for `support_person` are refused.
- The account's existing sessions no longer work.
- The staff action log shows the conversion (FR-046).
- Converting an admin account is refused with `account_is_admin`.
- With `team_accounts_max_count` set to `1`, a second conversion is refused with `team_limit_reached` and the message names the limit.
- Converting a second account into the same group is refused with `group_already_linked`.

Automated: request specs for the admin endpoint and the login refusal paths (see the list at the end).

## Scenario 2 — Writer replies as the team (US2, FR-012 to FR-018)

1. As `writer`, open a topic in `Help` and reply. The author picker shows **Me** and the team, with the team's avatar when chosen.
2. Choose the team and submit.
3. Open the same topic as `reader`.

Expected:
- The reply shows the team as its author to `reader`, with no "written by" line.
- `writer` stays signed in as themselves throughout (no password, no switch).
- The team's post count rises by one, and notifications for the reply go to the team account.
- In `Off-topic` (not a team category) the author picker is not offered (FR-013).
- A topic `writer` could not reply to as themselves, but the team can, accepts the team's reply (FR-016).
- As `reader`, posting with `as_team_account_id` set directly to the team's id is refused with `403` (FR-012).
- After `writer` is removed from the group, a submit as the team is refused with `no_longer_team_member`, and the typed text is still in the composer (US2 scenario 8).

## Scenario 3 — Writers edit team posts (US3, FR-019 to FR-023)

1. Create a team post as `writer`.
2. Sign in as `manager`, open the post and choose **Edit**.

Expected:
- The **Edit** control is shown to `manager` and to any other writer of the team.
- The editor loads the post's stored raw text (not a rendered version).
- After saving, the post shows the team as author. The post history shows `manager` as the editor of that revision (FR-022, visible to managers and staff).
- Lock the post as staff. As `manager`, editing is refused (FR-020).
- Move the topic out of the team categories. The team can still edit the post (FR-023).

## Scenario 4 — Manager switches into the team (US4, FR-032 to FR-037)

1. As `manager`, open the user menu and choose **Switch to support_person**.
2. Read a team personal message and reply to it.
3. Open the preferences and change the avatar.
4. Check the team's session list.
5. Choose **Switch back**.

Expected:
- A banner on every page says the browser is working as the team, with a switch-back control (FR-034).
- The reply and the preference change are recorded against the team account (FR-033).
- The team's session list shows the session as started by `manager` through switching (FR-036).
- The switched session follows the normal lifetime and remember-me rules (FR-035).
- Switch back returns the browser to `manager` (FR-034).
- As `writer` (not a manager), the user menu shows no switch option (US4 scenario 2).
- Remove `manager` as an owner while switched. On the next request the switched session stops working and the browser is `manager`'s own account (FR-037).
- Confirm the switched session does not reach admin pages, even when the team account is a moderator (D5).

## Scenario 5 — Review before publish (US5, FR-024 to FR-031)

1. As `manager`, open the team page and turn on **Review before publish**.
2. As `writer`, post a reply as the team.
3. Check the review queue as `manager`.
4. Approve the item.
5. Post a second reply as `writer`, then reject it.
6. As `manager`, post a reply as the team.

Expected:
- The writer's reply does not appear in the topic and is in the review queue (FR-025, SC-003).
- Approval publishes the reply as the team at the time of approval (FR-027).
- Rejection is not published, and `writer` receives a notification (FR-028).
- Two managers acting on the same item: the first decision applies and the second sees "already handled" (FR-029).
- An edit to a published team post is saved immediately (FR-030).
- The manager's reply publishes immediately (FR-026).
- Turn review off: pending items stay in the queue (FR-031).
- Staff approve queued posts when the team has no owners other than writers (A-08).
- Penalty actions (silence, suspend) are not offered on a team's queued item.

## Scenario 6 — Team notifications (US6, FR-038 to FR-041)

1. As `reader`, reply to a team post.
2. As `writer`, open the notification menu.

Expected:
- A **Team** tab lists the team's notification with its title and excerpt (FR-038).
- The menu badge counts the team's unread notifications (FR-040).
- Marking it read as `writer` marks it read for `manager` too (FR-039).
- As `reader`, the team's notifications are not visible (US6 scenario 5).
- A team notification email goes to the team group's incoming address when one is set. No email goes to individual writers (FR-041). With no incoming address set, no email is sent.

## Scenario 7 — Team roster and attribution (US7, FR-042 to FR-044)

1. Publish team posts as `writer` and as `manager`.
2. Check the post as `reader`, then as `manager`.
3. Open the team group's Team tab as `manager`, then as `reader`.

Expected:
- `reader` sees no "written by" line (FR-042).
- `manager` sees "written by" with the writer's name under each team post.
- Post history shows each revision's writer to `manager`, not to `reader` (FR-043).
- The Team tab lists writers, managers, team categories, the review setting and recent team posts for `manager`.
- The Team tab shows the recent team posts to `reader` without writer names (US7 scenario 5).

## Scenario 8 — Joining and leaving (US8, FR-009 to FR-012)

1. Add `reader` to the team group from the group page. Reload.
2. Make `reader` an owner. Reload.
3. Remove `reader` as an owner, then as a member. Reload after each step.

Expected:
- After one page load, `reader` can post as the team (SC-005).
- Owner promotion makes `reader` a manager with the switch option.
- Removing the owner role keeps writer rights and removes the switch option (US8 scenario 7).
- Removing the member removes the team options on the next page load (SC-006).
- The team group's existing action log shows the membership changes (FR-047).

## Edge cases to check

- A team with no owners: managers' actions are unavailable, staff can still approve (edge case).
- Suspend the team account: team posts and switching are refused; existing posts remain (edge case).
- Revert while the team has queued posts: queued posts are rejected and writers are told (edge case).
- Switch to team A, then choose team B: the browser returns to the manager's own account first (edge case).

## Automated checks (run these after the scenarios)

Run from the repository root. Spec files are created by the implementation phase.

```bash
bin/rspec spec/models/team_account_spec.rb
bin/rspec spec/services/team_accounts
bin/rspec spec/requests/admin/team_accounts_controller_spec.rb
bin/rspec spec/requests/team_accounts_controller_spec.rb
bin/rspec spec/requests/posts_controller_team_spec.rb
bin/rspec spec/lib/guardian/team_account_guardian_spec.rb
bin/rspec spec/lib/new_post_manager_team_spec.rb
bin/rspec spec/models/user_auth_token_team_switch_spec.rb
bin/qunit frontend/discourse/tests/integration/components/team-author-picker-test.gjs
bin/qunit frontend/discourse/tests/integration/components/team-switch-banner-test.gjs
```

Lint the changed files once implementation is complete:

```bash
bin/lint --fix --recent
```

## Done when

- All scenarios above behave as expected in the local site.
- The automated specs pass.
- `bin/lint --fix` reports no remaining issues.
- The feature is off when `enable_team_accounts` is off (every endpoint returns `404`).
