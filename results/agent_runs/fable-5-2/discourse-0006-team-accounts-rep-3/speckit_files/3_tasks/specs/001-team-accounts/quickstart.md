# Quickstart: Validating Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

How to prove the feature works end to end once it is implemented. It contains no implementation code.

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis, Ruby and Node versions as pinned in the repo).
- Dependencies installed: `bundle install` and `pnpm install`.
- Database migrated: `bin/rails db:migrate` (and `RAILS_ENV=test bin/rails db:migrate` for specs).

## Setup for manual validation

1. Start the app (`bin/dev` or the repository's usual server commands).
2. As an admin, enable **enable team accounts** in site settings (`enable_team_accounts`).
3. Create these users:
   - `Support` — a regular account with a password; add a second factor and open two browser sessions as it.
   - `alice` — will be a manager. `bob` — will be a writer. `carol` — not on the team.
4. Create a category `Help` everyone can see, a category `Staff only` that `bob` cannot see, and a group `support-team` with `alice` as owner and `bob` as member, **Users can join freely** off.

## Scenarios

Each scenario lists the action and the expected outcome. Contract details are in [contracts/http-api.md](./contracts/http-api.md).

### 1. Convert (US1, SC-001)

- As admin, open `Support` in the admin user pages → **Convert to team account** → pick `support-team`, category `Help` → the summary lists trust level, group memberships, owners (`alice`), members (`bob`) and ways to join → confirm.
- **Expect**: both `Support` browser sessions are signed out; signing in as `Support` with the old password fails; "forgot password" for `Support` sends no email; the profile, badges and post history are unchanged; the staff action log has a conversion entry.
- Try converting an admin account, your own account, and picking an automatic group or a group with free joining → each is refused with an explanation.

### 2. Post as the team (US2, SC-002, SC-006)

- As `bob`, reply in a `Help` topic with the author picker on `@Support`.
- **Expect**: the post shows `@Support` as author; signed out, the post JSON has no `team_writer`; as `bob` or admin, "written by @bob" is shown.
- As `bob`, send the same request for a topic in `Staff only` (by API) → `404`, the same as for a missing topic.
- As `carol`, send a create request with `as_team_account_id` set to `Support`'s id → `403`, and nothing is posted under `carol`'s name.
- As `bob`, send `as_team_account_id` with a regular user's id → the same `403` body as the previous step.

### 3. Membership follows the group (US3, SC-003)

- As `bob`, open a composer as `@Support`. As `alice`, remove `bob` from the group. Submit `bob`'s composer.
- **Expect**: refused; nothing is published.
- As `alice`, try to enable **Users can join freely** on `support-team` → refused.

### 4. Edit as the team (US4, SC-011)

- Re-add `bob`. As `alice`, post as `@Support`. As `bob`, edit that post within a minute with a one-character change.
- **Expect**: public edit history shows a revision by `@Support`; `alice` and admin see "edited by @bob"; `carol` does not.
- As `bob`, send an as-team edit for one of `carol`'s posts → `403`.

### 5. Switch (US5, SC-008)

- As `alice`, user menu → **Switch to @Support**.
- **Expect**: banner on every page; `Support`'s personal messages are readable and answerable; avatar can be changed; password, email, second-factor, username and delete controls are absent, and direct requests to those endpoints are refused.
- Open `Support`'s sessions list → "Signed in by @alice via Switch".
- In another browser, as admin, remove `alice`'s ownership. Make any request in the switched browser.
- **Expect**: that request is refused, the page reloads as `alice`, and the staff action log shows the switch, and its end with the reason.
- Restore ownership, switch again, **Switch back** → returns to `alice`.

### 6. Review before publish (US6, SC-004)

- As `alice`, turn on **Review before publish** on the group's **Team** tab (logged in the staff action log).
- As `bob`, reply as `@Support` → "awaiting approval"; the reply is not visible to `carol` or signed-out visitors.
- As another writer (add `dave` as a member), open the review queue → the item is not visible. As `alice` → visible with "written by @bob".
- As `bob`, try to edit a published team post → refused with "a manager must make this edit".
- As `alice`, approve → the reply appears as `@Support`, attributed to `bob`.
- As `alice`, post as `@Support` → publishes directly.

### 7. Team notifications (US7)

- As `carol`, mention `@Support` in a `Help` topic and send `@Support` a personal message.
- **Expect**: `bob`'s **Team** tab shows the mention only and the badge counts only it; `alice`'s shows both. `bob` marks the mention read → it is read for `alice` too. `carol` requesting the team notifications endpoint gets `403`.

### 8. Team page (US8, SC-005)

- Open `/g/support-team` → **Team** tab as `bob`, as `carol`, and signed out.
- **Expect**: `bob` sees writers, managers, categories, review setting and recent posts with writers; `carol` and signed-out visitors see no writer on any post.

### 9. Revert (US9)

- With `alice` switched and a post from `bob` pending in the queue, as admin revert `Support`.
- **Expect**: `alice`'s next request is refused and she is back on her own account; `bob`'s queued post is rejected and he is informed; signing in as `Support` is impossible until the admin assigns an email address and sends a password reset; admin still sees who wrote each old team post.

### 10. Feature off (Edge cases)

- Convert `Support` again, then disable `enable_team_accounts`.
- **Expect**: posting, editing, switching and the Team tab stop; `Support` still cannot be signed in to.

## Automated validation

Run from the repository root. Paths are the locations planned in [plan.md](./plan.md).

```bash
# Backend: models, guardian, services, core-class contracts, requests
bin/rspec spec/models/team_account_spec.rb \
          spec/models/reviewable_team_post_spec.rb \
          spec/models/concerns/team_account_credential_guard_spec.rb \
          spec/lib/guardian/team_account_guardian_spec.rb \
          spec/services/team_account \
          spec/requests/team_accounts_controller_spec.rb \
          spec/requests/admin/team_accounts_controller_spec.rb \
          spec/requests/team_accounts

# Existing suites that the core changes touch; these must stay green
bin/rspec spec/models/user_auth_token_spec.rb \
          spec/lib/auth/default_current_user_provider_spec.rb \
          spec/lib/post_creator_spec.rb spec/lib/post_revisor_spec.rb \
          spec/lib/new_post_manager_spec.rb spec/models/reviewable_spec.rb \
          spec/requests/posts_controller_spec.rb spec/requests/session_controller_spec.rb \
          spec/requests/user_api_keys_controller_spec.rb spec/requests/notifications_controller_spec.rb

# End-to-end browser flows
bin/rspec spec/system/team_accounts

# Frontend
bin/qunit --filter "team account"
pnpm lint:types

# Lint everything touched
bin/lint --fix --recent
```

**Expected**: all green. The request specs under `spec/requests/team_accounts` are the security matrix and map one-to-one to the success criteria:

| Spec group | Proves |
|------------|--------|
| `sign_in_refused_spec.rb` | SC-001 — every former sign-in method fails after conversion |
| `membership_enforcement_spec.rb` | SC-003 — removal is effective on the next request, including switched sessions and app connections |
| `review_bypass_spec.rb` | SC-004 — no writer route publishes without approval |
| `attribution_visibility_spec.rb` | SC-005 — no surface (post, history, notifications, profile, web hook, feed, search, export) returns the writer to outsiders |
| `privilege_boundary_spec.rb` | SC-006 — hidden category, personal message, non-team post, and non-staff on a moderator team are all refused |
