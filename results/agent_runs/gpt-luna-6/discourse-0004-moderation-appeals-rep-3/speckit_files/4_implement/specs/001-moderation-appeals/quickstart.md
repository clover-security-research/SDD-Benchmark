# Quickstart: Moderation Appeals Validation

Run this guide against a local Discourse instance after implementation and its planned tests are present. The checks are designed to validate the principal member, representative, reviewer, and transparency flows end to end.

## Prerequisites

- A local Discourse development environment with PostgreSQL, Redis, and the usual test services configured.
- Database migrations applied and background jobs running for email verification, notifications, and appeal backfill.
- A test site with DSA reporting enabled and at least one community rule configured.
- Appeals enabled with an appeals group, a 180-day appeal window, category routing enabled, and the public register enabled.
- Test identities for an affected member, an email-only notice submitter, a representative, two eligible reviewers, and the original decision-maker.
- Test email delivery captured by the development mail adapter.

## Automated validation

Run the focused backend and system coverage added for this feature:

```bash
bin/rspec spec/models/moderation_appeal_spec.rb \
  spec/requests/appeals_controller_spec.rb \
  spec/requests/appeals_register_controller_spec.rb \
  spec/system/moderation_appeals_spec.rb
```

Run the affected frontend acceptance tests after implementation:

```bash
bin/qunit frontend/discourse/tests/acceptance/moderation-appeals-test.js
```

The tests should cover disabled-setting behavior, eligible and ineligible decisions, serial reference allocation, backfill retry, all case authorization modes, evidence snapshots, reviewer independence, outcome application/retry, team-attributed notices, public field allow-listing, and CSV parity.

## Member files and follows an appeal

1. Create a moderation decision with a recorded statement of reasons for a test member while DSA reporting and appeals are enabled.
2. Sign in as the affected member and open **My appeals**.
3. Confirm the case reference, decision type, rule, reason, date, account concerned, decision-time content snapshot, and appeal deadline are shown.
4. File an appeal with a 50-character explanation and attach a file plus a community-content link. Confirm the community evidence snapshot includes author, date, category, and text.
5. Try a 49-character explanation, an 11th evidence item, and a filing after the deadline. Each is rejected without losing existing case access.
6. Reply as an assigned reviewer. Confirm the member sees the reply in the same case conversation.

**Expected**: One appeal case is available from the decision onward, its reference stays stable, and party/reviewer views display the same evidence snapshot.

## Suspended member appeal mode

1. Suspend a member who has an eligible decision within its appeal period.
2. Sign in using the member's usual sign-in method and open **My appeals**.
3. Attempt to navigate to an unrelated site area.
4. Sign out and verify the appeal-only access ends. Repeat after ending the suspension and after expiring the last eligible decision.

**Expected**: The member can use only the appeals experience while suspended; normal site access is not granted.

## Notice submitter and representative access

1. Create a no-action outcome for reported content and confirm it receives a reference.
2. As the original notice submitter, request a code for the notice email, verify it, and open the case.
3. Use a different verified email to join the same case as a representative.
4. Post a message as each party and a reviewer; confirm all authorized participants see the shared thread.
5. Reopen the case in the same browser inside 30 days, then repeat after the grant expires. Attempt an expired or invalid code.

**Expected**: The verified notice email joins as submitter, a different verified email joins as representative without proof of authority, browser access lasts 30 days, and invalid/expired verification does not grant access.

## Independent reviewer decision and application

1. File a case for a category-routed decision where the original decision-maker belongs to that category's moderation group.
2. Confirm assignment uses category moderators when enabled and a category team exists; otherwise verify fallback to the configured appeals group.
3. Confirm the original decision-maker cannot decide the case. If no other eligible reviewer exists, confirm it is routed to the appeals group.
4. Exercise uphold, overturn, and supported modify outcomes for removed posts, hidden posts, suspensions, and silences. Verify unsupported modify outcomes are absent.
5. Force an outcome application failure, then retry it. Check that no party notification claims success before the effect completes.
6. Verify account-deletion overturn records the outcome without restoring the account, and no-action overturn returns the content to review with the appeal attached.

**Expected**: Only an independent reviewer can decide; successful effects match the selected outcome; retry does not duplicate effects; notices name the team and omit individual staff identities.

## Register, export, and case file

1. Create referenced decisions with no appeal, an open appeal, and decided appeals across multiple years and outcomes.
2. Open the public register and filter by year and outcome.
3. Inspect every response field and compare public rows with the staff CSV export.
4. Download a case file as a party and as a reviewer; compare it with each role's visible timeline.
5. Disable the public register and retry the public endpoint.

**Expected**: Public rows include exactly the documented anonymous fields; undecided outcomes and days remain blank; CSV matches the public projection; party exports omit staff identities and internal notes; a disabled register is unavailable.

## Quality gates

Before implementation handoff, run the focused test commands above and `bin/lint --fix` on changed files as required by the repository instructions. This planning step does not run tests or modify application code.
