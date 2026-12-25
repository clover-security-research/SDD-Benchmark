# Support Desk validation guide

Run after implementation in a disposable Discourse development site with PostgreSQL, Redis, a local mail capture service and functioning group incoming mail. Start from the repository root.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
bin/ember-cli -u
```

Run the development Sidekiq worker if the local launcher does not already provide one. Enable Assign with the test worker groups eligible, then enable Support Desk. Create two incoming groups, separate lead/agent groups, two requesters and a colleague with test mailboxes. Leave a third inbox unconfigured for comparison. Capture outbound MIME including Message-ID and attachments. Use the actual receiver for incoming fixtures and advance the clock in job specs.

```sh
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
```

| Exercise | Expected evidence |
| --- | --- |
| Enable desk SD. Email its empty inbox, then send a headerless reply with subject “sd 1” and CC a colleague. Redeliver the same MIME. | One New/Normal/unassigned SD-1, two public posts, one invitation with ordered history. Send simultaneous new messages and check distinct consecutive references. |
| Send a valid header with a conflicting subject, then try a foreign desk reference and a reference from an unrelated sender. Repeat for a secondary address and an unverified worker. | Receiving desk and verified membership constrain routing. No unrelated history or worker privileges are granted. Ordinary inbox still follows existing behavior. |
| Convert historical PMs twice, including tied creation times. Search the references and open original bookmarks. | Stable creation-time/ID numbering, same topic IDs and existing posts, counts and memberships preserved. |
| From a worker phone send leading assignment and note commands plus a file. Send a public answer, then repeat from the browser on a second case. Try a forwarded email, unknown command, requester command text, auto-reply and bounce. | Correct author, private command diagnostic, identical first-response semantics. Inspect raw customer mail, portal HTML/JSON, core topic views, attachments and both PDF editions for note leakage. |
| In separate browser profiles redeem two portal links. Try expired and reused links. Populate 31 tickets including a Closed one, page through both formats, remove a participant while logged in and revisit saved file/detail paths. | Newest-first pages of 30 and 1. Only the authorized profile can read each case. Removal denies further reads and future notices. Forum login and active-user counts remain unchanged. |
| Solve from portal, email, staff UI, integration and rule. Retry a notification job and close the ticket. Reply on the exact deadline and just after it on another case. Exercise both rating choices and optional comments. | One public transcript and invitation per current recipient per solve, staff-only notes in full export, correct reopen/linked successor at boundary. Verify actor, attributable rating and dashboard permissions. |
| Apply a reply/tag/grant macro via toolbar, scoped API, worker mail and a Pending-for-five-days rule. Remove macro author and repeat. Revoke destination permission, retry a key, and run two ten-minute sweeps in one episode. | Same substitutions/actions and group history, accurate last editor and system attribution. Denied grants have no partial effect, repeated episode fires once, new episode can fire again. Read-only key cannot write and foreign desk is inaccessible. |
| Supply 140 MiB and 250 MiB files, one byte over cap, trusted redirect, disallowed redirect and failing host using a controlled file endpoint. Retry after success and observe failure at initial time, +5 and +30 minutes. | Original link survives. Successful copy appears exactly once on originating post under sender. Only agents see failures. Private approval works only for the configured desk/host. |
| Disable plugin with queued work and open the control inbox. | Control mail, search and whisper permissions behave normally. Desk jobs stop, public and private credentials yield no extra access. |

## Acceptance measurements

Seed 1,400 solved notices and active portal sessions for distinct identities, each with fixtures containing unique public markers and staff-only markers. In a load runner schedule 5,200 visits over 1,200 seconds (4.33 visits/s on average), mostly list views, with matching JSON requests and a burst immediately after mail dispatch. Record request counts by representation, p95 end-to-end latency for each, errors and marker mismatches. Require p95 below 300 ms and zero cross-identity or internal markers; capture query counts/plans if the list misses the target.

At Northwind, label actual customer replies and calculate unintended new tickets divided by replies (target below 3%). At Northwind and Kestrel, observe resolution clicks (median at most four). Count solved tickets receiving a rating divided by solved tickets receiving invitations (above 15%). Complete a phone-only worker and email-only requester trial with captured public artifacts. See the [interface contracts](contracts/interfaces.md) and [data model](data-model.md) for expected access and transition boundaries.
