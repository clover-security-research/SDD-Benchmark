# Quickstart: Validate Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

A validation guide, not an implementation guide. It proves each user story end to end on a local development site. Implementation belongs in `tasks.md`.

## Prerequisites

- A local Discourse development environment that runs (`bin/rails s` and the frontend dev server, per the repository's `docs/developer-guides`).
- A database migrated to the feature's migration (`bin/rake db:migrate`).
- Four accounts on the local site: `admin` (site admin), `support` (an existing staff account with posts and badges, to convert), `alice` (writer), `bob` (manager). Create `alice` and `bob` as normal users.
- A category `Announcements` and a category `Community` the team account can post in.

## Setup

1. Enable the feature and set the cap:
   ```bash
   bin/rails runner 'SiteSetting.enable_team_accounts = true; SiteSetting.max_team_accounts = 10'
   ```
2. Create a team group `support-team` with `alice` as a member and `bob` as an owner.
3. Record the IDs of `support`, `alice`, `bob` and `support-team` for the steps below.

## Scenario 1: Convert and revert (US1)

1. Sign in as `admin`. Open `support`'s admin user page and choose "Convert to team account". Select `support-team` and the categories `Announcements` and `Community`.
2. Expected: the account keeps its username, avatar, badges, trust level, groups, staff status and post count. The group's visibility and membership settings are unchanged.
3. Try password sign-in as `support`. Expected: refused with the standard invalid-credentials message.
4. Try a second conversion linking `support-team` to another account. Expected: refused, with a message saying the group already backs a team account.
5. Revert the account. Expected: the account is a normal account with no password. Send a password reset to a new address through the admin password-reset action.

**Automated check**: `bin/rspec spec/services/team_accounts/convert_spec.rb spec/requests/admin/team_accounts_controller_spec.rb`

## Scenario 2: Writer posts as the team (US2)

1. Sign in as `alice`. Open a topic in `Community` and reply.
2. Expected: the composer offers `Support` and `alice` as authors.
3. Choose `Support` and post. Expected: the post shows `Support` as the author and the team's post count increases.
4. Sign out. As an anonymous visitor, view the same post. Expected: `Support` is the author and `alice` is not shown anywhere (FR-035).
5. Sign in as `bob` and as staff. Expected: a "written by alice" line appears under the post (FR-036).
6. Open a topic outside `Community` as `alice`. Expected: the picker does not offer `Support`.
7. Post a reply as `Support` to a closed announcement topic that `alice` cannot post in. Expected: accepted, because the team can post there (US2 scenario 3).

**Automated check**: `bin/rspec spec/lib/post_creator_team_spec.rb spec/system/team_accounts_spec.rb`

## Scenario 3: Edit a team post (US3)

1. Sign in as `bob` (a different writer from the one who created the post). Open the team post and choose Edit.
2. Expected: the composer loads the current raw text and saves the edit as the team account.
3. Check the revision history as staff. Expected: the revision's editor is `bob` (FR-017). The post's last editor, as seen by the community, is `Support` (research R-14).
4. Lock the post as staff and try to edit as `bob`. Expected: refused (FR-015).

**Automated check**: `bin/rspec spec/lib/post_revisor_team_spec.rb`

## Scenario 4: Review before publish (US4)

1. As `bob`, turn "Review before publish" on for `Support` in team settings.
2. Sign in as `alice`. Post a reply as `Support`. Expected: the response is queued and the post is not visible to anonymous visitors (SC-004).
3. Sign in as `bob`. Open the review queue. Expected: the held post is listed. Approve it. Expected: it publishes as `Support` at the time of approval (FR-020).
4. Repeat with a second held post and reject it. Expected: not published, and `alice` is notified of the rejection.
5. As `bob`, post as `Support`. Expected: publishes immediately (FR-021).
6. Edit a published team post as `alice` while review is on. Expected: published immediately and not queued (FR-022).
7. Turn review off with a held post still waiting. Expected: the held post remains in the queue (FR-023).
8. Sign in as `alice`, open the review queue. Expected: held posts are not listed for writers (FR-019).

**Automated check**: `bin/rspec spec/lib/new_post_manager_team_spec.rb spec/models/reviewable_queued_post_team_spec.rb`

## Scenario 5: Switch into the team (US5)

1. Sign in as `bob`. Open the user menu. Expected: "Switch to Support" is shown.
2. Choose it. Expected: the browser is signed in as `Support` and a banner reads that `bob` is working as the team, with a Switch back control.
3. Read a team personal message, change a team notification preference and the avatar. Expected: changes apply to `Support`.
4. Open `Support`'s sessions list. Expected: the switched session shows that it was started by `bob` (FR-028).
5. Choose "Switch back". Expected: signed in as `bob` again. Expected: `bob`'s other devices are still signed in (SC-006).
6. Sign in as `alice` and open the user menu. Expected: no "Switch to" entry (US5 scenario 4).
7. As `bob`, switch in. In another tab, remove `bob` as an owner of `support-team`. Reload the switched tab. Expected: `bob` is returned to his own account on the next request (FR-009, SC-005). Repeat with an API request. Expected: same result.

**Automated check**: `bin/rspec spec/lib/auth/default_current_user_provider_team_spec.rb spec/requests/team_accounts_controller_spec.rb`

## Scenario 6: Team notifications (US6)

1. Mention `@Support` in a post as `alice`.
2. Sign in as `alice`. Open the notification menu and the Team tab. Expected: the mention is listed.
3. Mark it read as `alice`. Sign in as `bob` and check the Team tab. Expected: shown as read (FR-031).
4. Expected: the notification badge includes both `alice`'s own unread count and the team's (FR-032).
5. Sign in as a user who is not a member of `support-team`. Expected: no Team tab, and no access to the team's notifications (FR-030).

**Automated check**: `bin/rspec spec/requests/team_accounts_controller_spec.rb` and `bin/qunit --filter "team"`

## Scenario 7: Group Team tab (US7)

1. As `bob`, open `support-team` and the Team tab. Expected: writers, managers, team categories, the review setting and recent team posts with each writer (FR-037).
2. As `alice`, open the Team tab. Expected: visible (FR-037).
3. As a community member, open the group page. Expected: no Team tab.

**Automated check**: `bin/qunit --filter "Team tab"`

## Leakage audit (R-14, must pass before release)

Fetch one team post, its revisions, its webhook payload and its user actions as each of: anonymous, normal user, team writer, team manager, staff. Expected: the writer's name appears only for team members and staff, never in `last_editor`, revision lists for the community, `UserAction` acting users, or webhooks without access.

**Automated check**: `bin/rspec spec/requests/team_accounts_leakage_spec.rb`

## Lint

Run once after implementation, before handing off:

```bash
bin/lint --fix --recent
```
