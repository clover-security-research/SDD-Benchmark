# Quickstart: validating Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-23

A run guide for proving the feature works end to end. Details of endpoints are in [contracts/http-api.md](./contracts/http-api.md), of who may do what in [contracts/authorization.md](./contracts/authorization.md), and of storage in [data-model.md](./data-model.md).

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis, Ruby via `bundle`, JavaScript via `pnpm`).
- Migrations applied: `bin/rails db:migrate` (and `RAILS_ENV=test bin/rails db:migrate` before running specs).
- The dev server running (`bin/dev`, or `bin/ember-cli -u`) for the manual scenarios.

## Setup for manual scenarios

1. Sign in as an admin and turn on **Team accounts enabled** (`team_accounts_enabled`) in site settings.
2. Create users: `support` (the future team account; give it a password, a second factor and a second browser session), `alice` (manager), `bob` (writer), `carol` (ordinary member).
3. Create a category `Help`, and a second category `Staff only` that `bob` cannot see.
4. Create a group `support-team` with `alice` as owner and `bob` as member.

## Scenarios

Each scenario lists what to do and what must be true afterwards. The matching user story is in brackets.

### 1. Convert [US1]

- As admin: user admin page for `support` → **Convert to team account** → choose `support-team` and `Help` → read the summary → confirm.
- **Expect**: summary showed 1 writer, 1 manager, joining options, moderator status, other groups. After confirming: the profile, post history and badges of `support` are unchanged; its other browser session is signed out; signing in as `support` by password, email link, password reset and passkey all fail and no email is produced (check `/logs` or the dev mail catcher); the staff action log has a "convert to team account" entry.
- **Also try**: converting an admin account, your own account, and using an automatic group. Each is refused with a reason.

### 2. Post as the team [US2]

- As `bob`: open a topic in `Help` → Reply → pick **Support** in the author picker → submit.
- **Expect**: the post shows `support` as author to everyone. `bob`'s post count is unchanged; `support`'s increased.
- As `bob`: in a category that is not a team category the picker is absent. Send the same request by hand with `as_team_account_id` → `403`.
- As `carol`: send the request by hand → `403`, with the same body as for a team id that does not exist.
- Close the topic; as `bob` reply as the team → refused unless `support` could post there itself (make `support` a moderator to see it accepted, then undo).

### 3. Membership follows the group [US3]

- As `alice`: remove `bob` from `support-team` on the group page.
- **Expect**: `bob`'s next attempt to post as the team is refused; the picker is gone after a page load; the group's history shows the removal. Add `bob` back for the next scenarios.

### 4. Who wrote it [US4]

- View `bob`'s team post as `alice`, as an admin, as `carol`, and signed out.
- **Expect**: "Written by @bob" for `alice` and the admin only. For `carol` and signed out, the post JSON (`/posts/:id.json`, `/t/:id.json`) contains no `team_writer` key, and `bob`'s profile activity does not list the post.

### 5. Edit as the team [US5]

- As `alice`: edit `bob`'s team post.
- **Expect**: saved under `support`; the public edit history names `support`; `alice` and admins see `alice` as editor through the team attribution view. An immediate second small edit (inside the grace period) still adds an attribution entry.
- As `bob`: try to edit a post by `carol` with `as_team_account_id` → `403`.

### 6. Review before publish [US6]

- As `alice`: group page → **Team** tab → turn on **Review before publish**.
- As `bob`: reply as the team, create a topic as the team, and edit a published team post.
- **Expect**: `bob` sees "awaiting approval" for each; `carol` sees none of them and still sees the old text of the edited post; `alice` and admins see three items in the review queue naming `bob`; `bob` cannot open the queue items.
- As `alice`: approve one, reject one. **Expect**: the approved one appears as `support` with the approval time; `bob` gets a message about the rejection; the staff action log shows the setting change by `alice`.
- As `alice`: post as the team → published immediately.

### 7. Switch [US7]

- As `alice`: user menu → **Switch to @Support**.
- **Expect**: banner "You are working as @Support — Switch back" on every page; the team's personal messages are readable and answerable; avatar and notification preferences can be changed. Setting a password, changing the email address, adding a second factor or passkey, creating an API key, deleting the account and entering anonymous mode are all refused.
- **Switch back** → you are `alice`.
- As admin: view the team's session list → `alice`'s switch is listed with start time and device.
- While `alice` is switched in one browser, remove her ownership in another as admin. **Expect**: her next request in the first browser is as `alice`, not `support`.
- As `bob`: `POST /team-accounts/support/switch` → `403`.

