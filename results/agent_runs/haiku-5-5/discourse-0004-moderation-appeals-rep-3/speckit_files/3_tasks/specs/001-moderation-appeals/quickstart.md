# Quickstart: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Plan**: [plan.md](./plan.md) | **Contracts**: [http-api.md](./contracts/http-api.md), [messages-and-logs.md](./contracts/messages-and-logs.md)

Use this guide to check that the feature works end to end. It does not repeat the design; see the
linked documents for the rules being tested.

## Prerequisites

- A local Discourse development environment (Ruby per `Gemfile`, PostgreSQL, Redis, pnpm 12). Follow the
  repository's setup guide.
- A test site with at least one moderator and one admin.
- A test member account, a second member to act as a reviewer who did not take the decision, and a test
  email inbox for accountless parties.
- Site settings: `dsa_reporting_enabled` on, `dsa_community_rules` set to at least one rule, `dsa_appeals_enabled` on.

## Setup

```bash
# From the repository root
bin/rails db:migrate                    # pre- and post-deploy migrations
bin/rails db:migrate SKIP_POST_DEPLOYMENT_MIGRATIONS=1   # only if you want to verify the pre-deploy step alone
```

Enable the feature for the local site via the admin site settings page (`dsa_reporting_enabled`, then
`dsa_appeals_enabled`), or in a Rails console. Both are admin settings in the experimental area.

## Automated checks

```bash
bin/rspec spec/services/dsa spec/services/dsa_appeals spec/models/dsa_appeal*    # domain logic
bin/rspec spec/requests/dsa_appeals_controller_spec.rb spec/requests/my_appeals_controller_spec.rb
bin/rspec spec/requests/dsa_notices_controller_spec.rb   # regression: notice flow unchanged
bin/rspec spec/models/reviewable_dsa_appeal_spec.rb
bin/rspec spec/system/dsa_appeal_mode_spec.rb            # appeal-mode sign-in and redirects
bin/qunit frontend/discourse/tests/integration/components/dsa-appeals          # components
bin/lint --fix --recent                                  # once implementation is complete
```

The spec file names are the intended locations; the implementation tasks confirm them.

## Scenario 1: Every decision carries a reference and an appeal link (User Story 1)

1. As a moderator, flag a post and hide it.
2. Open the notification or email sent to the author.
3. **Expect**: `DSA-<year>-<6 digits>` appears; an "Appeal this decision" link points to `/appeals/<reference>`; no appeal email address appears.
4. Repeat for suspend, silence, and delete. **Expect**: each reference is different and consecutive within the year.
5. Turn `dsa_appeals_enabled` off, repeat step 1. **Expect**: the message is unchanged, including the appeal email line when one is set.

## Scenario 2: Suspended member appeals (User Story 2)

1. Suspend the test member after a flagged post.
2. Sign in with the member's password.
3. **Expect**: the member lands on `/my/appeals`, not the suspended error. The list shows the decision with its reference.
4. Open the case, file an explanation of at least 50 characters with two evidence items (one forum link, one external link).
5. Try a 49-character explanation. **Expect**: refused with the minimum length message.
6. Open any other page. **Expect**: redirected to `/my/appeals`; the header, sidebar and navigation are replaced by the appeals layout.
7. Sign out and sign in again. **Expect**: appeal mode applies only while an appealable decision remains.

## Scenario 3: Reviewer decides and the outcome applies (User Story 3)

1. As a reviewer who did not take the decision, open the **Appeals** tab in the review queue.
2. Open the hidden-post case. **Expect**: the Decision panel, the thread, the evidence cards and the timeline are all visible on one page.
3. Choose **Overturn** with a reason. **Expect**: the post is visible again; the member and any accountless parties are notified with the reason; the case shows "Outcome applied".
4. For a suspension case, choose **Modify** with an earlier end date. **Expect**: the suspension ends on that date, and the expiry is rescheduled (the old job does nothing).
5. Try **Modify** with a date in the past. **Expect**: refused; the message says to use Overturn.
6. Open the case as the reviewer who took the original decision. **Expect**: no decision action is offered; the case is routed elsewhere.
7. Open a case as the reporter. **Expect**: no decision action.
8. Decide a case from two browsers at once. **Expect**: the first decision stands; the second sees "already decided".

## Scenario 4: Notice submitter contests "no action" (User Story 4)

1. Submit a notice without signing in. (**Requires R4 to be resolved**; see research.)
2. Close it with **No action** as a reviewer.
3. Open the link from the outcome email in a private window. Enter the reference, verify the email with the code.
4. **Expect**: you join as a notice submitter; you can file an appeal.
5. Return within 30 days in the same browser. **Expect**: no second verification.
6. Advance the clock beyond 30 days (or clear the cookie and wait for the grant to expire in a test). **Expect**: verification is required again.
7. Overturn the "no action" case. **Expect**: the reported content returns to the review queue with the appeal attached.

## Scenario 5: Representative joins (User Story 5)

1. From a second account with a verified email, go to `/appeals`, enter the reference, verify the email.
2. **Expect**: you join as a representative. Post in the thread.
3. As the member, open the same case. **Expect**: the representative's post is in the same thread.
4. Enter a reference that does not exist. **Expect**: the same neutral "not found" response as in step 1 of scenario 1 would give for an unknown case.

## Scenario 6: Public register and export (User Story 6)

1. Signed out, open the register. **Expect**: one row per case; no usernames or content.
2. Filter by year and outcome. **Expect**: only matching rows.
3. As an admin, export the CSV and open the dashboard. **Expect**: totals in the CSV and the dashboard match the register.
4. Turn `dsa_appeals_register_enabled` off. **Expect**: the register returns not-found; the CSV still downloads.

## Scenario 7: Migration and backfill

1. On a copy of a site with existing statements of reasons, run the migrations.
2. **Expect**: every appealable statement (ready, with an appealable type) has a unique `reference` and an
   `appeal_window_ends_at` based on its decision date; non-appealable statements have no reference.
3. **Expect**: `performed_by_id` is set where a reviewable history exists, and null otherwise.
4. Enable appeals. **Expect**: recent decisions are appealable at once.

## Troubleshooting

- **Party cannot open a case**: check the access cookie path (`/dsa/appeals`) and its 30-day expiry.
- **Outcome not applied**: check the `dsa_appeal_outcome_applied` staff log entry and `outcome_first_failed_at`. The job retries for 24 hours.
- **Email not received by an accountless party**: the throttle is one email per case per hour; a reply inside that hour is sent in the next scheduled email.
