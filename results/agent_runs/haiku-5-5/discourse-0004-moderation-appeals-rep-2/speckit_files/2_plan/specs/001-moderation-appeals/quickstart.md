# Quickstart: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [http-api.md](./contracts/http-api.md), [settings-and-audit.md](./contracts/settings-and-audit.md)

This guide proves the feature works end to end on a development site. It names the checks and the expected outcome. It does not repeat implementation detail; see the data model and contracts for that.

## Prerequisites

- A local Discourse development environment with PostgreSQL and Redis running, as in [docs/developer-guides](../../../docs/developer-guides/docs/).
- Dependencies installed: `bundle install` and `pnpm install` in `frontend/`.
- Database migrated: `bin/rake db:migrate`.
- Test accounts: an admin, a moderator, two members (one to be suspended, one to act as the representative), and an email address you can read for verification codes (mail is caught by the development mailer).
- Sign in as admin for the setup steps.

## Setup

```bash
# Turn on reporting and appeals (development only)
bin/rails runner '
  SiteSetting.dsa_community_rules = [{ ground: "Harassment", explanation: "Targeted abuse" }].to_json
  SiteSetting.dsa_reporting_enabled = true
  SiteSetting.dsa_moderation_appeal_email = "appeals@example.com"
  SiteSetting.dsa_appeals_enabled = true
'
```

Expected: no validation error. Setting `dsa_appeals_enabled` without `dsa_reporting_enabled` must fail with a validation error (FR-043).

## Scenario 1: Decision message carries a reference and an appeal link (User Story 1)

1. As a moderator, hide a post by a member through the review queue.
2. Open the member's inbox.

**Expected**: the message contains a reference in the form `DSA-<year>-<six digits>`, the last day to appeal (180 days from today), and an **Appeal this decision** link. It does not contain the mailbox line (FR-003, SC-003).

Check the reference format and uniqueness:

```bash
bin/rails runner 'p DsaStatementOfRecord.where.not(case_reference: nil).pluck(:case_reference).sort.last(3)'
```

**Expected**: references are unique and numbered in order within the year.

## Scenario 2: File an appeal as a signed-in member (User Story 1)

1. Sign in as the member and open **My appeals**.
2. Open the case for the decision from Scenario 1 and submit an explanation of at least 50 characters.
3. Repeat with an explanation of 49 characters.

**Expected**: the 49-character submission is refused with the minimum length in the message and nothing is filed. The 50-character submission creates the case, which appears in My appeals as under review, and the routed reviewers are notified (FR-015).

## Scenario 3: Suspended member appeals from sign-in (User Story 2)

1. As a moderator, suspend the member for a decision (with appeals enabled).
2. Sign in with a password.

**Expected**: sign-in succeeds and the member lands on My appeals, not the suspension error (FR-021). Visiting the home page redirects back to My appeals (FR-023). Posting to a topic is refused by the normal guardian.

3. Repeat for a suspended member with no appealable decision.

**Expected**: the existing suspension message is shown (FR-025).

## Scenario 4: Reviewer decides and the outcome is applied (User Story 3)

1. As a reviewer on the routed team (not the moderator who took the decision), open the case from the **Appeals** tab.
2. Choose **Overturn** and enter a reason.

**Expected**: the hidden post is visible again, all parties are notified with the reason, and the case shows "Outcome applied" (FR-029, FR-030, FR-033). The staff log shows `appeal_decided` and `appeal_outcome_applied`.

3. Check the decision-maker restriction: sign in as the moderator who took the original decision and open the same case.

**Expected**: no decision actions are offered, and the server refuses a direct request (FR-028).

4. Check a Modify on a suspension: suspend a test member for 30 days, file an appeal, and Modify with an end date 7 days from now.

**Expected**: the suspension ends on the new date, not the original one (FR-030). Ensure the expiry job does not lift the suspension early (open item O3).

## Scenario 5: Notice submitter contests "no action" (User Story 4)

1. Submit a notice without signing in and close it with **No action**.
2. Open the link in the outcome email.
3. Enter the email address, then the 6-digit code.
4. File an appeal.
5. Return within 30 days from the same browser.

**Expected**: the email contains the reference and an **Open your case** link (FR-002). The code is required once, and then the browser keeps access for 30 days (FR-010). A reviewer overturn returns the reported content to the review queue with the appeal attached (FR-030).

**Note**: this scenario depends on open item O1 (how a notice links to its decision). Confirm the link is recorded before running it.

## Scenario 6: Representative joins a case (User Story 5)

1. From a second account with no link to the member, open **Appeals**, enter the case reference (lower-case with spaces is accepted, FR-006).
2. Enter the email and verify it with the code.
3. Join and post.

**Expected**: the join is refused until the email is verified. After verification, the visitor joins as a representative and their post appears in the same thread for the member. The representative's identity is not shown; only the role label appears (FR-034, FR-035).

## Scenario 7: Forum links become evidence cards (User Story 6)

1. File an appeal with a link to a forum post the party can see, plus an external link.
2. Hide the forum post, then open the case as the party.

**Expected**: the forum link shows as a card with author, date, category and text. The card still shows the captured text after the post is hidden (FR-020). The external link shows a preview (FR-018).

3. Add a link to a post in a private category that the party cannot see.

**Expected**: no card is created and no content from that post appears (FR-017).

4. Try to submit an 11th evidence item.

**Expected**: submission is refused and the party is told the limit is 10 (FR-016).

## Scenario 8: Public register, export and file (User Story 7 and 8)

1. Sign out and open `/appeals/register`.

**Expected**: every recorded decision is listed with no usernames and no content (FR-039, SC-009). Filter by year and by outcome.

2. As an admin, download the CSV from the admin dashboard.

**Expected**: the CSV has the same fields as the register (FR-040). The dashboard shows filed count, percentage overturned, and median days by decision type (FR-041).

3. As a party, download the case file.

**Expected**: the file contains the decision details, the case history and the thread, and names teams but no individual moderator, reviewer or reporter (FR-042). A non-party requesting the same file gets the same response as for a reference that does not exist (FR-014).

## Scenario 9: Appeals turned off

1. Turn off `dsa_appeals_enabled`.
2. Trigger a new hide.

**Expected**: the new message reverts to the mailbox instruction (FR-047). Open cases remain accessible and decidable.

## Automated checks

Run the focused test suites, then lint the changed files.

```bash
# Ruby: services, models, request specs, auth changes
bin/rspec spec/services/dsa_appeals spec/models/dsa_appeal_case_spec.rb spec/requests/dsa_appeals_controller_spec.rb spec/requests/session_controller_spec.rb

# System test for the main flows
bin/rspec spec/system/dsa_appeals

# JavaScript: components and acceptance
bin/qunit frontend/discourse/tests/integration/components/dsa-appeal
bin/qunit frontend/discourse/tests/acceptance/dsa-appeals

# Lint the changed files
bin/lint --fix --recent
```

Expected: all pass. Paths are the proposed locations in [plan.md](./plan.md); adjust them to the files actually created.
