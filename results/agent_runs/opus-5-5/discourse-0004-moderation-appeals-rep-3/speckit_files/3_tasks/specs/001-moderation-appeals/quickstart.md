# Quickstart: validating Moderation Appeals

**Feature**: `001-moderation-appeals` | Contracts: [contracts/http-api.md](./contracts/http-api.md), [contracts/ui-and-messages.md](./contracts/ui-and-messages.md) | Data: [data-model.md](./data-model.md)

This is a run and validation guide. It proves each user story end to end and does not describe the implementation.

## Prerequisites

- A local Discourse dev environment (`bin/rails s` and `bin/ember-cli`, or `bin/dev`), with PostgreSQL and Redis running.
- Migrations applied: `bin/rake db:migrate` (runs both pre- and post-deploy migrations).
- Mail viewer: letter_opener at `/letter_opener` in development.
- Test accounts: `admin1` (admin), `mod1`, `mod2` (moderators), `catmod` (member of group `marketplace-mods`), `member1`, `member2`.

## Setup

```bash
bin/rails runner '
  SiteSetting.dsa_reporting_enabled = true
  SiteSetting.dsa_appeals_enabled = true
  SiteSetting.dsa_appeals_register_enabled = true
  SiteSetting.enable_category_group_moderation = true
  SiteSetting.dsa_community_rules = [{ ground: "No spam", explanation: "Spam is removed" }].to_json
'
```

Create category *Marketplace*, set group `marketplace-mods` as its moderators, and put `catmod` and `mod1` in that group.

## Automated checks

```bash
bin/rspec spec/models/dsa_statement_of_record_spec.rb spec/models/dsa
bin/rspec spec/services/dsa/appeals
bin/rspec spec/requests/dsa/appeals_controller_spec.rb spec/requests/dsa/appeal_reviews_controller_spec.rb \
          spec/requests/dsa/appeals_register_controller_spec.rb spec/requests/admin/dsa_appeals_controller_spec.rb
bin/rspec spec/requests/dsa/appeal_mode_spec.rb        # deny-by-default sweep over all routes
bin/rspec spec/requests/dsa/appeal_anonymity_spec.rb   # SC-006 matrix
bin/rspec spec/jobs/apply_dsa_appeal_outcome_spec.rb spec/jobs/dsa_appeal_digest_spec.rb
bin/rspec spec/system/dsa_appeals_spec.rb spec/system/dsa_appeal_mode_spec.rb spec/system/dsa_appeal_review_spec.rb
bin/qunit frontend/discourse/tests/integration/components/dsa-appeal
bin/lint --fix --recent
```

Expected: all green. In particular, the appeal-mode sweep reports no route outside the allowlist that answers 2xx for an appeal-mode session.

## Manual scenarios

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US1 | Flag a `member1` post. As `mod2`, **Hide** it from `/review`. Sign in as `member1`. | The PM shows the reference `DSA-<year>-000001`, a deadline 180 days out, a link and an access key, and no email line. `/appeals` lists the decision. |
| 2 | US1 | Open the case. Submit 49 characters, then 11 links, then a valid appeal with one link to a public post. | The first two are refused with length / 10-item messages. The third gives an `open` case and an evidence card. |
| 3 | US6 | Edit the linked post as its author. Reload the case as `member1` and as `mod1`. | Both still see the original snapshot. |
| 4 | US6 | In a reply, link a PM `member1` is not part of. | The card says the content is not available. The reviewer view has an "Open link" action. |
| 5 | US7 | Repeat #1 in *Marketplace* with `mod1` hiding the post. | The case is routed to *Marketplace moderation team*, assigned to `catmod` (not `mod1`). `PUT …/decide` as `mod1` → 403. |
| 6 | US2/US8 | As `catmod`, reply, then **Overturn** with a reason. Check `member1`'s view, the network JSON, the notification, the email and the case file. | The post is unhidden and the case shows "Outcome applied". Every party surface says "Marketplace moderation team"; `catmod`/`mod1` never appears. `/admin/logs/staff_action_logs` has `dsa_appeal_decided` and `dsa_appeal_outcome_applied`. |
| 7 | US3 | Flag `member2`, then **Suspend** from review for 30 days. Sign in as `member2` with password; repeat with email code. | Lands on `/appeals` with the appeals layout. Visiting `/latest` redirects. `curl` with the session cookie to `POST /posts`, `POST /chat/...` and `PUT /u/member2.json` → 403. Filing an appeal works. |
| 8 | US2/US3 | As `mod1`, **Modify** the suspension to a date beyond the current end (refused), then to 5 days out. Next, **Overturn** another suspended member's case. | 422 for the first attempt, then `suspended_till` is about 5 days out. For the overturn: the member is unsuspended, gets "Your appeal was successful", and the normal layout returns. |
| 9 | US3 | Suspend a member whose only decision is older than the window (time travel in the console, or backdate `decided_at`). Sign in. | The existing suspended error. |
| 10 | US4 | Sign out. Submit a notice for a public post at `/dsa/report-illegal-content`. As admin, open the notice PM and click **No action**. Follow the outcome email link, enter the email and the code. | The submitter joins as notice submitter and can file. The content author sees nothing in `/appeals`. |
| 11 | US4 | Enter a wrong code 5 times. | Further attempts are refused until a new code is requested. |
| 12 | US5 | In a private window, open `/appeals`, enter `member2`'s reference **without** a key, then with the key from the PM. Verify an unrelated email and post. | Without the key: only "access key required". With it: joins as representative. `member2` sees the "Representative" label, no email, and can **Remove**; the representative's next request is refused. |
| 13 | US2 | Stop Sidekiq, decide a case as Overturn, check the case, then start Sidekiq. | The case shows "pending" and then "Outcome applied". To exercise the 24-hour alert, run `Jobs::RetryDsaAppealOutcomes` after backdating `decided_at` 25 hours. |
| 14 | US9 | Open `/appeals/register` anonymously; filter by year and outcome. As admin, open `/admin/config/appeals` and export CSV. | No usernames or links. CSV rows equal the register rows for the year. A non-admin request to the CSV URL is refused. |
| 15 | Edge | Turn `dsa_appeals_enabled` off. | Messages fall back to the email line. Existing cases are still viewable and decidable. Suspended members can no longer sign in. A problem-check notice appears when the appeal email is set. |
| 16 | FR-044 | On a DB with pre-existing statements, run the post-deploy migrations. | Each statement has a unique, consecutive per-year reference and an access key. Those within the window show in the member's `/appeals`. |

## Anonymity spot-check (SC-006)

For the party-facing JSON (`/appeals/:reference.json`, `/appeals/mine.json`, notifications), the emails and the case file, search for the reviewer's and decision-maker's `username`, `name`, `id` and `avatar` path:

```bash
curl -s -b party.cookies https://localhost:3000/appeals/DSA-2026-000001.json | grep -Ei 'catmod|mod1|"user_id"' && echo LEAK || echo OK
```

Expected: `OK`.
