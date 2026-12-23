# Quickstart: Moderation Appeals Validation

This guide is for validating the implementation after the separate implementation step. It does not define implementation code. Run commands from the repository root after the site is set up and database migrations are applied.

## Prerequisites

- Start a local Discourse development site with a moderator, administrator, affected member, and at least one accountless email address available.
- Enable DSA reporting (`dsa_reporting_enabled`) and configure at least one community rule.
- Configure an appeals group (default: moderators). For category-routing coverage, add a category moderation group and enable category-based appeal routing.
- Configure email delivery or use the test mailer to inspect verification codes and case notifications.
- Enable appeals and confirm the configured appeal period is at least 180 days. Confirm the public register is enabled.

## Backend validation

Run the implemented model, service, request, and access-control coverage:

```bash
bin/rspec \
  spec/models/moderation_decision_spec.rb \
  spec/services/appeals/capture_decision_spec.rb \
  spec/services/appeals/file_appeal_spec.rb \
  spec/services/appeals/route_case_spec.rb \
  spec/services/appeals/decide_case_spec.rb \
  spec/services/appeals/apply_outcome_spec.rb \
  spec/services/appeals/capture_evidence_spec.rb \
  spec/services/appeals/verify_case_access_spec.rb \
  spec/services/appeals/register_query_spec.rb \
  spec/requests/my_appeals_controller_spec.rb \
  spec/requests/appeals_controller_spec.rb \
  spec/requests/appeal_access_codes_controller_spec.rb \
  spec/requests/suspended_appeals_access_spec.rb \
  spec/requests/review_appeals_controller_spec.rb \
  spec/requests/appeal_evidence_controller_spec.rb \
  spec/requests/appeal_register_controller_spec.rb
```

Expected coverage includes reference allocation under concurrent capture, legacy enrollment retry, appeal-window checks, case and evidence authorization, code attempt/expiry limits, routing away from the original moderator, allowed outcome/type combinations, idempotent outcome application, and safe public register fields.

## End-to-end scenarios

1. **Member appeal**: Record an explained hidden-post, removed-post, silence, or suspension decision. Confirm it receives a `DSA-<year>-<six-digit number>` reference and an appeal link. Open My appeals as the affected member, submit a 50-character explanation with a forum snapshot, external link, and upload, then reload. Expected: one distinct case for the decision, all evidence visible to the member and reviewer, and a stable snapshot after editing/removing the source post.
2. **Appeal-window boundary**: Use a decision older than the configured window and one inside it. Expected: both cases remain viewable; only the in-window case accepts a new appeal. End the restriction while leaving the window open and confirm filing remains possible.
3. **Suspended experience**: Suspend a member with an eligible decision, authenticate using the usual local or SSO method, then try to visit a non-appeal page directly. Expected: they reach My appeals and remain restricted; signing out, ending the suspension, or expiring the final eligible window ends the exception.
4. **Accountless party and representative**: Resolve a DSA notice with no action, verify its submitter with a six-digit code, and then join a separate case with a different verified email. Expected: the first party is a notice submitter, the second a representative; both see the same shared case conversation. Verify that the browser grant expires after 30 days and requires fresh verification.
5. **Independent reviewer and outcomes**: Route a category case to its moderation group where the original decision-maker is also a member. Assign another eligible reviewer and try each supported outcome with and without a reason. Expected: the original actor cannot decide; each valid result is team-attributed; invalid Modify cases are rejected; supported changes update the post/restriction, while deletion overturn invites re-registration without restoring the account.
6. **Pending application and notifications**: Force an outcome application failure and then allow retry. Expected: the case is visibly pending, responsible staff are alerted, and successful retry applies once. Member parties receive notifications; accountless parties get email, with replies coalesced to at most one digest per hour.
7. **Transparency and export**: Add appealed, unappealed, and decided entries across years. Filter the public register by year and outcome, then export as administrator. Expected: the CSV contains the same fields and filtered rows as the register; no username, email, content, or case messages are present.
8. **Feature gates**: Disable appeals, then disable DSA reporting. Expected: appeal routes and register are unavailable; when reporting remains enabled but appeals are off, legacy email appeal instructions continue to be shown.

## Frontend validation

Run the QUnit acceptance suites for My appeals, suspended access, accountless verification, the reviewer queue, evidence, and the public register:

```bash
bin/qunit \
  frontend/discourse/tests/acceptance/appeals-test.js \
  frontend/discourse/tests/acceptance/suspended-appeals-test.js \
  frontend/discourse/tests/acceptance/appeal-accountless-access-test.js \
  frontend/discourse/tests/acceptance/review-appeals-test.js \
  frontend/discourse/tests/acceptance/appeal-evidence-test.js \
  frontend/discourse/tests/acceptance/appeal-register-test.js
```

The frontend production build and changed-file lint checks are:

```bash
pnpm --silent --dir=frontend/discourse build
pnpm exec eslint frontend/discourse/app/components/appeal*.gjs frontend/discourse/app/components/review-appeal*.gjs
pnpm exec stylelint app/assets/stylesheets/common/components/appeals.scss
```

## Contract references

- Endpoint shapes, status codes, and authorization: [contracts/appeals-api.md](contracts/appeals-api.md)
- Record fields and lifecycle: [data-model.md](data-model.md)