### 8. Team notifications [US8]

- As `carol`: mention `@support` in a `Help` topic, and send `support` a personal message.
- **Expect**: `bob`'s Team tab shows the mention only, and his badge counts one. `alice`'s Team tab shows both. When `bob` marks the mention read it is read for `alice` too.

### 9. Team page [US9]

- Open `support-team` → **Team** as `alice`, `bob`, `carol`.
- **Expect**: `alice` can change categories and the review setting; `bob` sees them read-only with recent posts and their writers; `carol` has no Team tab and `GET /g/support-team/team.json` is `404`. `alice` cannot add `Staff only` if she cannot see it.

### 10. Revert [US10]

- With `alice` switched in a second browser and one item pending review, as admin: user admin page → **Revert team account**, supplying a new email address.
- **Expect**: `alice`'s second browser is `alice` again on its next request; the pending item is rejected and `bob` is told; a password reset goes to the new address and the account cannot be signed in to until it is used; admins still see "written by" on earlier team posts and `alice` and `bob` no longer do; the staff action log has a "revert team account" entry.

### 11. Feature off

- Turn `team_accounts_enabled` off before reverting (repeat from scenario 7 state).
- **Expect**: picker, Team tabs and switch entry are gone; a switched session falls back to its owner; `support` still cannot sign in directly. Turning it on restores everything.

## Automated checks

Run from the repository root.

```bash
# Backend: models, services, guardian, auth provider, requests
bin/rspec spec/models/team_account_spec.rb spec/models/team_post_attribution_spec.rb \
          spec/models/reviewable_team_post_spec.rb
bin/rspec spec/services/team_accounts
bin/rspec spec/lib/guardian/team_account_guardian_spec.rb \
          spec/lib/team_accounts
bin/rspec spec/requests/team_accounts_controller_spec.rb \
          spec/requests/admin/team_accounts_controller_spec.rb \
          spec/requests/team_accounts

# Existing suites that the feature touches and must keep green
bin/rspec spec/lib/auth/default_current_user_provider_spec.rb spec/models/user_auth_token_spec.rb \
          spec/lib/post_creator_spec.rb spec/lib/post_revisor_spec.rb spec/lib/new_post_manager_spec.rb \
          spec/models/reviewable_spec.rb spec/requests/posts_controller_spec.rb \
          spec/requests/session_controller_spec.rb spec/requests/groups_controller_spec.rb \
          spec/requests/user_api_keys_controller_spec.rb spec/models/web_hook_spec.rb

# End to end in a browser
bin/rspec spec/system/team_accounts

# Frontend
bin/qunit --filter "team account"
pnpm lint:types

# Bundled presence plugin
bin/rspec plugins/discourse-presence/spec
bin/qunit plugins/discourse-presence

# Lint the changed files once at the end
bin/lint --fix --recent
```

**Expected**: all green. The request specs under `spec/requests/team_accounts/` are organised by guarantee and each must contain refusal cases:

| File | Proves |
|---|---|
| `direct_sign_in_spec.rb` | SC-001: every sign-in and recovery path fails for a team account; no mail is sent |
| `removal_spec.rb` | SC-004: after removal, the next post, edit, switch, notification read, switched request and app-key request are refused |
| `review_spec.rb` | SC-005: nothing a writer submits is visible before approval |
| `attribution_spec.rb` | SC-006: every create and edit for the team has a record, including grace-period edits and switched sessions |
| `writer_privacy_spec.rb` | SC-007: no response, webhook payload, email or MessageBus message to a non-team viewer names the writer |
| `no_borrowed_reading_spec.rb` | SC-008: no team endpoint returns content the caller cannot read as themselves |
| `uniform_refusal_spec.rb` | FR-024: identical responses for unknown team and non-member |
| `switched_restrictions_spec.rb` | FR-039: each forbidden action is refused while switched and on a team app connection |

## Done means

- Scenarios 1 to 11 behave as described.
- All automated checks pass.
- `pnpm lint:types` and `bin/lint` report nothing for the changed files.
- No file under the JSON:API Kit paths listed in `CODEOWNERS` was modified.
