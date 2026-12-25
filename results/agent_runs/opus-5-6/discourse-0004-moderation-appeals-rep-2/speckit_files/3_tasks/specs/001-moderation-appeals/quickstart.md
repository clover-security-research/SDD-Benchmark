# Quickstart: Validating Moderation Appeals

Scenarios that prove the feature works end to end. Details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

A working Discourse development environment (Ruby, PostgreSQL, Redis, Node, pnpm).

```bash
bundle install && pnpm install
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
```

Settings for manual checks, in this order: one rule in `dsa_community_rules`, then `dsa_reporting_enabled`, then `moderation_appeals_enabled`. For category routing also turn on `enable_category_group_moderation` and give a category a moderation group with at least three members. Read outgoing email in MailHog or `/admin/email-logs`.

Accounts: an admin, two moderators (A decides, B reviews), a category moderator and two ordinary members.

## Automated checks

```bash
bin/rspec spec/models/dsa spec/services/dsa spec/lib/dsa spec/jobs/dsa_* spec/mailers/dsa_*
bin/rspec spec/requests/dsa_appeals_controller_spec.rb spec/requests/review_appeals_controller_spec.rb
bin/rspec spec/requests/appeal_mode_spec.rb          # every route, SC-008
bin/rspec spec/requests/appeals_disclosure_spec.rb   # every party response, SC-006
bin/rspec spec/system/moderation_appeals
LOAD_PLUGINS=1 bin/rspec plugins/chat/spec/models/chat/reviewable_chat_message_spec.rb
bin/qunit --filter "/Appeal/i"
bin/lint --fix --recent
```

Regression, since shared code changes:

```bash
bin/rspec spec/models/reviewable*_spec.rb spec/services/user_silencer_spec.rb spec/services/user_suspender_spec.rb \
  spec/requests/session_controller_spec.rb spec/requests/omniauth_callbacks_controller_spec.rb \
  spec/lib/auth spec/lib/post_destroyer_spec.rb spec/lib/upload_creator_spec.rb spec/requests/uploads_controller_spec.rb
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | A hides a member's post from the review queue | Email has reference, deadline, link and code. The on-site message has all but the code. No "email this address" line |
| 2 | The member files with 49 characters, then with 50 | Refused with the draft kept, then accepted |
| 3 | A opens the case; B decides "Overturn" with a reason | A cannot act. Within a minute the post is visible, the case shows "Outcome applied" and the member is told |
| 4 | Repeat 3 on a hidden post older than 30 days that the clean-up removed | The post is restored and visible |
| 5 | Suspend a member from a flag, then sign in as them | They land on My appeals. `GET /latest.json` returns 403 and `/t/1` redirects |
| 6 | Overturn that suspension while the page is open | The page reloads into normal access without signing in |
| 7 | Suspend by decision X, let it be replaced by Y, overturn X | The suspension from Y stays |
| 8 | Submit a notice signed out, then close it as "No action" | The submitter's email has a link. Email and code open the case. The post's author sees nothing |
| 9 | Overturn that case | The post is back in the review queue with a note linking the case |
| 10 | Forward a decision email; join in a private window | Joined as representative. The member is told, can remove them, and access ends at once |
| 11 | Use a reference from the register with an unrelated address | Same refusal as for an invented reference |
| 12 | Attach a link to a post, then delete the post | The card still shows its text |
| 13 | As a member, attach a link to a restricted post and to `/t/999999` | Identical neutral cards. A permitted reviewer sees the first in full |
| 14 | Two reviewers submit different outcomes together | One is recorded. The other sees "already decided" |
| 15 | Appeal a silence in a category with a moderation team | It goes to the appeals group. A post-hidden appeal goes to the category team |
| 16 | Compare the register for a year with the admin CSV | Same rows and values, without usernames |
| 17 | Download the case file as each party | No staff, flagger, note or assignment |
| 18 | Turn appeals off | Confirmation shown first. `/appeals` returns 404 and messages use the email line again |

## Pre-release reviews

- **SC-006**: Run `appeals_disclosure_spec.rb`, then read by hand every template in [contracts/messages.md](./contracts/messages.md).
- **SC-007**: Try every register reference with an unrelated verified address. Expect zero cases opened.
- **SC-008**: Run `appeal_mode_spec.rb` with all bundled plugins loaded.
- **Storage**: On S3 *and* local storage, confirm that `/uploads/short-url/…` and `/secure-uploads/…` refuse a case file.
