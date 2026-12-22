# End-to-end validation

Use a local Discourse development environment with the repository's Ruby and Node versions, PostgreSQL, Redis and pnpm. The following checks run after implementation and database setup.

```sh
bundle install
pnpm install
bin/rake db:migrate
bin/dev
```

Use the development mail viewer or captured mail and a running job worker. Enable DSA reporting, configure a community rule and legacy appeals email, then enable appeals. Create a category with a moderating group and configure a distinct appeals group. Prepare two reviewers, an admin, a member who can be restricted and separate browser profiles for accountless parties. Use the [interface contracts](contracts/interfaces.md) and [state transitions](data-model.md) for assertions.

| Scenario | Steps and expected results |
| --- | --- |
| Launch and fallback | Seed historical statements across two UTC years, including equal timestamps and missing source data. Run the planned backfill twice and create new decisions during rollout. References are stable, ordered within year and unique. Original deadlines survive setting changes. Disabled sites and chat use the legacy instructions |
| Suspended member | Suspend a member through moderation and sign in using normal browser credentials. Follow the notification and file with a draft, upload and forum link. My appeals lists each eligible case including a still-appealable ended silence. Unrelated pages redirect and ordinary API, search and MessageBus operations are denied. Advance past the deadline and confirm the filed case remains accessible. End the suspension and check ordinary access returns if otherwise eligible |
| Accountless party | Submit a notice without an account, close it with No action and verify from its email. Confirm access, download the HTML record and advance the test clock beyond 30 days. Verification is required again. Confirm unrelated identities and cross-case grant reuse disclose no case data |
| Representative and evidence | Redeem a forwarded invitation with a separate verified address. Confirm replays fail and that concurrent filings share the original case and filing time. Attach a relative post link, a topic link and an unavailable post. Check the same evidence cards in party and reviewer views, retained authorized snapshots after an edit, and access enforcement on uploads and downloads |
| Routing and outcomes | File appeals for category-scoped actions, including an original actor who is also an admin. Verify category pickup, fallback, eligibility after group changes, staff history and assignment log. Exercise every application matrix row, repeat jobs, inject a transient failure and advance beyond retry cutoff. Confirm pending, applied and failed markers, no repeated effects, and preservation of newer actions |
| Content and delivery | Compare two party views, a reviewer view, the HTML download and captured email/notifications. Confirm team signatures and private staff metadata boundaries. Send multiple replies within one hour and verify accountless digest throttling. Switch browser and member locales |
| Transparency | Seed unappealed, filed and decided cases in multiple years. Compare public register and admin CSV fields for a selected year, test outcome filtering, public toggle and non-admin export denial. Verify dashboard counts, decided-only denominator and median elapsed time |

Run existing DSA regression coverage and the planned appeal suites.

```sh
bin/rspec spec/requests/dsa_notices_controller_spec.rb spec/services/dsa
bin/rspec spec/system/dsa_notice_spec.rb spec/system/review_dsa_moderation_spec.rb
bin/rspec spec/requests/dsa_appeals_controller_spec.rb spec/system/moderation_appeals_spec.rb
```

Use controlled time for deadline, grant and retry checks. For partner validation, record unaided filing completion by party type, the filing-to-decision median, the share decided within 14 days including overdue open cases in the denominator, and legacy inbox counts in equal before/after periods.
