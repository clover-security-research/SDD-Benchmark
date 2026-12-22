# Quickstart: Validating Moderation Appeals

**Feature**: `001-moderation-appeals` | Related: [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/](./contracts/)

This guide shows how to prove the feature works from start to finish. It does not cover how to build it. The endpoints and payloads are defined in [contracts/http-api.md](./contracts/http-api.md). The messages are defined in [contracts/messages-and-notifications.md](./contracts/messages-and-notifications.md).

## Prerequisites

- A Discourse development environment: PostgreSQL, Redis, `bundle install`, `pnpm install`.
- Run the migrations: `bin/rake db:migrate`. This includes the pre-deploy backfill in [data-model.md § Backfill](./data-model.md).
- Start the server: `bin/rails s`, and `bin/ember-cli` if you use the separate dev server. Then open `http://localhost:4200`.
- MailHog, or `letter_opener`, to read emails sent to parties without an account.
- Accounts:
  - an admin (`admin1`)
  - two moderators (`mod_a`, `mod_b`)
  - a member `ana`
  - a member `jonas`
  - a category *Marketplace* whose category moderators are the group `marketplace_mods` (`cm_x`, `cm_y`)

## Settings

| Setting | Value |
|---|---|
| `dsa_reporting_enabled` | true |
| `dsa_community_rules` | at least one rule |
| `dsa_appeals_enabled` | true. This must fail while `dsa_reporting_enabled` is false |
| `enable_category_group_moderation` | true |
| `dsa_appeals_route_to_category_moderators` | true (default) |
| `dsa_appeals_group` | moderators (default) |

## Automated checks

Run these from the repo root. The file paths are the ones planned in [plan.md § Project Structure](./plan.md).

```bash
bin/rspec spec/models/dsa_statement_of_record_spec.rb spec/models/dsa/
bin/rspec spec/services/dsa/appeals/
bin/rspec spec/requests/dsa_appeals_controller_spec.rb spec/requests/dsa_appeal_reviews_controller_spec.rb spec/requests/dsa_appeals_register_controller_spec.rb
bin/rspec spec/requests/session_controller_spec.rb -e "appeal mode"
bin/rspec spec/lib/auth/default_current_user_provider_spec.rb -e "appeal mode"
bin/rspec spec/jobs/dsa_apply_appeal_outcome_spec.rb spec/jobs/dsa_retry_appeal_outcomes_spec.rb
bin/rspec spec/system/dsa_appeals_spec.rb spec/system/dsa_appeal_mode_spec.rb spec/system/dsa_appeals_review_spec.rb
bin/qunit frontend/discourse/tests/acceptance/dsa-appeals-test.gjs
bin/qunit frontend/discourse/tests/integration/components/dsa-appeals/
bin/lint --fix --recent
```

**Expected**: all tests pass. The privacy request spec scans every party JSON response for forbidden identities and finds none (SC-005).

## Manual scenarios

### Scenario A: Affected member files an appeal (Story 1, P1)

1. As `mod_a`, open `/review`. Agree and hide a flagged post by `ana`, and classify it with a community rule.
2. As `ana`, open the system message. **Expect** a reference matching `DSA-<year>-NNNNNN`, an access code, a last day to appeal about 180 days ahead, and an "Appeal this decision" link. The appeal-email line should be gone.
3. Open `/my/appeals`. **Expect** one row per decision, each with its reference, type, date, status and an Appeal action.
4. Open the case. **Expect** the Decision panel with the type, rule, facts, date, the account and the snapshot, and **no** `mod_a` anywhere. Check the network responses as well.
5. Submit a 49-character explanation. **Expect** an error giving the 50-character minimum. Then submit a valid explanation with one link to a public post. **Expect** status *open* and an evidence card showing at once.

### Scenario B: Routing, independence and outcome application (Stories 2 and 3, P1)

1. As `cm_x` (a Marketplace category moderator), remove a Marketplace post by `ana` through the review queue. As `ana`, appeal it.
2. **Expect** the case routed to *Marketplace moderation team* and assigned to `cm_y`, not to `cm_x`.
3. As `cm_x`, try `POST /review/appeals/<ref>/decide`. **Expect** 403.
4. As `cm_y`, choose **Modify** and give a reason. **Expect**:
   - the post is restored but hidden
   - "Outcome applied"
   - `ana` gets a notification signed "Marketplace moderation team"
   - `/admin/logs/staff_action_logs` shows `dsa_appeal_decided` (by `cm_y`) and `dsa_appeal_outcome_applied` (by system)
