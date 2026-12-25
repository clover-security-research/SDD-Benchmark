# Quickstart: Moderation Appeals validation

**Feature**: `001-moderation-appeals` | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/appeals-http.md](contracts/appeals-http.md), [contracts/public-register-and-export.md](contracts/public-register-and-export.md)

This guide proves the feature works end to end on a local Discourse. It is a run guide. Implementation detail lives in `tasks.md` and the code.

## Prerequisites

- A local Discourse checkout with the development dependencies installed (`bundle` for Ruby, `pnpm` for JavaScript), PostgreSQL and Redis running.
- A staff account (admin), a moderator, a member account, and a category with a category moderation group.
- Mail set to letter-opener or the development mail sink, so verification codes and outcome emails can be read.

## 1. Set up the site

Run these in the Rails console (`bin/rails console`) or in the admin settings page:

1. `dsa_reporting_enabled` = true
2. `dsa_community_rules` = at least one rule (ground and explanation)
3. `dsa_notice_group` = a staff group
4. `dsa_appeals_enabled` = true (requires step 1; the setting is refused otherwise, FR-043)
5. `dsa_appeals_group` = an appeals group with one member
6. `dsa_appeals_category_routing` = true (default)
7. `dsa_appeals_window_days` = 180 (default; a lower value is refused)

Migrate and backfill:

```bash
bin/rake db:migrate
```

The case-reference backfill runs as a post-deploy job (FR-046). Check it has finished before step 2.

## 2. Scenario A: suspended member signs in and appeals (US1)

1. As a moderator, suspend the member for 7 days from a flagged profile. Confirm the decision message contains `DSA-<year>-<six digits>` and an **Appeal this decision** link (FR-003).
2. Sign out. Sign in as the suspended member with the usual method.
   - **Expected**: the member lands on **My appeals**, not the suspended-account error (SC-005). The decision is listed with its case reference and an **Appeal** action.
3. Open the case. Confirm the Decision panel shows decision type, community rule, facts, date, the account and the content as it was when decided (US1-2).
4. Try to open another page (for example `/latest`).
   - **Expected**: redirect to **My appeals** (FR-020). The header, sidebar and navigation are the appeals layout.
5. File an appeal with a 50-character explanation and one forum-link evidence item.
   - **Expected**: `201`. The link is shown as an evidence card with author, date, category and full text (US1-3).
6. Repeat with a 49-character explanation.
   - **Expected**: `422`, with a message stating the minimum length (US1-4).
7. Add 10 evidence items in total, then try an 11th.
   - **Expected**: the 11th is refused (Edge Cases).

## 3. Scenario B: reviewer decides and the outcome applies (US2)

1. As a moderator in the routed category team, open the review queue. The case appears under the **Appeals** tab (FR-022, US4-1).
2. The original decision-maker, if in the routed team, can see the case and cannot decide it (US4-3, FR-030).
3. Choose **Overturn** with a reason.
   - **Expected**: the suspension ends, the member gets a notification titled as a successful appeal, and the case shows **Outcome applied** (US2-1). The change takes effect within one hour (SC-008).
4. Repeat with a silenced member and **Modify** to an earlier end date. The silence ends on the new date (US2-2). Try a later date.
   - **Expected**: refused (US2-3, FR-025).
5. Repeat with a removed post and **Modify**. The post is recovered and hidden again (US2-5).
6. Check the staff action log (`/admin/logs/staff_action_logs`).
   - **Expected**: entries for `appeal decided` and `outcome applied` (FR-047).

## 4. Scenario C: outcome retry and admin alert (US2-8)

1. In a test environment, force `Dsa::Appeal::ApplyOutcome` to raise.
2. Decide an overturn. The job re-enqueues every 5 minutes.
3. Advance time past 24 hours (the test clock in the spec).
   - **Expected**: the case shows "outcome not applied", and admins receive a system message (FR-027).

## 5. Scenario D: no-account notice submitter contests "no action" (US3)

