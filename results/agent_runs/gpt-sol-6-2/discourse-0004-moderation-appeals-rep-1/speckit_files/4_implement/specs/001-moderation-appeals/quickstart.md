# Validation guide — Moderation appeals

Run these checks after implementation in a local Discourse development checkout. Use Ruby 4.0.x, Bundler, the pinned pnpm version, PostgreSQL and Redis. Use a test mail catcher and enable the job runner for browser validation. Use disposable users and records.

## Prepare the site

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
bin/rails server
```

The post-deploy migration allocates existing references before enabling live allocation. Run `bin/rake dsa:appeal_references` to check for years approaching the six-digit sequence limit.

Enable DSA reporting and built-in appeals in site settings. Leave the filing window at its default and enable the register. Configure an appeals group and a moderated category. Create a member, two independent reviewers, an admin and a reviewer who makes the original decision. Use separate browser profiles for staff, the member, a notice submitter and a representative. Configure an Article 21 link and appeal email.

After the planned specs exist, run the focused suites, then repository lint on changed source files.

```sh
bin/rspec spec/requests/appeals_controller_spec.rb spec/system/moderation_appeals_spec.rb
bin/qunit --filter "Appeals"
```

## Exercise the feature

| Scenario | Steps and expected result |
| --- | --- |
| Historical references and launch boundary | Migrate with historical statements across UTC years, including equal timestamps. Verify stable increasing references within each year and that those historical decisions only receive references. Issue fresh decisions with appeals on and verify eligibility and message links. Turn appeals off and verify new decisions use the configured fallback instructions. |
| Suspended member | Suspend the member from a flagged post. Use each configured normal sign-in method and confirm redirection to My appeals. Visit authorized cases and exercise drafts, uploads, previews and replies. Request ordinary HTML, JSON and state-changing routes directly and verify the restricted boundary. Age the filing deadline past an open case and confirm access persists. Resolve the final case after the deadline while suspension persists and verify ordinary suspended behavior. Separately confirm an expired restriction remains appealable before its recorded deadline. |
| Filing boundaries | Test 49, 50, 20,000 and 20,001 characters and ten versus eleven evidence items. Send two valid filing requests concurrently. Expect one case and shared conversation. Use a frozen test clock immediately before and at the deadline. |
| Accountless and representatives | Close several notices tied to one post with No action. Open the outcome email, verify a matching address, then file and reply. Forward an invitation to another browser and verify a different address. Try the public reference with an unrelated email and verify there is no access. Advance the test clock 30 days and confirm fresh verification is required. Check that party addresses remain private and reply digests respect hourly limits. |
| Review and privacy | Check category routing, fallback and reassignment. Have the original moderator try to decide with admin rights. Confirm an independent assignee can decide. Compare staff detail, party detail, downloads and messages. Test private/missing forum links, authorized snapshots after edits or ordinary removal, and suppression after confidentiality changes, including for newly joined parties. Check upload authorization with site-wide secure uploads disabled. |
| Apply and retry | Exercise Uphold and every supported matrix cell in the [interface contract](contracts/interfaces.md). Insert later independent actions and verify they survive. Force a recoverable job failure and confirm retry produces one effect, one application event and one decision notification per recipient. Force a persistent failure and check terminal status after 24 hours. |
| Reporting | Compare public and admin CSV rows across year/outcome filters and multiple pages. Seed names and private links in rule text and check they stay out of the projection. Verify non-admin export denial, register toggle behavior and dashboard calculations against known data. |

## Release validation

Start hosted design-partner beta on 8 February 2027 and review results in weekly calls. Track median filing-to-decision below five days and at least 90% within 14 days. Compare configured appeal email volumes at the same sites during the two full months before and after enablement, targeting an 80% reduction. Test unassisted filing across member, notice submitter and representative roles, targeting 90% completion. Treat these as partner measurements. Require the matrix and privacy acceptance cases to pass before GA on 6 April 2027, and verify the enablement notice on a site with configured appeal email.

### Hosted release measurements

| Milestone | Measurement | Target | Result |
| --- | --- | --- | --- |
| February beta and weekly partner reviews | Median filing-to-decision and share decided within 14 days | Under 5 days and at least 90% | Pending partner data |
| April GA | Change in appeal email volume across the two full months before and after enablement | At least 80% lower | Pending partner data |
| April GA | Unassisted filing by members, notice submitters and representatives | At least 90% complete | Pending partner data |
| April GA | Outcome matrix, privacy acceptance and admin enablement notice | All checks pass | Pending release validation |

Record results by site and observation period. Keep participant identities and individual appeal content out of the release log.

The local query-plan check used 10,000 synthetic decisions and 1,200 appeals in a rolled-back PostgreSQL transaction. The register used the decision year and sequence index, and the staff queue used the status, filing time, and ID index. CSV fetches use the register projection in batches of 50.
