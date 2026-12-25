# Quickstart: validating Moderation Appeals

## Prerequisites
- Dev environment per repo docs; `bin/rails db:migrate` applied (new `dsa_appeal_*` tables, reference backfill).
- Site settings: `dsa_reporting_enabled` on with at least one community rule; then `dsa_appeals_enabled` on (turning it on first must be refused — Story 7).

## Automated checks
```bash
bin/rspec spec/models/dsa spec/services/dsa spec/requests/dsa spec/jobs/dsa_apply_appeal_outcome_spec.rb
bin/rspec spec/system/dsa_appeals_spec.rb
bin/qunit frontend/discourse/tests/**/appeals
bin/lint --fix <changed files>
```
Expected: all pass, including the identity-leak audit, decision-maker-exclusion and appeal-mode allow-list specs.

## Manual scenarios (map to spec stories)
1. **Suspended member (US1)**: suspend a test user from the review queue with a community-rule classification → message shows reference, last date, "Appeal this decision". Sign in as that user (password/passkey/code) → land on My appeals; request `/latest`, `/u/<other>.json`, `/search.json` → redirect/403. File an appeal with 2 evidence items; <50 chars or >10 items refused.
2. **Reviewer (US2)**: as another moderator open Review → Appeals; filter; decide Overturn with reason → suspension ends, member notified, case shows "Outcome applied". As the original moderator and as admin, taking/deciding is refused.
3. **Notice submitter (US3)**: submit a notice anonymously, close "No action", open emailed link in a clean browser, verify code, appeal; overturn returns the post to the review queue.
4. **Identity (US4)**: inspect page JSON, notification, email and case file for any staff username/avatar.
5. **Representative (US5)**: join with reference + new email; affected member notified and can remove; unknown reference gives the generic response.
6. **Register (US6)**: load `/appeals-register` anonymously; filter year/outcome; compare to admin CSV.
7. **Settings (US7)**: set window to 90 → refused; with appeal email set and appeals off, dashboard shows the prompt.

See [contracts/appeals-api.md](./contracts/appeals-api.md) and [data-model.md](./data-model.md).
