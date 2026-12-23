# Quickstart: Moderation Appeals Validation

This guide defines the end-to-end validation to run after the feature is implemented. It does not run or create test fixtures by itself. Start from a configured Discourse development environment with PostgreSQL, Redis, Sidekiq, mail delivery capture, and frontend dependencies available.

## Prepare the development environment

1. Enable DSA reporting and configure at least one community rule and a notice group.
2. Enable appeals and retain the default appeals group, category routing, 180-day window, and public register settings. Confirm appeals cannot be enabled while DSA reporting is disabled.
3. Apply the feature migrations and start the Rails and Ember test environments using the normal repository setup.
4. Use test users for an affected member, reporter, representative, eligible reviewer, original decision maker, and administrator. Prepare a post with a DSA notice, a moderation decision, an upload, an internal post link, and an external link.

## Focused automated validation

The implementation follows this checkout's existing layout: member and accountless routes live under `frontend/discourse/app/routes/my-appeals` and `frontend/discourse/app/routes/appeal-access`, reviewer routes live under `frontend/discourse/app/routes/review/appeals`, public routes live under `frontend/discourse/app/routes`, and administrator pages live under `frontend/discourse/admin`. JSON actions that share a browser route use the `.json` format so browser navigation continues to render the Ember page. The no-action appeal-case regression is covered in the existing reviewable model spec. Run that focused regression with:

```bash
bin/rspec spec/models/reviewable_flagged_post_spec.rb
```

Use the end-to-end scenarios below as acceptance coverage for case eligibility, access grants, state transitions, reviewer recusal, evidence limits, notification throttling, privacy allowlists, and outcome application. The dedicated request and frontend acceptance specs can be added when the repository's standard test environment is available.

## End-to-end scenarios

### Affected member files and follows an appeal

1. Make a supported moderation decision with a recorded reason and community rule.
2. Open the member’s appeal notification or My appeals page.
3. Verify the unique `DSA-<year>-<six-digit sequence>` reference, decision snapshot, rule, deadline, and direct case link.
4. Submit an explanation shorter than 50 characters and confirm it is rejected; submit a valid explanation with 10 evidence items and confirm it succeeds; attempt an eleventh item and confirm it is rejected.
5. As an authorized reviewer, reply and decide the case; confirm the member sees the outcome/reason and that the corresponding moderation effect is visible only after application succeeds.

**Expected**: the member and reviewer see the same party-visible submissions/evidence; unrelated decisions remain separate cases.

### Suspended member appeal mode

1. Suspend a member with an active appealable decision.
2. Sign in through the normal configured authentication method.
3. Open My appeals and the case; attempt to navigate to a normal community route.
4. End the suspension, then repeat with a suspended member who has no remaining eligible/open cases.

**Expected**: appeal pages load while suspended, ordinary pages redirect to My appeals, and appeal mode ends when restriction expires or no eligible/open case remains. Signing out clears appeal mode.

### Reporter and representative email access

1. Request a verification code for a notice email and complete the six-digit flow.
2. Verify that the person joins as a notice submitter and can file an appeal.
3. Join the same case using another verified email and confirm representative role without authorization documents.
4. Revisit the case in the same browser before 30 days, then simulate expiry and verify that a new code is required.
5. Add replies and confirm accountless email updates are throttled to at most one per hour.

**Expected**: case access is limited to the verified party and browser grant; verification responses do not reveal whether unknown emails/references match a case.

### Reviewer routing, recusal, and no-action reversal

1. Create a decision in a category with a moderation team and verify category routing when enabled; disable routing or remove the category team and verify appeals-group fallback.
2. Make the original decision maker part of the receiving team and attempt to assign and decide the case as that person.
3. File and overturn a no-action decision linked to a DSA notice.

**Expected**: the original decision maker cannot decide through either UI or direct request; an eligible reviewer is selected or fallback is used. The no-action report returns to moderation review with the appeal attached. Party-facing reviewer messages use the team name.

### Evidence, timeline, and case file

1. Attach a community post/topic link, external URL, and uploaded file.
2. Edit or remove the original post after evidence capture.
3. Add reviewer assignment changes, relevant review notes, a party reply, and an outcome.
4. Download the case file as a party and as an authorized reviewer.

**Expected**: internal post evidence retains its author/date/category/text snapshot; uploads are accessible only through normal upload authorization; timeline and case file contain the permitted decision history, evidence references, conversation, and outcome.

### Public register and administrator export

1. Complete appealed and unappealed eligible decisions with more than one decision type.
2. Open the public register with year/outcome filters and inspect its raw JSON response.
3. As an administrator, open metrics and request the CSV export.
4. Search public response and CSV contents for usernames, emails, user IDs, content text/URLs, evidence, conversation, and reviewer names.

**Expected**: register and CSV have matching anonymous case-level fields; filters work; metrics report filed count, overturned share, median days to decision, and totals by decision type. No private identity/content fields are present. Public register access returns not-found when disabled.

### Reference allocation and backfill

1. Create decisions concurrently around a year boundary and confirm case references remain unique and sequential within each year.
2. Run the backfill twice against eligible ready statements, including one within and one outside the configured appeal window.

**Expected**: one case is created per eligible statement, repeated backfill creates no duplicates, and only in-window historical decisions can be appealed. Each reference matches the year of its decision date.

## Privacy and authorization spot checks

- Compare party, reviewer, public-register, export, and case-file serializers; verify each exposes only its role’s allowlisted fields.
- Attempt direct case reads, evidence downloads, assignments, and decisions using a non-party, non-reviewer, original decision maker, and expired accountless grant.
- Confirm verification codes, access-grant values, private emails, and original decision-maker identity do not appear in application logs or error responses.
- Simulate a retryable failure during outcome application and verify the case remains visibly pending until the idempotent retry completes.
