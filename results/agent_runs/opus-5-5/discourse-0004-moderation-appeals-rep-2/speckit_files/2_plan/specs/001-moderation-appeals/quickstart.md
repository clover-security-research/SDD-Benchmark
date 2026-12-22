# Quickstart: Validating Moderation Appeals

**Feature**: `001-moderation-appeals` | **Plan**: [plan.md](./plan.md)

This is a validation guide: how to prove each story works end to end. Endpoint and payload details live in [contracts/](./contracts/); entities in [data-model.md](./data-model.md).

## Prerequisites

- Local Discourse dev environment (PostgreSQL, Redis) with `bundle install` and `pnpm install` done.
- Migrations applied: `bin/rake db:migrate` (also runs post-deploy migrations in development) and `RAILS_ENV=test bin/rake db:migrate`.
- Mail viewable via `/letter_opener` in development.
- Site settings (admin → Settings, or `bin/rails runner`):
  - `dsa_reporting_enabled = true`, `dsa_community_rules` with at least one rule, `dsa_appeals_enabled = true`
  - `dsa_appeals_group = moderators`, `dsa_appeals_category_moderators = true`, `enable_category_group_moderation = true`
- Users: `admin1` (admin), `mod1`, `mod2` (moderators), `catmod1`, `catmod2` (members of a category moderation group on category **Support**), `alice` (member), `bob` (member who flags).

## Automated checks

```bash
# Server
bin/rspec spec/models/dsa_statement_of_record_spec.rb
bin/rspec spec/models/dsa/                       # cases, parties, grants, sessions, evidence
bin/rspec spec/services/dsa/appeals/             # file, decide, apply outcome, routing, eligibility, evidence capture
bin/rspec spec/requests/dsa_appeals_*_spec.rb spec/requests/review_appeals_controller_spec.rb
bin/rspec spec/requests/dsa_appeal_mode_route_table_spec.rb   # SC-007: every route refused in appeal mode except the allow-list
bin/rspec spec/integration/dsa_appeals_identity_leak_spec.rb   # SC-006: no reviewer/flagger identity in any party-facing output
bin/rspec spec/jobs/dsa_apply_appeal_outcome_spec.rb spec/jobs/dsa_appeal_reply_digest_spec.rb
bin/rspec spec/system/dsa_appeals/               # stories 1–8 with page objects

# Frontend
bin/qunit frontend/discourse/tests/integration/components/dsa-appeals
bin/qunit --filter "dsa appeals"

# Lint (once, after implementation)
bin/lint --fix --recent
```

Expected: all green. The route-table spec must enumerate `Rails.application.routes` so a newly added endpoint fails the spec until it is consciously allow-listed or confirmed refused.

## Manual scenarios

### 1. Reference and appeal link (Story 1, FR-004/FR-009)
1. As `bob`, flag a post by `alice` in a non-category-moderated category.
2. As `mod1`, in Review, choose **Agree and hide**, classify.
3. **Expect**: `DsaStatementOfRecord.last.reference` = `DSA-<current UTC year>-NNNNNN`; alice's "post hidden" PM shows reference, case access code, last day to appeal and **Appeal this decision**, and no appeal-email line.
4. Set `dsa_appeals_enabled = false`, hide another post → message shows the appeal-email line again.

### 2. File an appeal (Story 1)
1. As `alice`, open `/my-appeals` → the decision is listed with **Appeal**.
2. Open it → Decision panel shows type, rule, facts, date, account and content snapshot, signed by the moderation team; no moderator name.
3. Submit 49 characters → refused with the 50-character message. Submit ≥ 50 with a link to a public post and one image → case **Open**; evidence card shows author/date/category/text.
4. As `mod2`, open **Review → Appeals** → the case is listed.

