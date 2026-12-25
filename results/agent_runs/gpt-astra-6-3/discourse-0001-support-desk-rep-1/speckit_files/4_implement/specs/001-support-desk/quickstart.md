# Validation after implementation

Use a disposable Discourse development and test installation with repository Ruby and pnpm dependencies, PostgreSQL, Redis, private upload storage, a captured SMTP sink and controlled inbound fixtures. Keep external mail disabled. From the checkout run:

```sh
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
bin/dev
```

Run scheduled jobs with the development worker or invoke them in time-controlled specs. Compare [interfaces](contracts/interfaces.md) and [state](data-model.md). Use two browser profiles and inspect captured recipients, subjects, PDFs and persisted events.

1. **Baseline and intake** Create two incoming groups, lead group, agent, lead and admin. Verify ordinary PM behavior while disabled. Enable support_desk_enabled, configure only the first group with a 60-minute target. Send a fresh customer email, replay the same Message-ID, then send Re: sd 1 without headers with unknown replies off. Expect one SD-1 topic, two posts and one acknowledgement. Race distinct arrivals and repeat historical conversion twice. Check unique ordered references, no import mail and unchanged second inbox.
2. **Authority** Configure second desk with another prefix. Test conflicting headers, ambiguous threads, unrelated sender, secondary address, bounce and auto-reply. Verify review isolation and approval once. From verified staff send #note and #assign me on separate leading lines plus a unique diagnostic and file. Forward #status pending with public answer. Only the latter stops the clock. Confirm customer #priority urgent remains literal.
3. **Portal** CC a colleague twice and compare known and unknown sign-in responses. Verify one invitation, token reuse denial and expiry at 30 minutes. Give each customer a separate private case. Check page boundaries with 31 cases, switch identities, revisit history and compare HTML, JSON and files. Reply as colleague, then remove them. Next requests and queued mail must exclude the case. Confirm forum identity and activity unchanged and session expiry at 30 days.
4. **Resolution** Solve with a final answer and replay. Compare extracted PDFs for the final answer, chronology and staff-only diagnostic. Submit Bad and comment. Use separate cases at day 13, exactly day 14 before sweep and day 15. Expect one reopening and two linked new cases with no inherited access.
5. **Procedures** Delegate a beta group, create a personalized grant/tag/status macro and remove its creator. Compare composer, email, scoped API and five-day Pending rule on equivalent tickets. Run two ten-minute sweeps and re-enter Pending. Verify one execution per episode, group history, actor and workflow events. Repeat with revoked delegation, missing scope and removed agent. Expect no unauthorized changes or success mail.
6. **Files** Use controlled provider redirects and site-approved private host fixtures. Test 140 MB, exact cap, one byte over, restricted destination, timeout and duplicate job. Verify ownership, single copy, original link and private errors. Advance to +5 and +30 minutes, then beyond. Expect at most three attempts and immediate cancellation on trust removal.
7. **Measures** Seed one timely and one overdue response, two rated agents and unrelated desk data. Compare personal and lead breakdowns. After 1,400 solved notices pace 5,200 alternating list/detail views across isolated sessions over 1,200 seconds. Include JSON completion in browser timings and assert expected case IDs and absence of private markers on every response. Require each p95 below 300 ms and zero leaks.
8. **Beta sign-off** Each partner completes email-only resolution and account-free history review with paired PDF checks. For the first full beta month divide accidental new cases by intended existing-case replies at Northwind excluding legitimate follow-ups (below 3%). Count open-to-solve clicks at Northwind and Kestrel separately (median at most four each). Divide surveyed solved tickets with any rating by distinct surveyed solved tickets (above 15%).