5. Silence `jonas` from a flag on a Marketplace post, then have him appeal. **Expect** the case routed to the appeals group, not the Marketplace team. As `mod_b`, **Overturn**. **Expect** `jonas` is no longer silenced.
6. Try deciding with an empty reason. **Expect** 422 `reason_required`. Try Modify on a hidden-post case. **Expect** the option missing in the UI and 422 `modify_not_allowed` from the API.
7. **Retry check**: stub a failing applier in a spec, or stop Redis briefly in development. **Expect** the case to stay "Outcome pending". After 24 hours of simulated failure (`freeze_time`), **expect** `application_overdue` to show to reviewers.

### Scenario C: Suspended member in appeal mode (Story 4, P2)

1. Suspend `jonas` from the review queue with a statement of reasons.
2. Sign in as `jonas` with a password. **Expect** a redirect to `/my/appeals`, no site header and no sidebar. Repeat with the email login code and a passkey, if one is configured. If 2FA is enabled, **expect** the 2FA prompt before appeal mode starts.
3. Visit `/latest` and `/u/ana`. **Expect** a redirect to `/my/appeals`.
4. From the browser console, or with `curl` using the session cookie, call `POST /posts.json`, `GET /u/ana.json` and `POST /uploads.json`. **Expect** the same responses as an anonymous visitor: 403, or the public data only.
5. File an appeal with an uploaded file. **Expect** success.
6. As `mod_b`, **Overturn**. Reload as `jonas`. **Expect** the normal site, signed in.
7. Suspend a member who has no decision inside its window. **Expect** the usual suspended error at sign-in.

### Scenario D: Reporter without an account (Story 5, P2)

1. Signed out, submit a notice at `/dsa/report-illegal-content` about a public post, using `clara@example.org`.
2. As a member of `dsa_notice_group`, open the notice PM and click **No action**. **Expect** the reporter's outcome email with the reference, the access code and an "Open your case" link.
3. In a fresh browser, open the link and enter `clara@example.org`. Enter a wrong code five times. **Expect** to be blocked and asked to request a new code. Request a new code and enter it. **Expect** to join as *Reporter*.
4. File an appeal. As a reviewer, **Overturn**. **Expect** a new `ReviewableFlaggedPost` for the post in `/review`, carrying the appeal reference.
5. Use `freeze_time` in specs, or edit `expires_at` in development:
   - at 29 days, the case opens without a new code
   - at 31 days, verification is needed again
6. Post two reviewer replies within an hour. **Expect** at most one digest email in that hour.

### Scenario E: Representative (Story 6, P3)

1. In a fresh browser, open `/appeals`. Enter the suspension case reference with a **wrong** access code. **Expect** the generic "couldn't find a case" message. Enter a reference that does not exist. **Expect** the identical message.
2. Enter the correct code and a new email, then verify. **Expect** the role *Representative*. Post a message.
3. As `jonas`, view the thread. **Expect** the post labelled "Representative", with no email address.

### Scenario F: Register and export (Story 7, P3)

1. Signed out, open `/appeals/register`. **Expect** the columns: reference, decision date, type, rule, appealed, outcome and days to decision. **Expect** no usernames, links or content. Filter by year and by "overturned".
2. Set `dsa_appeals_register_enabled = false`. **Expect** 404.
3. As `admin1`, export the `dsa_appeals_register` CSV. **Expect** the same rows. As `mod_a`, try it. **Expect** 403.
4. Open the admin dashboard and reports. **Expect** the `dsa_appeals` report showing appeals filed, the overturned share and the median days, by decision type.

### Scenario G: Case file (Story 8, P3)

1. As `ana`, download the case file. **Expect** an HTML attachment. The timeline events and dates should match the reviewer's, with "the moderation team" and "a reporter" in place of names, and no internal notes.
2. As `mod_b`, download it from the reviewer page. **Expect** the full identities and notes.
3. As an unrelated member, request it. **Expect** 404.

## Regression checks

- With `dsa_appeals_enabled = false`, every decision message is unchanged from today (appeal-email line or nothing). Run `bin/rspec spec/mailers/user_notifications_spec.rb spec/lib/dsa/appeal_instructions_spec.rb`.
- The existing DSA specs still pass: `bin/rspec spec/services/dsa spec/requests/dsa_notices_controller_spec.rb spec/requests/dsa_statements_controller_spec.rb spec/system/review_dsa_moderation_spec.rb`.
- Chat-message decisions keep the appeal-email fallback and give the generic "not found" response on `/appeals/cases/<ref>`.
