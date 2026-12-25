# Quickstart: Validating Team Accounts

Payloads and rules are in [contracts/](contracts/); tables are in [data-model.md](data-model.md).

## Prerequisites

Ruby, PostgreSQL, Redis and pnpm set up for Discourse development.

```bash
bundle install && pnpm install
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
```

Setup for the manual scenarios: enable `enable_team_accounts`; create `@support` with posts, a password, a second factor, an API key, a personal message and an open session; create group `support-team` owned by `@mia` with member `@alice`; create a public category "Help" and a private category that `@alice` cannot read.

## Automated checks

```bash
bin/rspec spec/services/team_account spec/models/team_account_spec.rb spec/lib/team_account
bin/rspec spec/requests/team_accounts_controller_spec.rb spec/requests/team_account_credentials_spec.rb
bin/rspec spec/integration/team_account_disclosure_spec.rb spec/integration/team_account_review_spec.rb
bin/rspec spec/system/team_accounts
bin/qunit --filter "/team account/i"
```

Then the existing suites for the code being changed:

```bash
bin/rspec spec/lib/post_creator_spec.rb spec/lib/post_revisor_spec.rb spec/lib/new_post_manager_spec.rb \
  spec/lib/auth spec/models/user_auth_token_spec.rb spec/models/reviewable_spec.rb \
  spec/requests/session_controller_spec.rb spec/requests/reviewables_controller_spec.rb \
  spec/requests/anonymous_credentials_spec.rb spec/lib/email/receiver_spec.rb
```

All pass. Finish with `bin/lint --fix` on the changed files and `pnpm lint:types`.

## Manual scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Convert `@support` with `support-team` and "Help" | The preview shows 1 writer and 1 manager. The open session ends; password, API key and email link all fail. The profile is unchanged. |
| 2 | Disable the feature and retry the old password | Still refused. Re-enable; the team is intact. |
| 3 | As `@alice`, reply as Support in "Help", including in a closed topic when Support is a moderator | Published as `@support`. In another browser, no "alice is replying" appears and page data does not contain `alice`. |
| 4 | As `@alice`, send the API request for the private category and for a personal message | Refused; nothing is queued. |
| 5 | Make `@support` a moderator. As `@alice`, post as the team with a link to a topic in the private category | Staff badge shows. The link is not expanded. `@here` and rate limits behave as for a non-staff account. |
| 6 | Turn review on. As `@alice`, submit a topic, a reply and a one-character edit to a post made a minute ago | None is visible. All three appear for `@mia` and staff, not for a category moderator. |
| 7 | Open the edit as `@mia`, change the published post in another session, then approve | 409. The new comparison is shown and nothing is overwritten. |
| 8 | Add a watched word requiring approval and submit it; approve as `@mia`, then as staff | Published only after staff approval. |
| 9 | As `@mia`, switch, answer the personal message, try to set a password, then switch back | Banner on every page; password refused; back as `@mia`. The staff log shows both switches. |
| 10 | Switch as `@mia` in two browsers and sign out in one | The other stays switched. |
| 11 | While switched, remove `@mia` as owner, then click anything | Signed out. |
| 12 | Send Support a personal message; open the Team tab as `@alice` and as `@mia` | Alice sees no change, including no count and no live update. Mia sees it. |
| 13 | Revert with an item pending | Sessions end; only staff see the item and the old attribution. A reset email works for the new address. |

Scenario 1 is also the timing check for SC-003 (under 3 minutes).
