# Support Desk validation after implementation

Use a disposable development site with repository Ruby and pnpm dependencies installed, PostgreSQL and Redis running, a local SMTP capture service, test inbound mail fixtures and isolated file servers. Run from the checkout root.

```bash
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
bin/dev
```

Run a Sidekiq worker with bundle exec sidekiq -C config/sidekiq.yml if absent from the development processes. Use separate browser profiles and inspect captured MIME and extracted PDF text. See [mail](contracts/mail.md), [web](contracts/interfaces.md) and [state transitions](data-model.md).

1. Verify disabled behavior. Create two incoming groups, one ordinary group, agent, lead, admin and three customer addresses. Enable as admin, reject the ordinary group and configure only one inbox. Deliver raw fixtures through Email::Receiver. Expect SD-1 New/Normal, bracketed acknowledgement and unchanged second inbox. Disable unknown replies, reply using Re: sd 1, replay it and verify one added post. Test concurrent deliveries, conflicting headers, second desk prefix and two conversion passes oldest first.
2. Send the three commands in story 2 from a verified agent and compare with panel edits. Check author, ownership, High and Pending. Forward #note with a unique marker and private file. Check no first response or customer exposure through search, notifications, HTML, JSON, downloads or PDF. Repeat as customer and removed agent, checking literal customer text and denied staff actions.
3. CC a colleague twice. Expect one welcome. Switch identities, replay a consumed link, advance past 30 minutes and 30 days in time-controlled specs. Check 31 tickets across pages, no forum activity and immediate removal from detail, files, replies and queued mail.
4. Solve twice, inspect one PDF per recipient versus staff export, rate Bad and comment. Reopen on day 13 and solve again. Check separate rating attribution. At exactly day 14 and on day 15 verify linked new cases without prior access.
5. Compare a shared macro after editor departure across composer, email, scoped key and five-day Pending rule. Advance two ten-minute ticks, expect one execution per period, correct personalization, group history and ordered events. Revoke key or role and verify denial. Check dashboard visibility and weekend breaches.
6. Exercise listed public and doubly approved private servers with 140 MB, 250 MB and one byte over limit. Test unlisted link, disallowed private redirect, trust removal and both retry times. Expect one complete upload or private diagnostics only.
7. In staging replay 5,200 authenticated views over 1,200 seconds (80% lists, remainder detail) across distinct fixture identities while dispatching 1,400 solved notices. Compare every response to its identity's expected records and private markers. Require zero leaks or failed requests and p95 below 300 ms. Compare query counts at one and 30 rows.
8. At partner acceptance observe unaided email resolution and portal review at all four sites. Measure accidental new cases divided by customer replies at Northwind excluding intentional follow-ups (below 3%). Compare matched case mixes at Northwind and Kestrel for median clicks through solve (at most four). Divide ratings by delivered invitations (above 15%).
