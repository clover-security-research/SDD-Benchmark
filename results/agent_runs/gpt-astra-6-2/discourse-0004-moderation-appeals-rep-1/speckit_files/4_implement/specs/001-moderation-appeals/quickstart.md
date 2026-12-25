# Validate moderation appeals

Run in a disposable Discourse development checkout after implementation. Use the Ruby version required by Gemfile, pnpm from package.json, PostgreSQL, Redis, a working test browser and a local email inbox. Enable background job processing for mail and remedy checks.

```sh
bundle install
pnpm install
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/rspec spec/requests/dsa_notices_controller_spec.rb spec/requests/dsa_statements_controller_spec.rb spec/lib/dsa/appeal_instructions_spec.rb spec/mailers/dsa_notice_mailer_spec.rb
bin/dev
```

The listed specs cover existing integrations. Run new appeal specs with `bin/rspec <spec-file>` and new QUnit tests with `bin/qunit <test-file>` using their implemented paths. Use time-controlled request/job specs for deadline, expiry, retry and delivery boundaries. Use separate browser profiles for each principal.

1. **Prepare a site.** Enable DSA reporting, configure a community rule and configured fallback email, create a category with a moderation group, two reviewers, an independent admin and an affected member. Create a flagged post in that category and submit two notices about it. Record a second decision for the same member. Verify distinct notice and statement references. Enable built-in appeals as admin. Check default settings and minimum window, denial to nonadmins, and absence of built-in links for disabled or chat decisions.
2. **Check rollout.** Seed older and recent statements, including pending classification and deleted targets, alongside a restriction without a statement. Run the planned backfill twice while recording a new decision. Check unique sequential year allocations, stable references on rerun, eligibility based on original times, missing historical information clearly marked and no invented case. Freeze the clock at the deadline and one second later; filing succeeds only at the inclusive boundary. An already filed case remains open.
3. **Exercise suspended access.** Suspend the member through a flagged-post review and follow the suspension email. Repeat sign-in with password, social login, passkey and email code. Check My appeals lists both decisions. Draft, reload, attach a screenshot and file just one. Try 49, 50, 20,000 and 20,001 characters and 0, 10 and 11 evidence items; invalid filings leave no case fragments. Submit concurrently in two tabs and verify one opening submission. Follow unrelated HTML routes and make ordinary JSON writes; expect redirect/denial and no mutation. Check normal expiry, sign-out, eligibility loss and restoration after suspension.
4. **Exercise notice and delegation.** From the intake PM close a notice with No action. Follow the emailed link, request a code and file as the submitter. Verify every linked submitter can enter. Forward private invitation to a different email; verify its own code and post a reply to the same case. A stranger with only the public reference and their verified email sees no private material. Try a different case, expired code, replay and expired 30-day grant. Reverify and recover the same history. Repeat for a deleted affected member and test browser locale fallback.
5. **Inspect evidence and isolation.** Submit relative and absolute local post URLs, topic URL, formatted text, quotation, external preview and private upload. Edit, hide and delete a captured public post. Parties and reviewers see the original author, date, category and full text. Link an unrelated private post; check the unavailable card, HTML source and notification for metadata. Repeat on a reply. Try direct upload, original/thumbnail, draft and case file URLs in a different party profile and logged out. Check reviewer question notification and at most one accountless reply digest in an hour.
6. **Decide and apply.** Filter Review → Appeals by status, type and age. Verify routing, staff timeline, member's admin links, permitted reassignment and exclusion of the original actor even as admin. Remove independent category reviewers, then fallback reviewers; check group fallback followed by unassigned status when nobody eligible exists. For each row and supported column of the [specification remedy table](spec.md), confirm a reasoned outcome and inspect the actual post, penalty end, registration invitation or review item. Repeat confirmation and worker execution; expect one effect. Attempt unsupported Modify, blank reason, stale assignment and unchecked confirmation. Test an expired and a superseded restriction. Simulate temporary then persistent worker failure, verify recovery on retry and visible failure at 24 hours. Check staff action log and outcome/application distinction.
7. **Compare audience views.** Verify the staff history includes named actors, flaggers, scores and notes. Check the page, member notification, email and downloaded HTML as each party before and after decision. Verify identical shared chronology/thread, team attribution, written reason, Article 21 links on the page and no disclosure of individual staff actors. Confirm outcome delivery to each party and read-only state after decision.
8. **Reconcile reporting.** Seed cases spanning two UTC years and all six decision types, including an unappealed row, an open appeal and upheld, modified and overturned decisions. Compare every page of the register with admin CSV for the same year/outcome; confirm exact columns, blanks and no free text beyond the designated rule field. Compute per-type counts, reversal rates and medians by hand. Disable the register and verify the public endpoint closes while admin CSV and dashboard still work. Check the GA notice with and without configured appeal email. For design-partner trials record completion by all three party roles and collect timing/mailbox measurements described in [the plan](plan.md).

