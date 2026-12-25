# Validate moderation appeals

Run from the repository root in a disposable Discourse development checkout with the repository Ruby/Bundler, Node/pnpm, PostgreSQL, Redis, browser driver and local mail capture available. The appeals scenarios apply after implementation. Prepare the development and test databases and start the normal development stack.

```sh
bundle install
pnpm install
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/dev
```

Run the existing DSA regression tests and the proposed appeal system and frontend acceptance suites from another terminal.

```sh
bin/rspec spec/requests/dsa_notices_controller_spec.rb spec/services/dsa_statement_of_record/classify_spec.rb spec/system/review_dsa_moderation_spec.rb
bin/rspec spec/system/moderation_appeals_spec.rb
bin/qunit --filter "Moderation appeals"
```

Configure a community rule, appeal mailbox, Article 21 link, appeals fallback group and Marketplace category team. Use separate browsers for an affected member, notice reporter, representative, original moderator, independent category reviewer and admin. Use test clock controls for deadlines and retries. Process queued jobs and inspect captured mail.

1. **Activation and references.** Record two supported decisions for one member, an old decision beyond the window, and a chat moderation message. With reporting on and appeals off, verify the old email instructions. Run the planned backfill twice alongside new statements. Check uniqueness per year and stable references. Enable appeals. The two eligible decisions appear immediately with their original deadlines. The expired decision cannot be filed. Chat retains email instructions.
2. **Suspended member.** Follow the decision email and repeat login using password, social login, passkey and email code. Check the normal session expiry and restricted navigation. Visit an unrelated page, JSON endpoint, notification feed, channel and upload. Verify redirection or denial. From My appeals file against just one decision at the exact deadline with a quote, screenshot and forum link. Repeat at deadline plus one second on an unfiled case. Try 49/50 and 20,000/20,001 characters, ten/eleven items, and simultaneous filing in two sessions. Check draft recovery, one case and the untouched second decision.
3. **Evidence and ongoing access.** Submit a permitted topic link, relative post link, private-category link and external URL in replies. Edit/delete the source post. Compare the original author, date, category and text in each authorized view. The private link shows an unavailable card for everyone. Reply after deadline. Check a different case cannot load the draft, file, media or its thumbnail. Check logout, loss of the last qualifying window, ordinary suspension expiry and successful reversal separately.
4. **Notice and delegation.** Use the notice form with an accountless address, close its staff conversation with No action, and follow the outcome email. Verify the address, read the reported decision, file, and download HTML. At exactly 30 days require a fresh code for both thread and download. Use a public reference and unrelated verified address alone, then try the party's forwarded private invitation with that address. Only the latter admits a representative. Verify the member sees the same submission. Repeat with a deleted member's invitation and original verified address.
5. **Review and apply.** Pick up a Marketplace flag-derived account case. Original actor, including an original admin, cannot pick up or decide. Remove eligible reviewers to exercise fallback and the admin assignment warning. Confirm each row and permitted outcome of the [remedy contract](contracts/appeals.md) once. Repeat confirmation and application concurrently. Check distinct recorded/applied states, exactly one effect, appropriate expiry scheduling, unchanged independent later measures, audit entries and team-attributed delivery to all parties. Force a transient application failure, advance the test clock and verify successful retry. Force a persistent failure and verify visible exhaustion after 24 hours. Reversing deletion sends one invitation. Reversing no action returns the reported content to staff review.
6. **Disclosure and delivery.** Compare party pages, private file (including a reviewer download), HTML source, JSON, notification payloads, email sender and preview cards with the staff timeline. Reviewers can see flaggers, scores, notes, actor and assignments. Scan every party-facing output for the original actor/reviewer's identifiers and staff-only entries. Burst replies across an hour boundary and confirm at most one accountless digest per rolling hour. Check case links and language fallback.
7. **Transparency.** Seed at least two decision years with appealed, unappealed, open, modified and overturned examples. Compare every register row against the admin CSV for each year/outcome filter and blank field. Check dashboard counts and medians against fixture timestamps. Disable the public register and verify admin export still works and ordinary members cannot export. Disable appeals and confirm email fallback and register closure.
8. **Partner acceptance.** Walk through the four participant/reviewer journeys without support. For the beta cohort measure median filing-to-decision duration and fraction decided within 14 days. Use filings old enough to have had 14 days of follow-up, including still-open overdue cases in the denominator. Compare mailbox appeal counts over equal pre/post intervals on the same sites; report the baseline, follow-up and percent reduction (undefined for zero baseline). Compare results to SC-001–006 in [the specification](spec.md) before GA.

## Local validation on 23 December 2026

The final system and remedy run passed 21 examples, including mobile-width filing and validation, party attribution, simultaneous application and the existing DSA moderation flows. The backend regression run passed 683 examples covering authentication, moderation, appeals, concurrent filing and backfill, and retry reconciliation. Chrome passed all five moderation appeals QUnit tests. The production frontend build, TypeScript checks and implementation lint passed. A 501-decision fixture produced identical ordered references in all 11 register pages and the streamed CSV, across its 500-row batch boundary.

A synthetic PostgreSQL dataset contained 20,000 decisions and 2,000 appeals. EXPLAIN ANALYZE returned 0.088 ms for the filtered register lookup, 0.039 ms for the review queue, 0.016 ms for the unallocated-reference scan and 0.044 ms for the due-application scan. These measurements describe one local run.

The 8 February 2027 beta and 6 April 2027 GA partner checkpoints are pending. No partner mailbox baseline, mature filing cohort or observed partner journey was available on 23 December 2026.
