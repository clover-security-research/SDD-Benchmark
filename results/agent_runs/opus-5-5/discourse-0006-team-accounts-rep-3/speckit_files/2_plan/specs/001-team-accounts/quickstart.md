# Quickstart: Validating Team Accounts

This is a run and validation guide. It does not contain implementation details. For endpoints and fields, see [contracts/](./contracts/). For tables and rules, see [data-model.md](./data-model.md).

## Prerequisites

- A Discourse development environment for this repository (PostgreSQL and Redis running, `bundle install` and `pnpm install` done).
- Apply migrations: `bin/rails db:migrate`, and `RAILS_ENV=test bin/rails db:migrate` for specs.
- Start the app: `bin/ember-cli -u` (or `bin/dev`), then open `http://localhost:4200`.

## Automated validation

| Area | Command | Proves |
|---|---|---|
| Models, policies, services | `bin/rspec spec/models/team_account_spec.rb spec/services/team_accounts/ spec/lib/team_accounts/` | FR-001…013, R3/R4/R6 |
| Posting and editing as team | `bin/rspec spec/requests/posts_controller_spec.rb -e "team account"` | FR-014…024, SC-007 |
| Sign-in refusal | `bin/rspec spec/requests/session_controller_spec.rb spec/requests/users/omniauth_callbacks_controller_spec.rb spec/requests/user_api_keys_controller_spec.rb -e "team account"` | FR-006 |
| Switching and revocation | `bin/rspec spec/requests/team_accounts_controller_spec.rb spec/lib/auth/default_current_user_provider_spec.rb -e "team"` | FR-028…033, FR-012, SC-005 |
| Review before publish | `bin/rspec spec/lib/new_post_manager_spec.rb spec/models/reviewable_queued_post_spec.rb -e "team"` | FR-025…027, SC-006 |
| Revision folding | `bin/rspec spec/lib/post_revisor_spec.rb -e "team"` | FR-023 |
| Attribution leak sweep | `bin/rspec spec/serializers/ spec/requests/search_controller_spec.rb spec/requests/list_controller_spec.rb -e "team writer"` | FR-038, SC-008 |
| Notifications and email | `bin/rspec spec/requests/team_accounts_controller_spec.rb -e notifications spec/jobs/user_email_spec.rb spec/lib/email/receiver_spec.rb -e "team"` | FR-034…037 |
| System (browser) | `bin/rspec spec/system/team_accounts_spec.rb` | US1, US4, US6, US7, US8 end-to-end |
| Frontend units | `bin/qunit --filter "/team account/i"` | Picker default, banner, Team tab |
| Lint | `bin/lint --fix --recent` | Conventions |

Expected result: every command is green, with no pending examples tagged for this feature.

## Manual end-to-end scenarios

### Setup (once)

1. As admin, open `/admin/site_settings/category/all_results?filter=team_accounts`. Turn on `enable_team_accounts`; `max_team_accounts` should be 10.
2. Create users `support` (regular, with a password and a few posts and badges), `alice`, `bob` and `frank`.
3. Create categories "Help" and "Announcements" (close a topic in Announcements). Also create "Off topic".

### S1: Convert (US2)

1. `/admin/users/<support id>/support`: click **Convert to team account**. Create a new group `support-team` and choose Help and Announcements.
   - **Expect**: success. Post count, badges, trust level and username are unchanged. The staff action log has "team account convert".
2. In a private window, try to sign in as `support` by password, then request a password reset and an email login.
   - **Expect**: password sign-in is refused with the team-account message. Reset and email login give the generic response, and no mail appears in `/letter_opener`.
3. Try converting an admin, or converting with a group that has "Anyone can join" on.
   - **Expect**: refused with a reason.

### S2: Membership and posting (US1, US3)

1. On `/g/support-team`, add `alice` as a member and `frank` as an owner.
2. As `alice`, open a topic in Help and click Reply.
   - **Expect**: the author picker shows **Me** selected. Pick **@support** and post.
   - **Expect**: the post is shown as @support. As `alice`, `frank` or admin, "Written by @alice" is visible. As `bob` or anonymous, it is absent, and also absent from the page JSON (`/t/<id>.json`), search and `/posts.rss`.
3. As `alice`, reply in "Off topic", or start a PM.
   - **Expect**: no picker. A crafted `POST /posts` with `as_team_account_id` returns 403.
4. As `alice`, reply as @support in the closed Announcements topic.
   - **Expect**: published.
5. Silence `alice`, then retry.
   - **Expect**: 403.
6. As `bob`, using an API key, try `POST /posts` with `as_team_account_id`.
   - **Expect**: 403 and nothing created.

### S3: Editing (US4)

1. Add `dave` as a member. As `dave`, edit alice's team post.
   - **Expect**: Edit is offered, the composer loads the raw, and the save shows as @support.
2. As `erin` (member), edit the same post within the grace period.
   - **Expect**: a new revision is created. Revision history shows @support publicly, and staff and the team see dave and erin.
3. As `dave`, try `PUT /posts/<bob's post>` with `as_team_account_id`, or load a PM that @support took part in.
   - **Expect**: 403.

### S4: Review before publish (US5)

1. As `frank`, open the group's **Team** tab and turn on Review before publish.
   - **Expect**: a staff action log entry.
2. As `alice`, post as @support.
   - **Expect**: the "awaiting approval" modal. The post is not visible publicly. Alice sees it under her pending posts.
3. As `dave` (writer), open `/review`.
   - **Expect**: the post is not listed. As `frank`, it is listed with "Written by @alice". Approve it.
   - **Expect**: published as @support, attributed to alice.
4. Queue another post and reject it as `frank`.
   - **Expect**: alice is notified and nothing is published.
5. As `alice`, try editing a published team post.
   - **Expect**: refused with the "a manager must make the change" message.

### S5: Switching (US6)

1. As `frank`, open the user menu and choose **Switch to @support**.
   - **Expect**: the banner "You are working as @support — Switch back" appears on every page, and @support's PMs and preferences are reachable.
2. As admin, view @support's sessions.
   - **Expect**: "Signed in by @frank via Switch".
3. Click **Switch back**.
   - **Expect**: signed in as frank with no password prompt.
4. Switch again. In another browser, remove frank's ownership as admin.
   - **Expect**: within one request, or at most one minute, frank's switched tab is logged out. Frank can still post as @support but no longer sees the Switch item.
5. As `alice` (writer), call `POST /team-accounts/<id>/switch`.
   - **Expect**: 403.
6. Make `support` a moderator and have non-staff `frank` (owner again) try to switch.
   - **Expect**: 403 `team_account_switch_requires_staff`.

### S6: Notifications (US7)

1. As `bob`, mention `@support` in a Help topic.
   - **Expect**: alice's and frank's user menus show a Team tab with an unread badge.
2. Alice marks it read.
   - **Expect**: frank's Team tab shows it read.
3. Send @support a PM.
   - **Expect**: frank sees the notification and alice does not.
4. Set the group's incoming email, then trigger a notification email.
   - **Expect**: mail is delivered to the group address in `/letter_opener`. Feeding that mail back through `Email::Receiver` creates no post.

### S7: Revert (US2-7)

1. On the admin user page, click **Revert to normal account**, enter a new email and tick "Send password reset".
   - **Expect**: frank's switched sessions end. The reset email arrives. The staff log records the revert. Old team posts keep their writer attribution for staff.

### S8: Feature off (edge case)

1. Turn off `enable_team_accounts`.
   - **Expect**: no picker, no Team tabs, and acting or switching returns 404. An already-switched session keeps working until Switch back. `support` still cannot sign in directly.