## Rollout measurements

Keep appeals explicitly opt-in. The hosted partner beta gate is **8 February 2027**. The reporting-site GA gate is **6 April 2027**. The GA dashboard suggestion requires reporting enabled, an existing appeal mailbox and built-in appeals still disabled.

| Measure | Cohort and calculation | Evidence to retain |
| --- | --- | --- |
| Mailbox baseline (SC-002) | Count distinct incoming appeals in the 28 days immediately before each site's beta activation. For activation on 8 February UTC, use 11 January through 7 February inclusive. | Site, timezone, exact activation instant, start/end, mailbox count and counting method. |
| Mailbox reduction (SC-002) | Compare the next 28 days with that baseline. Compute 100 × (baseline − post-launch count) / baseline. A zero baseline has no percentage. | Same mailbox and counting method, post-launch count, percentage and whether reduction reached 80%. |
| Timeliness (SC-001) | Select filings at least 14 days old at evaluation time. Count every filing in the denominator. Count a success when the recorded decision is at or before filing + 14 days. Include still-open overdue filings as misses. Separately take the median elapsed filing-to-decision duration among decided filings. | Filing period, evaluation time, total mature filings, day-14 successes, overdue open count, median elapsed days and fraction on time. Targets are under five days and at least 90%. |
| Role trials (SC-003) | Independently complete entry, filing and retrieval with a suspended member, verified reporter and invited representative. | Each role's result and the case reference in a private trial record. |
| Remedies (SC-004) | Exercise all supported cells, duplicate execution and original-actor exclusion. | Expected and observed target state, application status, effect count and reviewer independence. |
| Reconciliation (SC-005) | Compare every register page and the CSV on the same UTC decision cohort. Inspect member, guest, email and downloadable file views. | Row counts, differing rows, unexpected actor identities and site configuration. |

Partner baseline, post-launch mailbox counts and mature production cohorts are pending. The implementation checkout contains no partner mailbox data. Enter measurements for each site as its observation periods close.

## Local implementation verification

- Restored a full custom-format PostgreSQL test backup into a separate database. Dumped and restored a synthetic private evidence row there and compared its four bytes before and after. The retained bytes were identical. Evidence and drafts live in the site database. The maintenance job deletes abandoned staged evidence after 30 days and retains submitted evidence.
- Ran 30 year-counter allocations on six concurrent PostgreSQL clients in the restored database. All 30 returned distinct ordinals. The migration test checks backfill replay and the annual-boundary test checks rollback.
- Checked index eligibility with PostgreSQL EXPLAIN and sequential scans disabled. The routed queue used the group/status/filing-time index, the register used the creation-time index with incremental sorting, and the backfill used the reference index. These checks used a test database and do not measure production throughput.
- Compared two UTC decision years and confirmed a two-decision cohort produced a 50% reversal rate and a median of 1.9375 days. Exercised all supported remedy cells, duplicate processing, a superseded restriction, expiry, transient failure rollback and the 24-hour retry cutoff.

The focused Rails run completed 91 examples with zero failures. The broader moderation, login, mail and model regression run completed 1,929 examples with zero failures and seven pre-existing pending mail examples. The frontend acceptance run passed all six checks. The frontend production build, TypeScript checks and changed-file lint passed. Browser scenarios covered the suspended member following the email link, the reporter verifying their address, the invited representative replying and retrieving the outcome, and the independent reviewer restoring account access.

For a partner's SC-001 measurement, bind `period_start`, `period_end` and `as_of` to UTC instants. Use a half-open filing period. Outcomes recorded after the observation cutoff count as open at that cutoff.

```sql
WITH cohort AS (
  SELECT filed_at, CASE WHEN decided_at <= :as_of THEN decided_at END AS decision
  FROM dsa_appeals
  WHERE filed_at >= :period_start AND filed_at < :period_end
    AND filed_at <= :as_of - interval '14 days'
)
SELECT count(*) AS mature_filings,
       count(*) FILTER (WHERE decision <= filed_at + interval '14 days') AS on_time,
       count(*) FILTER (WHERE decision IS NULL) AS overdue_open,
       percentile_cont(0.5) WITHIN GROUP (
         ORDER BY extract(epoch FROM decision - filed_at) / 86400.0
       ) AS median_decision_days
FROM cohort;
```