1. Submit a notice without signing in, using the report form (`/dsa/report-illegal-content`).
2. As a moderator, close the notice's reviewable with **No action** (R5).
   - **Expected**: a case is recorded with decision type "no action" and the notice's post as the content concerned (US3-1). The outcome email contains the case reference and an **Appeal** link.
3. Open the link in a private browser window. Enter the reporter's email. Enter the 6-digit code from the email.
   - **Expected**: the reporter joins as a notice submitter (US3-2, FR-010).
4. Return to the case within 30 days in the same browser.
   - **Expected**: no code is asked for again (US3-3, FR-009).
5. Enter a wrong code five times.
   - **Expected**: the code is refused and a new one can be requested (US3-5).
6. Request codes more than 3 times in an hour for the same case and email.
   - **Expected**: `429` with `retry_after`.

## 6. Scenario E: representative joins

1. From a second browser, enter the case reference and a different verified email.
   - **Expected**: the person joins as a representative (US3-4).
2. Post in the thread. Confirm the reporter and the representative see one thread (US3-4).

## 7. Scenario F: routing (US4)

1. File an appeal on a decision taken in a category with a category moderation group.
   - **Expected**: visible in that group's Appeals tab and not in the appeals group's (US4-1).
2. File an appeal on a decision in a category with no category moderation group.
   - **Expected**: routed to the appeals group (US4-2).
3. Remove the only eligible reviewer (or make the original decision-maker the only one).
   - **Expected**: the case goes to the admins (US4-4).
4. Reassign a case as an admin.
   - **Expected**: the reassignment is in the staff action log (US4-5, FR-047).

## 8. Scenario G: register and export (US5)

1. Open `/dsa/appeals/register` in a private window, then `register.json?year=<year>&outcome=overturn`.
   - **Expected**: rows with reference, decision date, type, community rule, appealed, outcome and days to decision. No usernames or content (FR-039).
2. As an admin, open `/admin/dsa/appeals/export.csv?year=<year>&outcome=overturn`.
   - **Expected**: the same rows and count as the register for the same filter (SC-009). The response header `X-Total-Count` matches the register `totals.count`.
3. Open the admin dashboard at `/admin/dsa/appeals`.
   - **Expected**: filed count, percent overturned and median days, by decision type (FR-042).
4. Request the register twice with no change.
   - **Expected**: the second response is served from the anonymous cache (FR-040).

## 9. Scenario H: legacy email and disabled state

1. Set `dsa_appeals_enabled` to false.
   - **Expected**: decision messages are unchanged, including the legacy appeal-email line when `dsa_moderation_appeal_email` is set (FR-003, FR-043).
2. Set `dsa_moderation_appeal_email` and leave appeals disabled.
   - **Expected**: the admin notice suggests enabling appeals (FR-045).

## Automated checks

Commands are for the specs the tasks phase creates. Paths are planned, not yet present.

```bash
bin/rspec spec/models/dsa_appeal_spec.rb
bin/rspec spec/services/dsa/appeal/
bin/rspec spec/requests/dsa_appeals_controller_spec.rb
bin/rspec spec/requests/dsa_appeals_register_spec.rb
bin/rspec spec/models/reviewable_dsa_appeal_spec.rb
bin/qunit frontend/discourse/tests/acceptance/dsa-appeals-test.js
bin/lint --fix --recent
```

The planned specs cover: case-reference uniqueness and ordering (FR-001), the 50 to 20,000 character rule (FR-013), the 10-item evidence cap (FR-014), Modify limits (FR-024, FR-025), decision-maker independence (FR-030), party-timeline identity exclusion (SC-007), register and export parity (SC-009), and anonymous caching (FR-040).

## Expected final state

- All scenarios pass on a fresh database after `bin/rake db:migrate` and the backfill job.
- No party-facing page, notification, email, case file or export includes a moderator, reviewer or flagger identity (SC-007).
