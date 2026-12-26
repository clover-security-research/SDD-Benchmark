# Quickstart: Validating Team Accounts

Use this to prove the feature works end to end. Details are in the [contracts](./contracts/) and [data model](./data-model.md).

## Prerequisites

```bash
bundle install && pnpm install
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
```

In the Rails console, set `SiteSetting.enable_team_accounts = true`. Prepare:

- `support`: a moderator with a password, second factor, posts and a received message
- `alice`: group owner, not staff. `bob`: member. `carol`: not on the team
- Categories: `Help` (public), `Internal` (only `support` can read)

## Automated checks

The file names below are the planned locations.

```bash
bin/rspec spec/models/team_account_spec.rb spec/services/team_accounts
bin/rspec spec/requests/team_accounts
bin/rspec spec/integration/team_account_credentials_spec.rb   # every sign-in method
bin/rspec spec/integration/team_account_privacy_spec.rb       # privacy sweep
bin/rspec spec/integration/team_account_staff_suppression_spec.rb
bin/rspec spec/system/team_accounts
bin/qunit frontend/discourse/tests/acceptance/team-accounts
```

Regression: also run the existing specs for current user, post creator and revisor, reviewables, groups, notifications and the email receiver.

## Manual scenarios

### 1. Convert (Stories 1 and 3)

1. As an admin, convert `support` with a group that has free joining on. **Expect** a refusal that names free joining.
2. Turn it off and convert, choosing `Help`. **Expect** the confirmation to list Alice, Bob, moderator status and message access.
3. Compare the profile before and after. **Expect** no change.
4. Use the old session, password, reset link and API key. **Expect** all refused.

### 2. Post as the team (Stories 2 and 4)

1. As Bob, reply in `Help` as `@Support`. **Expect** `@Support` as author.
2. View as Carol and as anonymous. **Expect** no trace of Bob in the page or JSON.
3. View as Alice. **Expect** "Written by @bob".
4. As Bob, `POST /team-accounts/:id/posts` to a topic in `Internal`. **Expect** 404.
5. As Bob, post in `Help` with a link to an `Internal` topic. **Expect** 422.

### 3. Review (Story 5)

1. As Alice, turn on review. As Bob, submit a reply and a one-character edit. **Expect** both held and nothing public.
2. Make Bob a moderator and try to approve his own reply. **Expect** a refusal.
3. As Alice, edit the published post, then approve Bob's held edit. **Expect** a conflict, and the item still pending.
4. Approve the reply. **Expect** the exact text, posted by `@Support` now.

### 4. Switch (Story 7)

1. As Alice, switch. **Expect** the banner, and access to the team's messages.
2. Open `/review` and a staff-only category. **Expect** no access.
3. Try to add a password and a passkey. **Expect** refusals.
4. In another browser, remove Alice's ownership. Then submit a reply from the switched tab. **Expect** 403 with nothing published under either name, and *Return to my account* works.
5. Keep a tab open from before the switch and post from it. **Expect** 409 and an offer to reload.

### 5. Notifications (Story 8)

1. As Carol, reply to a team post and message `@Support`.
2. As Bob, open the team tab. **Expect** only the reply, and a count of 1.
3. As Alice. **Expect** both.
4. Bob marks the reply read. **Expect** it read for Alice, with personal counts unchanged.

### 6. Turn off and revert

1. Turn the feature off. **Expect** switched sessions end, and `support` still cannot sign in.
2. Turn it on and revert with a new email. **Expect** a reset mail only to that address, pending items rejected, and attribution visible to staff only.

## Performance (SC-011)

With a 140-member team and a 100-post topic, compare query counts for a topic view, the team tab and posting against an ordinary account. **Expect** a constant difference that does not grow with members or posts, and **no** extra query for users who are on no team.

Checked by `spec/integration/team_account_performance_spec.rb`. One recorded difference: writing a post costs everyone one indexed lookup on `team_accounts`, because the writer of a team post must never be lost to a stale cache.

## Results (T182, T186)

The scenarios were run as request, service and system specs, not by hand on a development site. All pass.

| Scenario | Covered by |
|---|---|
| 1. Convert | `spec/system/team_accounts/convert_spec.rb`, `spec/services/team_accounts/convert_spec.rb`, `spec/integration/team_account_credentials_spec.rb` |
| 2. Post as the team | `spec/system/team_accounts/post_as_team_spec.rb`, `spec/requests/team_accounts/posts_controller_spec.rb`, `spec/integration/team_account_privacy_spec.rb` |
| 3. Review | `spec/system/team_accounts/review_spec.rb`, `spec/services/team_accounts/submissions/approve_spec.rb` |
| 4. Switch | `spec/system/team_accounts/switch_spec.rb`, `spec/integration/team_account_sessions_spec.rb`, `spec/integration/team_account_staff_suppression_spec.rb` |
| 5. Notifications | `spec/requests/team_accounts/notifications_controller_spec.rb`, `frontend/discourse/tests/acceptance/team-accounts/notifications-test.js` |
| 6. Turn off and revert | `spec/integration/team_account_feature_off_spec.rb`, `spec/services/team_accounts/revert_spec.rb` |
| Mobile app (server) | `spec/requests/team_accounts/app_connections_spec.rb` |

Differences and gaps:

- Writing a post costs everyone one more query (see Performance).
- The picker, banner, ended dialog and wizard were checked with keyboard events, accessibility tree snapshots and screenshots, on desktop and mobile, in Foundation and Horizon (light mode). This found that the wizard lost the focus between its steps, which is fixed. Nobody has listened to them with a screen reader yet.
- The app connection was not tried with a real app, because it needs a DiscourseHub release.
