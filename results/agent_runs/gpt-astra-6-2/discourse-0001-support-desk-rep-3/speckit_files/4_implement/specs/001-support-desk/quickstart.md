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

## Implementation validation, December 25, 2026

Validation used a disposable Discourse development container with PostgreSQL, Redis, Chromium and captured outbound mail. One configured group received support mail alongside an ordinary incoming group. The test data used distinct customer identities and a staff-only marker in the private conversation.

- All 38 plugin RSpec examples, both Chromium QUnit acceptance tests and 1,007 related core regression examples passed. The mobile system tests exercised keyboard-only entry and the redeem-to-ticket journey with a German-language customer profile. The plugin TypeScript build, production frontend build and changed-file lint checks passed.
- The database structure check migrated a fresh database, compared the dump and checked for unexpected rows and advanced sequences. All checks passed.
- Backend coverage includes simultaneous issuance on independent database connections, subject and header threading, secondary addresses, staff forwarding, current membership, private native uploads, API key scopes, idempotent note conflicts, all four macro paths, elapsed rules and solve-time reporting.
- The transfer job processed a real 140 MiB local fixture through a simulated provider response and verified the stored size, author and original post. Separate tests cover the byte ceiling, trusted provider redirects, exact private-destination approval and retries at five and thirty minutes. The provider tests ran without contacting customer systems.

Object storage deployments need a private bucket configuration for secure uploads, or ACLs or visibility tags with a bucket policy that denies anonymous access to private objects. The local store keeps ticket files outside the public directory. Verify direct object access with a signed-out client during deployment.

### Local mixed-identity rehearsal

To repeat the rehearsal, set up a fresh seeded test database whose name starts with `support_desk_rehearsal`. Run `RAILS_ENV=test RAILS_DB=support_desk_rehearsal LOAD_PLUGINS=1 bin/rails runner plugins/discourse-support-desk/script/rehearse.rb`. Adding `SUPPORT_DESK_REHEARSAL_SMOKE=1` scales both volume and duration to one tenth.

Two signed-in customers each had 31 tickets. The viewer alternated identities and exercised HTML, JSON, paginated results, protected attachments and a request for the other customer’s ticket. A concurrent worker rendered solved notices, checked each captured recipient, and parsed every PDF for the other customer’s text and a private-note marker. Timings measured complete in-process Rails requests, including rendering, with local storage and a test mail transport.

The fresh 20-minute run processed 5,200 portal requests and 1,400 solved notices in 1,199.8 seconds. All responses had their expected status. The recipient, message ID and content checks recorded zero errors and zero disclosures.

| Route | p95 |
| --- | ---: |
| Ticket list, HTML | 59.86 ms |
| Ticket list, JSON page two | 44.88 ms |
| Ticket detail, HTML | 76.44 ms |
| Ticket detail, JSON | 62.21 ms |
| Protected file | 59.30 ms |
| Other customer’s ticket, JSON (404) | 43.48 ms |

An earlier run reported one recipient mismatch because the checker inferred the recipient from the order of partially seeded records. The final two intents belonged to the same requester. All 1,400 mail log addresses matched their persisted recipients and ticket requesters. The repeated run used fresh data and checked each captured message against its own ticket and dispatch ID.

The repository rehearsal script also passed in two-minute mode on the updated upload schema. It verified 520 requests, 140 recipient-matched messages and PDFs, and the expected customer content. The largest route p95 was 87.66 ms.

### Pilot evidence still required

The implementation environment contains no pilot mailboxes, click observations or production delivery and feedback records. The planned February 1, 2027 beta precedes the GA decision. Use the following measurements from that beta.

| Criterion | Required evidence | Target |
| --- | --- | --- |
| SC-001 | Northwind unintended new tickets divided by incoming customer replies | Below 3% |
| SC-002 | Median observed clicks per solved ticket at Northwind and Kestrel | At most four |
| SC-004 | Distinct tickets rated divided by distinct tickets with a delivered solved notice | Above 15% |
| SC-005 | Witnessed email-only requester and mobile-agent journeys with pilot participants | Both journeys completed |
| SC-006 | Pilot reviews of portal responses, correspondence and PDFs for unrelated or internal content | Zero disclosures |
