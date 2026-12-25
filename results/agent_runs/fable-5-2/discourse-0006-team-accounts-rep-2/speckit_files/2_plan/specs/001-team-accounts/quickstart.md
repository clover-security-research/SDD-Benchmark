# Quickstart: validating Team Accounts

**Feature**: `001-team-accounts` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end. Endpoint shapes are in [contracts/http-api.md](./contracts/http-api.md), permission rules in [contracts/authorization.md](./contracts/authorization.md), tables in [data-model.md](./data-model.md).

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis, Ruby and Node versions per the repo; `bundle install`, `pnpm install`).
- Migrations applied: `bin/rails db:migrate` and, for specs, `RAILS_ENV=test bin/rails db:migrate`.
- The site running locally (`bin/dev` or the usual `bin/rails s` + `bin/ember-cli`).

## Setup for manual scenarios

In the admin site settings, turn on `enable_team_accounts` (leave `max_team_accounts` at 10).

Create, through the normal UI or the admin user tools:

| Account | Purpose |
|---|---|
| `admin` | site admin |
| `Support` | ordinary account with a password, a second factor, and sessions open in two browsers — to be converted |
| `ModTeam` | moderator account — to be converted |
| `alice` | will be a manager (group owner) |
| `bob`, `carol` | will be writers |
| `mallory` | ordinary member, never on a team |
| `mod` | a site moderator |

And: categories **Help** and **Billing** (public), **Staff notes** (restricted so `bob` cannot see it), a group `support-team` with owner `alice` and members `bob`, `carol`, and one open and one closed topic in **Help**.

## Automated checks

Run from the repository root.

| What | Command | Expected |
|---|---|---|
| Models and migrations | `bin/rspec spec/models/team_account_spec.rb spec/models/team_post_authorship_spec.rb` | pass |
| Services | `bin/rspec spec/services/team_accounts` | pass |
| Authorization rules | `bin/rspec spec/lib/guardian/team_account_guardian_spec.rb` | pass |
| Sign-in lock and switched sessions | `bin/rspec spec/lib/auth/default_current_user_provider_spec.rb spec/models/user_auth_token_spec.rb spec/requests/team_accounts/direct_access_spec.rb` | pass |
| HTTP contract, incl. the required negative tests | `bin/rspec spec/requests/team_accounts spec/requests/admin/team_accounts_controller_spec.rb` | pass |
| Posting, editing, review | `bin/rspec spec/requests/team_accounts/acting_spec.rb spec/models/reviewable_team_post_spec.rb spec/models/reviewable_team_post_edit_spec.rb` | pass |
| Attribution leak matrix | `bin/rspec spec/requests/team_accounts/attribution_spec.rb` | pass |
| Email in and out | `bin/rspec spec/jobs/user_email_spec.rb spec/lib/email/receiver_spec.rb` | pass |
| Existing suites touched by the change | `bin/rspec spec/requests/session_controller_spec.rb spec/requests/posts_controller_spec.rb spec/requests/reviewables_controller_spec.rb spec/requests/notifications_controller_spec.rb spec/lib/post_revisor_spec.rb` | pass, unchanged behaviour for ordinary accounts |
| Frontend | `bin/qunit --filter "/team account/i"` | pass |
| Types | `pnpm lint:types` | pass |
| End to end in a browser | `bin/rspec spec/system/team_accounts` | pass |
| Lint | `bin/lint --fix --recent` | clean |

The spec file names above are the ones the implementation is expected to create; adjust if tasks place them differently.

## Manual scenarios

Each maps to a user story's independent test.

### 1. Convert (US1)

1. As `admin`, open `Support`'s admin page → **Convert to team account**. Choose `support-team`, categories **Help** and **Billing**.
2. On the confirmation step, check the counts (1 manager, 2 writers) and any listed open-enrolment routes; tick the acknowledgement; confirm.

Expected:

- `Support`'s profile, post history, badges and title are unchanged.
- Both of `Support`'s open browsers are signed out on next request.
- Signing in as `Support` with its old password fails with the normal "incorrect" message; "forgot password" for `Support` shows the normal confirmation and **no email appears** at `/admin/email-logs/sent` (or MailHog).
- The staff action log shows the conversion.
- Trying to convert `admin`, a system account, or `Support` again is refused with a reason.
- With free joining on for a group, converting `ModTeam` to it is refused until it is turned off.

### 2. Post as the team (US2)

1. As `bob`, open the open topic in **Help**, click Reply. Choose **Support** in the author chooser; submit.
2. Repeat in the closed topic.
3. Open a topic in a non-team category and a personal message.

Expected:

