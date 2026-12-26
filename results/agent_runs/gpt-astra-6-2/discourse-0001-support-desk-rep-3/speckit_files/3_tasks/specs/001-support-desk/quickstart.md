# Support Desk validation quickstart

Run these checks after the plugin is implemented on a disposable Discourse development site with PostgreSQL, Redis, Sidekiq, inbound group mail and captured outbound mail. Configure two incoming groups, separate agent/lead groups, an admin, two customers and an uninvolved account. Use distinct browser profiles and mailboxes. Record native inbox behavior before enabling Support Desk.

```sh
bin/rails db:migrate
bin/dev
```

From a second terminal run the planned plugin suites with plugins loaded.

```sh
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
```

1. Enable the plugin as admin and configure only the first desk. Verify both inboxes retain history. As lead select three old conversations in reverse order, convert twice and confirm original chronological numbering, one ticket each. Create simultaneous new requests and confirm distinct references. Repeat ordinary mail in the other group.
2. Send a fresh customer message, then a reply without headers containing only the acknowledgement reference and a colleague in CC. Expect one group PM, one public-history invitation, and both customers on later public mail. Replay the message and check post/invite counts. Try conflicting header/subject, ambiguous references, an unrelated sender, a secondary address, an auto-reply and a bounce against the mail contract.
3. From verified mobile agent mail send leading #note and #assign me lines. Confirm one assigned ticket, a private whisper and an outstanding first-response clock. Send identical customer text, confirm literal lines and unchanged ownership. Answer publicly in the composer and compare author, recipients and clock with an equivalent email answer. Test a forwarded staff reply and unverified sender.
4. Request sign-in for eligible and unrelated addresses and compare HTTP responses. Redeem once, retry the same link, then test expiration at 30 minutes and session expiration at 30 days. Verify signed-out forum and no forum activity credit. Seed 31 tickets and page through HTML and JSON. Alternate customer sessions against the same URLs. Try unrelated tickets, direct files, raw upload URLs and note attachment IDs. Remove the colleague mid-session, repeat reads and mutations, then verify no further mail.
5. Solve from the portal. Check every current recipient's PDF filename, authors, timestamps, attachment links and absence of a known whisper marker. Compare staff export, submit Good/Bad and a comment, and verify attribution with reassignment after solve. Repeat solve delivery, reopen at the inclusive 14-day boundary and reply after the window. Change closure interval and test that reopen timing still uses solve time.
6. Apply a shared macro with personalized reply, tag and authorized group grant from composer, mobile mail, scoped API and a Pending-for-five-days rule. Advance the job clock through two ten-minute scans. Compare action order, actual author, membership history and replay results. Remove the macro creator and repeat. Try unauthorized grants, missing scopes, cross-desk IDs and system self-assignment. Check role-filtered reports and staff audit records.
7. Email a trusted 140 MB fixture, an oversized file, a denied redirect, a permitted partner source and an unavailable file. Inspect the originating post after initial transfer and at +5 and +30 minutes. Expect one complete sender-owned file for each success, link retention, staff-only failures, zero partial uploads and no third attempt after the two retries.
8. On a production-like site, pace 1,400 solved notices and 5,200 authenticated portal views over 1,200 seconds. Mix list pages, detail and JSON, alternate identities at the same URLs, exercise downloads and monitor workers, SQL and per-route p95. Require p95 below 300 ms for portal views and zero responses or customer PDFs with foreign or private content.
9. During beta, classify unintended new tickets among customer replies at Northwind (target below 3%). Observe agent clicks per solved ticket at Northwind and Kestrel (median at most four). Divide tickets receiving feedback by tickets with delivered solved notices (above 15%). Record mobile-only and email-only acceptance results before the GA decision.

See the [interface contracts](contracts/interfaces.md) and [data model](data-model.md) for expected roles, statuses and retry behavior.
