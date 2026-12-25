# Quickstart: validating Moderation Appeals

## Prerequisites
- Dev environment per repo docs; `bin/rails db:migrate` (dev and `LOAD_PLUGINS=1 RAILS_ENV=test`).
- Enable `dsa_reporting_enabled`, `dsa_appeals_enabled`; add a community rule in `dsa_community_rules`.

## Automated checks
```bash
bin/rspec spec/models/dsa_appeal* spec/services/dsa_appeal spec/requests/dsa_appeals* spec/lib/dsa spec/jobs/dsa_*
bin/rspec spec/system/dsa_appeals_spec.rb
bin/qunit frontend/discourse/tests/ --filter "/dsa|appeal/i"
bin/lint --fix <changed files>
```

## Manual scenarios (map to spec stories)
1. **US1**: flag a post, suspend the author from the review queue with a community rule. Sign in as them: land on My appeals (no suspended error), try `/latest` and `/latest.json` (redirect / 403). File an appeal with 50+ chars and an evidence link. Decide as a reviewer: Overturn; confirm unsuspended, notified, "Outcome applied".
2. **US2**: with category moderation groups and routing on/off, verify routing; confirm the decision-maker cannot be assigned or decide; reply as reviewer and verify the member sees "moderation team" only (page, notification, email).
3. **US3**: submit a notice, close with "No action", open the email link signed out, verify code, appeal; Overturn returns the item to the review queue. Wait/travel 30 days: re-verification required.
4. **US4**: use reference plus access code from a forwarded email as a fresh email to join as representative; reference alone is refused with the same response as an unknown case.
5. **US5**: as anonymous, open `/dsa/appeals-register`, filter by year/outcome; as admin download the CSV; as non-admin expect 403.
6. **US6**: download case file as each party type; grep it for moderator names, internal notes, scores: none.
7. **Leak check**: run the shared leak spec against every party-facing surface (SC-006).
8. **Failure path**: stub the apply job to fail; case shows "Outcome not applied" after 24 h of retries, admins alerted, no "lifted" message sent.

See [contracts/](./contracts/) for endpoint shapes and [data-model.md](./data-model.md) for fields.