- The reply appears as written by `Support` with `Support`'s avatar; `Support`'s post count goes up; `bob`'s profile, activity and counts show nothing new.
- The reply in the closed topic is published only if `Support` could reply there itself (it can for `ModTeam`; for a non-staff `Support` it is refused).
- No author chooser in step 3. Sending `as_team_account_id` by hand there is refused (`403`).
- As `mallory`, the same hand-made request is refused.
- Remove `bob` from `support-team` in another browser while his composer is open; his submit is refused.

### 3. Edit a team post (US3)

1. As `carol`, click Edit on the reply `bob` wrote as `Support`; change the text within a minute of `bob`'s post.
2. As `mallory`, open the post's edit history.
3. As `alice`, open the same history.

Expected: a revision exists even though the edit was inside the grace period; `mallory` sees `Support` as editor and no person's name; `alice` sees "written by @carol" on the revision and "written by @bob" on the original.

### 4. Switch (US4)

1. As `alice`, user menu → **Switch to @Support**.
2. Reply to a personal message sent to `Support`; change `Support`'s avatar.
3. Visit preferences → security and account.
4. In another browser, as `admin`, remove `alice` as owner of `support-team`. Back in `alice`'s browser, load any page.
5. Restore ownership, switch again, then **Switch back**.

Expected:

- A banner "You are working as @Support — Switch back" on every page.
- Step 3: no way to set a password, change email, add a second factor or passkey, link a login, create an API key, delete the account, or enter anonymous mode; direct requests to those endpoints are refused.
- Step 4: `alice` is back in her own account without signing in again.
- Step 5: she returns to `alice`.
- `bob` has no Switch entry and `POST /team-accounts/:id/switch` is refused for him.
- `alice` (not staff) cannot switch into `ModTeam`; `mod`, made an owner of its group, can.
- `Support`'s session list (viewed by `admin`) shows the session as signed in via Switch by `alice`; the admin team-accounts page lists the switch.

### 5. Review before publish (US5)

1. As `alice`, group page → Team tab → turn on **Review before publish**.
2. As `bob`, reply as `Support`; then edit an already-published `Support` post.
3. As `mallory`, view both topics.
4. As `alice`, open the review queue; approve the reply, reject the edit.
5. As `alice`, post as `Support`.

Expected: after step 2 `bob` is told both are awaiting approval and nothing changed publicly (step 3); no notification or email went out. After step 4 the reply is published as `Support` dated at approval and attributed to `bob`; the post text is unchanged and `bob` gets a message about the rejection. Step 5 publishes immediately. `bob` cannot open the review queue; the staff action log shows the setting change by `alice`.

### 6. Team notifications (US6)

1. As `mallory`, mention `@Support` in a topic in **Help**, and send `Support` a personal message.
2. As `bob`, open the user menu.
3. As `alice`, open the user menu.
4. As `bob`, mark the mention read.

Expected: `bob` sees the mention in a Team tab and in his badge, and nothing about the personal message (list or count). `alice` sees both. After step 4 it is read for `carol` and `alice` too. `mallory` requesting `/team-accounts/:id/notifications` gets `404`.

### 7. Attribution and Team page (US7)

Have `bob` post as `Support`. View the post as: anonymous, `mallory`, a writer of a different team, `carol`, `bob`, `alice`, `mod`.

Expected: only `alice` and `mod` see "written by @bob"; `bob` sees "written by you"; the others see nothing — also check the post's JSON (`/posts/:id.json`), its revisions, search results, `bob`'s activity page, and the notification email. The group page's Team tab shows members, categories and the review setting to `bob`; recent posts with writers only to `alice` and `mod`.

### 8. Revert and recover (US8)

1. With `alice` switched in one browser and one of `bob`'s replies awaiting approval, as `admin` revert `Support`.
2. As `admin`, enter a new email address for `Support` and send the reset.

Expected: `alice`'s next request is as herself; `bob`'s held reply is not published and he is told; nobody is offered `Support` as author; the revert is in the staff action log. Before step 2, `Support` cannot be signed in to and "forgot password" sends nothing. After step 2, exactly one reset email exists, addressed to the new address. `mod` still sees "written by" on old team posts; `alice` no longer does.

### 9. Feature off

Turn `enable_team_accounts` off while `alice` is switched.

Expected: her next request is as herself; acting as a team is refused; signing in directly to `Support` still fails; the admin list still shows `Support` and revert works.

## Done when

- All automated checks pass.
- Scenarios 1–9 behave as described.
- Every item in "Required negative tests" in [contracts/authorization.md](./contracts/authorization.md) has a passing spec.
