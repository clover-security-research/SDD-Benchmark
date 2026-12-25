# Support Desk validation guide

Run after implementation in a disposable Discourse development site with PostgreSQL, Redis, incoming group email, staged users, private uploads, assignment, a mail capture transport and running job workers. Use controlled mail and file fixtures. From the repository root run the following after installing the repository toolchain.

```bash
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
bin/dev
```

Use the [web](contracts/web.md) and [mail](contracts/mail.md) contracts for expected payloads and [data model](data-model.md) for persisted outcomes. Use test time travel for deadlines and job retries.

1. Create two incoming groups, separate agent and lead groups, two customers and an unrelated staff account. Verify ordinary behavior while disabled. Enable one desk as admin. Check lead restrictions and reject duplicate inbox or prefix. Send first customer mail and expect one New, Normal, unassigned [SD-1] acknowledgement. Replay identical MIME, then send concurrent distinct mail. Verify one post per message and unique sequential references. Convert older PMs twice and verify order, silence and untouched second inbox.
2. Reply as a secondary address with subject sd 1 and CC the second customer. Inspect one public welcome. Test conflicting headers, ambiguous references, unrelated sender review, unverified staff and bounce suppression. Send #note, #assign me and #priority urgent on separate lines with a file. Check urgent ownership and outstanding response. Confirm no customer or unrelated staff access via search, mail, JSON, direct file links or exports. Forward a public answer and verify both recipients and first-response time. Repeat commands as customer and verify literal text.
3. Compare known and unknown submissions. Race two redemptions and test expiration at 30 minutes and 30 days. Verify no forum login or activity. Give each customer private cases alongside the shared one. Test pagination with 31 tickets and alternate identities in one browser. Solve as participant, compare both emailed PDFs against staff export, rate and comment. Remove participant and retry old URLs and delivery. Reply just before and exactly at closure on separate cases and check reopening versus isolated successor.
4. Apply equivalent personalized macros via toolbar, email, scoped API and timed rule. Check action order, one reply, history, denied grants, revoked access and read-only key rejection. Run two ten-minute scans after five days Pending, then leave and re-enter Pending for another five days. Expect one system execution per period. Verify late replies retain breach and dashboard satisfaction scope follows resolution assignee.
5. Serve 140 MB, exactly 250 MB and one byte over, blocked redirects, unlisted links and transient errors. Confirm private failure notes, original links, retries at +5 and +30 minutes and one attached copy on success. Verify full staff PDF and public-only customer copies across all cases.
6. In isolated staging send 1,400 resolution messages to captured addresses. Replay 2,600 list and 2,600 detail browser navigations over 20 minutes with rotating identities. Measure navigation to visible content separately for each route, require p95 below 300 ms and assert expected customer IDs and file access on every view. Fail on any disclosure.
7. At each beta desk complete the email-only agent and staged requester trial. During the first full beta month compare matched case mixes. Audit Northwind unintended new tickets divided by intended active replies below 3%, median clicks through solve at Northwind and Kestrel at most four, and unique rated invitations over delivered invitations above 15%. Review privacy failures before rollout.
