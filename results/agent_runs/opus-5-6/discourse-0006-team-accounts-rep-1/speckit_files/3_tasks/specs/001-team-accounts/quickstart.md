# Quickstart: Validating Team Accounts

How to prove the feature works once it is built. Details are in the [data model](./data-model.md) and the [contracts](./contracts/).

## Prerequisites

- A working Discourse development environment: Ruby, PostgreSQL, Redis, Node and `pnpm`.
- Four ordinary browser profiles, or private windows, for the people below.

```bash
bundle install && pnpm install
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/ember-cli -u          # app and frontend
```

## Test data

| Name | Role |
|---|---|
| `admin` | Admin |
| `support` | Existing moderator account at trust level 2 or higher, with a password, a passkey, an API key and some old private messages |
| `bob` | Owner of the group `support_team` |
| `alice` | Member of `support_team` |
| `carol` | Ordinary community member |

Create a category **Help**, readable by everyone, and **Staff notes**, readable by moderators only. Turn on `team_accounts_enabled`. Keep `support` signed in in another browser before converting.

## Scenarios

### 1. Convert (US1)

1. As `admin`, open the admin page for `support` and convert it, with `support_team` and the category Help.
2. Before confirming, check that the summary shows 2 writers, 1 manager, moderator status and the private message notice.

**Expected**: profile, badges and old posts are unchanged. The browser signed in as `support` is signed out. Password, passkey, reset link, email code and API key all fail.

3. Try again with a second account and a group that allows free joining. **Expected**: refused with an explanation, and nothing has changed.

### 2. Post as the team (US2)

1. As `alice`, reply in Help as `@support`. As `carol`, view the post, its history, its JSON and `/u/support/activity`.
2. As `bob`, view the same post.

**Expected**: `carol` never sees `alice`; `bob` does. The composer offers no team in other categories. A forced API request there returns 403.

3. Open the composer as `alice` with the team selected, then remove `alice` from the group as `bob`, then submit.

**Expected**: 403, no post, and the text is still in the composer.

### 3. Review (US3)

1. As `bob`, turn review on. As `alice`, submit a reply and a small edit to a team post.

**Expected**: neither is public. Both are in `bob`'s review queue, and `bob` sees nothing else there. `alice` cannot approve them, even if made a moderator.

2. Change the original post as `bob`, then approve `alice`'s edit.

**Expected**: the change is shown first, and a second confirmation is needed. The history records `alice` and `bob`.

### 4. Edit an old post (US4)

As `alice`, edit a team post by another writer that is a few days old. **Expected**: the text loads and saves. A post older than `tl2_post_edit_time_limit` is refused, as described in [research R6](./research.md#r6-edit-time-limits-a-conflict-inside-the-spec); setting it to 0 allows the edit.

### 5. Switch (US5)

1. As `bob`, switch to `@support`.

**Expected**: a banner is on every page. Private messages can be read and answered. **Staff notes**, `/review`, `/admin` and the moderators' inbox are not accessible. No password, email or key can be added.

2. Leave a second tab open from before the switch, and submit a reply in it. **Expected**: 409 and nothing is posted.
3. As `admin`, remove `bob`'s ownership. **Expected**: `bob`'s next request is refused and the session is signed out.

### 6. Staffing (US6)

As `bob`, add and remove a writer from the group page, and change the categories. **Expected**: no admin is needed; free joining cannot be turned on; the group cannot be deleted.

### 7. Notifications (US7)

As `carol`, reply to a team post and send `@support` a private message.

**Expected**: `alice` sees only the reply, and her count is 1. `bob` sees both. When `alice` marks all as read, the message notification stays unread for `bob`.

### 8. Revert and turn off (US8)

1. Turn off `team_accounts_enabled`. **Expected**: acting and switching stop at once, and `support` still cannot sign in. Turn it back on and the team works again.
2. Revert with a new address. **Expected**: the account can sign in only after confirming that address. `bob` no longer sees attribution; `admin` does.

## Automated checks

```bash
bin/rspec spec/models/team_account_spec.rb spec/services/team_accounts \
  spec/requests/team_accounts_controller_spec.rb \
  spec/requests/admin/team_accounts_controller_spec.rb \
  spec/integration/team_account_lockout_spec.rb \
  spec/integration/team_account_leak_matrix_spec.rb \
  spec/integration/team_account_attribution_privacy_spec.rb \
  spec/system/team_accounts
bin/qunit frontend/discourse/tests/acceptance/team-accounts-test.js
pnpm lint:types
```

These must also still pass, because their code paths change:

```bash
bin/rspec spec/lib/auth spec/lib/guardian_spec.rb spec/lib/post_creator_spec.rb \
  spec/lib/post_revisor_spec.rb spec/lib/new_post_manager_spec.rb \
  spec/lib/email/receiver_spec.rb spec/models/user_auth_token_spec.rb \
  spec/models/draft_spec.rb spec/requests/posts_controller_spec.rb \
  spec/requests/reviewables_controller_spec.rb spec/requests/session_controller_spec.rb
```

## Performance (SC-011)

`spec/requests/topics_controller_team_accounts_spec.rb` counts queries for the same topic with and without team posts. **Expected**: no extra queries for anonymous readers; at most two for signed-in readers, whatever the number of posts or the size of the team (tested with 140 members).