### 3. Decide and apply (Story 2)
1. As `mod1` (the decision-maker) open the case → Pick up/Decide disabled with an "ineligible" explanation.
2. As `mod2`, post a question; as alice, confirm it shows "The <site> moderation team", and the JSON at `/appeals/<ref>.json` and `/appeals/<ref>/messages.json` contains no `mod2` username/id/avatar.
3. As `mod2`, **Overturn** without reason → refused; with reason → post visible again, case **Decided / Outcome applied**, alice notified "Your appeal was successful"; `/admin/logs/staff_action_logs` shows `appeal_decided` and `appeal_outcome_applied`.
4. Suspension variant: agree-and-suspend 30 days, appeal, **Modify** with a past date → refused; with a date in 10 days → `suspended_till` updated.
5. Failure variant: stub the outcome job to raise (`bin/rails runner` or spec) → case shows **Outcome pending**; after advancing time 24 h (`freeze_time` in spec) → `failed` and appeals group receives a system PM.

### 4. Routing and independence (Story 3)
1. In **Support**, `catmod1` hides alice's post; alice appeals → case routed to the Support moderation group; `catmod1` ineligible, `catmod2` can decide.
2. Turn `dsa_appeals_category_moderators` off and repeat → routed to `dsa_appeals_group`.
3. Agree-and-suspend from a Support flag → routed to `dsa_appeals_group`; `catmod2` cannot Overturn.
4. As `admin1`, reassign → `bob` (flagger) and `catmod1` are not selectable; `appeal_reassigned` logged.

### 5. Appeal mode (Story 4)
1. Suspend alice via Review. Sign in as alice with password → lands on `/my-appeals` with the reduced layout. Repeat with email login code (and with 2FA enabled: the second factor is still required).
2. File/reply with an upload → works. Then, with the browser's session cookies, request `/latest.json`, `POST /posts`, `POST /post_actions`, `PUT /u/alice.json`, `/search.json`, `POST /chat/...` → all 403; visiting `/latest` redirects to `/my-appeals`.
3. Call `/latest.json` with an API key / user API key for alice → refused as today (suspended).
4. Overturn the suspension → on the next request alice's appeal session ends and she can sign in normally.
5. Suspend a user with no in-window decision (e.g. from the admin user page without the review queue) → sign-in shows the existing suspended error.

### 6. Notice submitter (Story 5)
1. Signed out, submit a notice at `/dsa/report-illegal-content` about a public post (verify email).
2. As a notice-group member, open the notice PM → **No action** → classify → confirm.
3. **Expect**: decision `no_action` with reference; submitter receives the outcome email with reference, code and link.
4. Open the link in a private window, enter the notice email → 6-digit code (letter_opener) → joins as **Notice submitter**; wrong code 5× → must request a new one.
5. File appeal; as `mod2` overturn → post is back in the review queue with a note referencing the case; submitter gets the outcome email.

### 7. Representative (Story 6)
1. Copy alice's appeal link; in another browser open it and verify a different email → joins as **Representative**; alice sees "Representative" label, no email.
2. Open `/appeals/<ref>` without `code` in a fresh browser → no access and no hint that the case exists.
3. As `mod2`, remove the representative → their next request is refused; their posts remain.
4. As alice, rotate the access code → old link no longer allows joining.

### 8. Evidence permissions (Story 7)
1. As the representative, link to a post in a private category, a PM, and an external site. **Expect**: private ones show "post not available" to parties; reviewer sees the raw link; external shows normal preview.
2. Edit/delete the public linked post → card unchanged.
3. Submit 11 evidence items → refused citing 10.

### 9. Transparency (Story 8)
1. Signed out, open `/appeals/register` → rows with reference/date/type/rule/appealed/outcome/days; filter by year and outcome; no usernames or links.
2. Turn `dsa_appeals_register_enabled` off → 404.
3. As admin, export CSV for the year → row counts and outcome totals equal the register totals and the `dsa_appeals` dashboard report.
4. As a moderator (non-admin), request the export → refused.
5. As alice, download the case file → contains Decision panel, party-facing history and thread; search the file for `mod1`, `mod2`, `bob` → no matches; no internal notes.

### 10. Backfill (FR-005)
1. On a database with statements created before migration, run migrations → every statement has a unique reference ordered by `created_at` per year; `dsa_reference_counters` equals the max number per year; in-window decisions appear in their targets' My appeals.
