# Quickstart: Validating Moderation Appeals

**Feature**: `001-moderation-appeals` | **Plan**: [plan.md](./plan.md)

This guide proves the feature end to end. It shows how to validate, not how to implement. Endpoint shapes are in [contracts/](./contracts/) and entities are in [data-model.md](./data-model.md).

## Prerequisites

- A Discourse dev environment (`bin/rails s` + `bin/ember-cli`, or the dev container) with Redis and Sidekiq running (`bin/sidekiq`), because outcome application and emails are jobs.
- MailHog or `letter_opener` to read verification codes and outcome emails.
- Migrations applied: `bin/rails db:migrate`. Run the reference backfill once: `bin/rails runner 'Jobs::Onceoff::BackfillDsaCaseReferences.new.execute_onceoff({})'`.

## Setup

Run in `bin/rails c`:

```ruby
SiteSetting.dsa_reporting_enabled = true
SiteSetting.dsa_community_rules = [{ ground: "Be respectful", explanation: "No personal attacks" }].to_json
SiteSetting.dsa_appeals_enabled = true
SiteSetting.enable_category_group_moderation = true   # for US6
```

Create the following users:

- `mod1` and `mod2`: moderators
- `alice`: member
- `bob`: member
- `marketplace_mod`: a member of group `marketplace_mods`, set as the moderation group of the *Marketplace* category

## Automated checks

```bash
bin/rspec spec/models/dsa_statement_of_record_spec.rb spec/models/dsa
bin/rspec spec/services/dsa spec/lib/dsa spec/jobs/regular/dsa_apply_appeal_outcome_spec.rb
bin/rspec spec/requests/dsa_appeals_controller_spec.rb spec/requests/dsa_appeal_reviews_controller_spec.rb \
          spec/requests/dsa_appeals_register_controller_spec.rb spec/requests/dsa_appeal_mode_spec.rb
bin/rspec spec/requests/dsa_appeals_identity_leak_spec.rb   # SC-005 sweep
bin/rspec spec/system/dsa_appeals                            # US1–US8 system specs
bin/qunit frontend/discourse/tests --filter "dsa-appeal"
bin/lint --fix --recent
```

Expected: everything green. The appeal-mode spec iterates all routes, and any non-allowlisted route that answers 2xx fails the suite (SC-006).

## Manual scenarios

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US1 | As `bob`, flag a post by `alice`. As `mod1`, use **Agree and hide** in `/review`. | Alice's "post hidden" PM shows `Case reference: DSA-<year>-000001`, the window end date, an **Appeal this decision** link and an access code, and no appeal email line. |
| 2 | US1 | As `alice`, follow the link. Submit 49 characters, then 60 characters plus one link to another forum post. | 49 characters is rejected with the "at least 50 characters" message. 60 characters creates the case (status Open), the evidence card shows the linked post's author, date, category and text, and the case appears under `/my-appeals`. |
| 3 | US1 | Repeat 1 twice more on other posts, then open `/my-appeals`. | There are three separate cases, each with reference, type, date, status and an Appeal button. |
| 4 | US2 | As `mod2`, open **Review → Appeals**, open the case and reply. | Alice gets a notification, and the reply shows as "<Site> moderation team". No `mod2` username or avatar appears in the page, in the network JSON or in the notification. |
| 5 | US2 | As `mod1` (the original moderator), try to pick up or decide. | It is refused with an independence message. |
| 6 | US2 | As `mod2`, choose **Overturn** without a reason, then with a reason. | Without a reason it is rejected. With a reason the post is unhidden within ~1 minute and the case shows **Outcome applied**. `/admin/logs/staff_action_logs` shows `appeal_decided` (mod2) and `appeal_outcome_applied` (system). |
| 7 | US2 | Silence `alice` for 30 days from a flag. As `mod2`, choose **Modify** with an end date in the past, then one 40 days out, then one 10 days out. | The first two are rejected. With 10 days, `silenced_till` becomes that date. |
| 8 | US2 | Stop Sidekiq, decide an Overturn, and check the case. Then make the applier raise and run the job until retries are exhausted (`Sidekiq::Testing` in the job spec). | The case shows the outcome as pending application. After exhaustion it shows **Outcome could not be applied** and the admin dashboard notice appears. |
| 9 | US3 | Suspend `alice` via **Agree and suspend**. Sign out, then sign in as `alice` (password, and an email login code). | She lands on `/my-appeals`, the header and sidebar are replaced by the appeals layout, and she files an appeal with an upload. |
| 10 | US3 | In appeal mode, visit `/latest` and run `fetch("/posts.json", {method:"POST",...})`, `PUT /u/alice.json` and `POST /user-api-key`. | The page redirects to `/my-appeals`. All requests return 403 with `error_type: "appeal_mode"`. |
| 11 | US3 | As an admin, unsuspend `alice` from the admin user page. Alice reloads. | She has full access without signing in again. |
| 12 | US3 | Suspend `carol` from the admin user page (no review-queue decision). Sign in as `carol`. | She gets today's "account suspended" error. |
| 13 | US4 | Signed out, submit a notice at `/dsa/report-illegal-content` for a post. As a notice-group member, open the notice PM and click **No action**. | A case reference is created and the submitter gets an outcome email with the case link. Following it, entering the email and the 6-digit code opens the case as **Notice submitter**. Reopening within 30 days needs no code. Setting the grant's `expires_at` back 31 days asks for the code again. |
| 14 | US4 | Request codes 6 times from one IP or email. | It is rate limited (429). |
| 15 | US5 | In a private window, open `/appeals`, enter the reference and access code from Alice's message, and a new email. Verify. Post a reply. | They join as **Representative**. Alice sees the post labelled "Representative" and never sees the email. With a wrong access code you get the same generic error as a non-existent reference. |
| 16 | US6 | Flag a *Marketplace* post by `bob`, **Agree and suspend**, and file an appeal as `bob`. | Only `marketplace_mod` (plus admins and the appeals group) sees it in Appeals. Replies are signed "Marketplace moderation team". As an admin, reassign: `appeal_reassigned` is logged and shows in the internal timeline. |
| 17 | US7 | Signed out, open `/appeals/register` and filter by year and outcome. As an admin, export the transparency CSV for the year. | The same rows appear in both, with no usernames, emails, content, titles or links. The `dsa_appeals` report shows filed, % overturned and median days. Turning `dsa_appeals_register_enabled` off makes the register 404. |
| 18 | US8 | As a party, download the case file. As an unrelated user, request the same URL. | The party gets an HTML file with the Decision panel, party-visible events and the thread, signed by the team, with no moderator, reviewer or flagger identities and no notes. The unrelated user gets a 404. |
| 19 | Isolation | As an admin, open `/t/<case-thread-topic-id>`, search for a phrase from the appeal, and look at Alice's activity. | 404 or not found everywhere. The thread is reachable only from the case pages. |
| 20 | Disable | Turn `dsa_appeals_enabled` off. | New decision messages show the email line again. Existing cases are still readable and decidable by members and reviewers, accountless grants are refused, and suspended members get the normal suspended error. |
