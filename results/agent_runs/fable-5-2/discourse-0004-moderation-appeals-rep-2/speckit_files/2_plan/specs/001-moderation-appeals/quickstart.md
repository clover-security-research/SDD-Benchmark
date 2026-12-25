# Quickstart: validating Moderation Appeals

A run guide for proving the feature end to end on a development site. Endpoint shapes are in [contracts/](./contracts/), fields in [data-model.md](./data-model.md), access rules in [contracts/authorization.md](./contracts/authorization.md).

## Prerequisites

- Development environment for this repository (PostgreSQL, Redis, `bundle install`, `pnpm install`), migrations run with `bin/rake db:migrate`.
- Sidekiq running, and a way to read outgoing mail in development (`/rails/mailers` or MailHog).
- Accounts: one admin, two moderators (`mod_a`, `mod_b`), three members (`alice`, `bob`, `carol`). One category with a moderation group that contains `mod_a` and one more member.

## Setup

In **Admin → Settings**:

1. Add at least one entry to `dsa_community_rules`, then enable `dsa_reporting_enabled`.
2. Enable `dsa_appeals_enabled`. Confirm it refuses to turn on while `dsa_reporting_enabled` is off.
3. Leave `dsa_appeals_group` (moderators), `dsa_appeals_category_routing` (on), `dsa_appeal_window_days` (180) and `dsa_appeals_register_enabled` (on) at their defaults. Confirm the window refuses a value below 180.
4. For the category-team scenario, enable `enable_category_group_moderation`.

## Automated checks

```bash
# Backend
bin/rspec spec/models/dsa spec/services/dsa spec/lib/dsa spec/lib/guardian/dsa_appeal_guardian_spec.rb
bin/rspec spec/requests/dsa spec/requests/session_controller_spec.rb spec/requests/omniauth_callbacks_controller_spec.rb
bin/rspec spec/jobs/apply_dsa_appeal_outcome_spec.rb spec/jobs/export_csv_file_spec.rb spec/mailers/dsa_appeal_mailer_spec.rb
bin/rspec spec/lib/auth/default_current_user_provider_spec.rb spec/models/reviewable_spec.rb

# System
bin/rspec spec/system/dsa_appeals

# Frontend
bin/qunit --filter "/appeal/i"

# Lint (once, at the end)
bin/lint --fix --recent
```

Expected: all green, including the negative cases listed at the end of `contracts/authorization.md`.

## Manual scenarios

### 1. Decision carries a reference (US1)

1. As `bob`, flag a post by `alice`. As `mod_a`, agree and hide it from the review queue, choosing a community rule.
2. Open `alice`'s message. **Expect** a `DSA-<year>-<6 digits>` reference, a last appeal date 180 days out and a link to `/appeals/<reference>`; no "contact <email>" line.
3. As `alice`, open **My appeals**. **Expect** the case listed with an Appeal action. As `carol`, open the same URL. **Expect** the same screen as for `/appeals/DSA-2026-999999`.

### 2. File, review, overturn (US1, US2)

1. As `alice`, file an appeal with a 20-character explanation → refused. File with 50+ characters → filed.
2. As `mod_a` (who hid the post), open **Review → Appeals**. **Expect** the case listed as not available to them; opening or deciding it is refused. Repeat as the admin if the admin took the decision.
3. As `mod_b`, pick up the case, reply, and confirm `alice` gets a notification signed by the moderation team with no moderator name in the page data (inspect the JSON response).
4. As `mod_b`, choose **Overturn** with a reason. **Expect** the post visible again within moments, the case showing "Outcome applied", a notification to `alice`, and three staff-log entries visible to staff only.
5. Try to decide again → refused.

### 3. Limited reversal (US2 scenario 7)

1. Silence `alice` for one day from the review queue (case A). Let it expire (or adjust the date in the console), then silence her again (case B).
2. Appeal and overturn case A. **Expect** the outcome recorded, `alice` still silenced by B, and the reviewer page showing the measure as not changed.

### 4. Modify bounds

Suspend `alice` until a date 30 days out from the review queue; appeal as below; as reviewer choose **Modify**. **Expect** a later date and a past date refused, an earlier future date accepted and applied.

### 5. Appeal mode (US3)

1. With `alice` suspended from the review queue and appeals on, sign in as `alice` (with 2FA if configured). **Expect** to land on My appeals in the appeals layout.
2. In the same browser, request `/latest`, `/latest.json`, `/u/bob.json`, `/session/current.json`, `POST /posts.json`, `/notifications.json`. **Expect** redirect to `/appeals` for pages and refusal for data and actions.
3. Use a user API key created before the suspension → refused.
4. In a browser that was signed in as `alice` before the suspension → **expect** no appeal mode until signing in again.
5. Overturn the suspension. **Expect** the next request in `alice`'s browser to be a normal session, with a "Your appeal was successful" notification.
6. Suspend `carol` from the admin user page (no statement, so no case). Sign in as `carol`. **Expect** today's suspension message.

### 6. Notice submitter (US4)

1. Signed out, submit a notice about a post from `reporter@example.com`.
2. As a notice-group member, open the notice message and choose **No action**. **Expect** an outcome email with a case reference and link.
3. Open the link, enter the reference and `reporter@example.com`, then the emailed code. **Expect** the case page as notice submitter showing the reported link, no post content.
4. On the entry form, enter the same reference with `other@example.com`. **Expect** the identical on-screen response and no email in the mail log.
5. Enter a wrong code five times. **Expect** the code to stop working.
6. File the appeal; as a reviewer who did not close the notice, overturn. **Expect** the post in the review queue with a note linking the appeal.

### 7. Representative (US5)

As `alice` on a case, add `rep@example.com`. In another browser, enter the reference and that address, verify, post a message. **Expect** `alice` and the reviewer to see it marked as from a representative. Remove the representative; reload their page → refused.

### 8. Evidence (US6)

File an appeal with an upload, an external link, a link to a public post and a link to a post in a category `alice` cannot see. **Expect** a card for the public post, a bare link for the restricted one (same as for a non-existent post id), and the reviewer seeing captured cards for both. Edit the public post. **Expect** the reviewer's card unchanged. Open the evidence file URL from another account → not delivered.

### 9. Register and export (US7)

1. Signed out, open `/appeals/register`. **Expect** seven columns only; filter by year and outcome.
2. As admin, export the register. **Expect** a CSV with the same rows, an entry in the staff log, and `403` for a moderator.
3. Open the `dsa_appeals` report. **Expect** filed, share overturned and median days by decision type.
4. Turn `dsa_appeals_register_enabled` off → register not available.

### 10. Switching off

Turn `dsa_appeals_enabled` off. **Expect** `/appeals`, case pages, the entry flow, the register and suspended sign-in to stop being available and decision messages to return to the email line. Turn it back on. **Expect** existing cases and grants (still within 30 days) to work again.

## Privacy sweep (SC-007, SC-008, SC-009)

For each party-facing surface (case JSON, My appeals JSON, notifications, every email, the case file), search the raw output for `mod_a`, `mod_b`, the admin's username, `bob` (the flagger), the other party's address and upload paths (`/uploads/`, `upload://`). **Expect** zero matches.
