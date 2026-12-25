# Quickstart: validating Moderation Appeals

## Prerequisites
```bash
bin/rails db:migrate && RAILS_ENV=test bin/rails db:migrate
# dev data: enable settings in a console or admin
SiteSetting.dsa_reporting_enabled = true
SiteSetting.dsa_appeals_enabled = true
SiteSetting.dsa_community_rules = [{ground: "Harassment", explanation: "No harassment"}].to_json
```
Run the post-migration backfill job once on a site with existing statements (`Jobs::DsaAppealBackfill.new.execute({})`).

## Automated
```bash
bin/rspec spec/models/dsa spec/services/dsa spec/requests/dsa_appeals* spec/jobs/dsa_*
bin/rspec spec/system/dsa_appeals*          # member, suspended (appeal mode), reviewer, accountless journeys
bin/qunit frontend/discourse/tests/**/dsa-appeals*
bin/lint --fix <changed files>
```

## Manual end-to-end scenarios (map to spec stories)
1. **US1/US2**: hide a flagged post as a moderator → decision message has `DSA-<year>-<n>`, deadline, link, code. Sign in as the author, open *My appeals*, file a 50+ char appeal with a forum-post link → evidence card with snapshot. As a different reviewer: *Review → Appeals*, Overturn with reason → post visible, case "Outcome applied", parties notified under the team name.
2. **US3**: suspend the member, sign in → lands on My appeals; `curl` any other endpoint with the session → 302/403; post in case works; sign out.
3. **US4/US5**: close a notice with *No action* → email with reference; open link logged out, verify code, appeal; in another browser it requires verification; join as representative with reference + access code; reference alone yields identical generic failure.
4. **US6/US7**: category with moderation group → case visible only to that team; decision-maker (also admin) cannot assign/decide (UI and direct PUT). Collect party pages, JSON, emails, case file → grep for staff usernames/ids: none.
5. **US8/US9**: anonymous `/appeals/register` with filters; admin CSV with a rule starting `=` is neutralised; case file opens inertly with script payload in a post.
6. **US10**: enable → legacy email line replaced; disable → legacy returns; window setting `179` rejected; admin notice when legacy email set and appeals off.

Contracts: [party](./contracts/party-endpoints.md), [reviewer/admin](./contracts/reviewer-admin-endpoints.md), [register](./contracts/public-register.md), [appeal mode](./contracts/appeal-mode-allowlist.md). Data: [data-model.md](./data-model.md).
