# Quickstart: Validating Moderation Appeals

Contracts: [party](./contracts/party-api.md), [reviewer](./contracts/reviewer-api.md), [appeal mode](./contracts/appeal-mode.md), [messages](./contracts/messages.md). Tables: [data-model.md](./data-model.md).

## Prerequisites

A working Discourse development environment (PostgreSQL, Redis, Ruby, `pnpm`) and a mail catcher.

```bash
bundle install && pnpm install
bin/rake db:migrate
LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate
```

Settings: turn on `dsa_reporting_enabled`, then `moderation_appeals_enabled`. For scenario 4 also turn on `enable_category_group_moderation`. Add at least one rule to `dsa_community_rules`.

Accounts: an admin, two moderators (A and B), a member, and a category moderation group with three members for *Marketplace*.

## Automated checks

```bash
bin/rspec spec/models/appeals spec/lib/appeals spec/services/appeals spec/jobs/appeals
bin/rspec spec/requests/appeals spec/requests/review_appeals_controller_spec.rb
bin/rspec spec/integration/appeals
bin/rspec spec/system/appeals
bin/rspec spec/models/reviewable_flagged_post_spec.rb spec/services/user_silencer_spec.rb \
  spec/services/user_suspender_spec.rb spec/requests/session_controller_spec.rb \
  spec/requests/omniauth_callbacks_controller_spec.rb spec/lib/auth
bin/qunit frontend/discourse/tests/acceptance/appeals-test.js
bin/lint --fix --recent
```

The integration folder holds the checks that matter most:

| Spec | Proves |
|---|---|
| `route_lockdown_spec` | Every route, plugins included, is refused in appeal mode unless reviewed (SC-009) |
| `confidentiality_spec` | Payloads, emails, notifications, page data and case files for each party contain no name, username, ID or avatar of staff, flaggers or the other side (SC-007) |
| `surface_isolation_spec` | Thread text and files are absent from search, lists, activity, feeds, exports and webhooks (FR-029) |
| `access_refusal_spec` | All refusals are byte-identical (FR-017, SC-008) |
| `independence_spec` | Each excluded role is refused each reviewer action, including admins and during impersonation (SC-006) |

## Scenarios

### 1. Hidden post, overturned (Story 1)

1. Flag the member's post. As moderator A, agree and hide.
2. As the member, open the message. **Expect** a reference, key, deadline and link, no appeal email address, and the system user as sender.
3. File 49 characters, then 50. **Expect** a clear refusal, then success.
4. As A, open Review → Appeals. **Expect** the case is readable but every action is refused.
5. As B, reply, then overturn. **Expect** the plan is shown first; the post is visible within a minute; the case shows "Outcome applied"; the member sees only "The \<site\> moderation team".
6. Repeat with two decision forms open. **Expect** the second is told the case is already decided.
7. Repeat after `PostDestroyer.destroy_old_hidden_posts` has removed the post. **Expect** it is restored and visible.

### 2. Suspended member (Story 2)

1. Suspend the member from the review queue, for a month. Sign in with a password and two-factor code. **Expect** `/appeals`, with no site header or sidebar.
2. Open `/latest`. **Expect** a redirect to `/appeals`.
3. With the same cookie:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -b cookies.txt -H 'X-Requested-With: XMLHttpRequest' "$BASE/latest.json"
curl -s -o /dev/null -w '%{http_code}\n' -b cookies.txt -H 'X-Requested-With: XMLHttpRequest' "$BASE/search.json?q=test"
curl -s -o /dev/null -w '%{http_code}\n' -b cookies.txt -X POST "$BASE/message-bus/test/poll" -d '/latest=0'
```

   **Expect** 403 for each.
4. File, then modify the suspension to an earlier date as another moderator. **Expect** the new date, the outcome message, no second suspension email, and the session still working if the member has another decision left to appeal. Otherwise appeal mode ends with the case (FR-053), and the member opens the outcome with the reference, key and email code.
5. Overturn a second suspension. **Expect** normal access on the next page load, and a penalty count that excludes it.
6. Suspend a member from their admin page only. **Expect** today's suspension message at sign-in.

### 3. Notice without an account (Story 3)

1. Report a post while signed out. As the notice team, close it with "No action". **Expect** an outcome email with reference, key, deadline and link.
2. Open the link in a clean browser and verify the same email. **Expect** access as notice submitter, still present after restarting the browser.
3. Repeat for a post in a private category. **Expect** the report and address, and no content.
4. File and overturn. **Expect** the post is in the review queue, still visible on the site, with a note linking to the case. The post's author is told nothing.

### 4. Category team (Story 4)

1. Hide a *Marketplace* post and appeal. **Expect** the category team can decide it and signs as "Marketplace moderation team".
2. Suspend from a *Marketplace* post and appeal. **Expect** the team can recommend but not decide; a member of the appeals group decides.
3. Reduce the team to two members. **Expect** the site name in the signature.
4. Make the decision-maker the only team member. **Expect** routing to the appeals group.

### 5. Evidence (Story 5)

1. Preview and file with links to a public post, a deleted post, someone else's personal message and a nonexistent post. **Expect** one card and three identical neutral messages, in preview and after filing.
2. As an admin reviewer, open the case. **Expect** cards for the deleted post and the message.
3. Edit the public post. **Expect** the card is unchanged.
4. Add an eleventh item. **Expect** a refusal with the text kept.
5. Copy a file's address and open it signed out. **Expect** refusal.

### 6. Representative (Story 6)

1. With another email, enter the reference and key at `/appeals`. **Expect** access as representative and a notification to the member.
2. Repeat with the reference only. **Expect** the same refusal as for a reference that does not exist.
3. As the member, end the access and replace the key. **Expect** the representative's open page stops working and the old key is refused.

### 7. Register (Story 7)

1. Open `/appeals/register` signed out, on a login-required site. **Expect** only the contract's seven fields.
2. Filter by year and outcome, then compare with the CSV export. **Expect** equal rows.
3. Open `/admin/reports/appeals`. **Expect** filed, overturned and median days by type.

### Failures and rollout

- Make a reversal raise, and confirm "pending" with no claim of effect; then remove the fault and confirm it is applied once.
- Migrate a database with existing statements. **Expect** references in original order.
- Turn appeals off with a case open. **Expect** party access and appeal mode stop at once, and resume with data intact.
