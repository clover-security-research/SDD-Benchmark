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
SUPPORT_DESK_LARGE_FILE_TEST=1 LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec/services/fetch_linked_file_spec.rb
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

Run the isolated portal workload against a dedicated, migrated test database and a dedicated Redis instance. Set `DISCOURSE_REDIS_PORT` to that instance’s port so concurrent test suites cannot reset live session or cache state. The runner creates 40 identities with 35 cases each, uses the test mail adapter to capture 1,400 real solved notifications and exchanges each mailbox proof for a cookie over loopback HTTPS. It schedules 520 visits in the first 30 seconds and the remaining 4,680 over the rest of the 20-minute interval. Each visit requests both HTML and JSON. The reported p95 includes queueing for the scheduled visit, and the process exits unsuccessfully on a latency, status or marker failure.

```sh
export RAILS_ENV=test RAILS_DB=discourse_support_desk_load LOAD_PLUGINS=1 DISCOURSE_REDIS_PORT=6390
bin/rails db:create db:migrate
bin/rails runner plugins/discourse-support-desk/spec/performance/portal_load.rb
```

### Local portal load result

The 25 December 2026 run used a dedicated PostgreSQL database and Redis instance. Before and after dispatching the 1,400 solved notices, list and detail preflights returned the expected identity markers for all 40 profiles in HTML and JSON. The timed run completed all 5,200 paired visits in 1,199.83 seconds.

| Representation | Requests | p95 end-to-end | Errors | Identity or staff-marker mismatches |
| --- | ---: | ---: | ---: | ---: |
| HTML | 5,200 | 60.88 ms | 0 | 0 |
| JSON | 5,200 | 41.38 ms | 0 | 0 |

The indexed union for the list used the requester index and the active membership index. On the seeded database, a representative query read the 35 matching ticket rows and looked up their live topics, with an observed execution time of 0.71 ms.

At Northwind, label actual customer replies and calculate unintended new tickets divided by replies (target below 3%). At Northwind and Kestrel, observe resolution clicks (median at most four). Count solved tickets receiving a rating divided by solved tickets receiving invitations (above 15%). Complete a phone-only worker and email-only requester trial with captured public artifacts. See the [interface contracts](contracts/interfaces.md) and [data model](data-model.md) for expected access and transition boundaries.

### Local mail resolution journey

The [mail resolution request spec](../../plugins/discourse-support-desk/spec/requests/mail_resolution_journey_spec.rb) ran against PostgreSQL with Assign enabled, the configured mail receiver, and the test mail transport. Run it from the repository root with a migrated test database.

```sh
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec/requests/mail_resolution_journey_spec.rb
```

| Step | Observed in the local run |
| --- | --- |
| Intake and ownership | An unknown requester emailed the group and received an acknowledgement for SD-1. A worker replied to the notification with `#assign me` and `#note`. Assign recorded the worker as owner. A coworker received the note, and its diagnostic file belonged to the whisper. |
| Public response and solve | The worker sent a public answer, then a separate `#status solved` reply. The same ticket recorded the first response and credited the worker for the solve. The requester received an individually addressed acknowledgement, public update and solved notice. |
| History and confidentiality | The solved notice carried `SD-1-transcript.pdf`. Text extracted from the delivered PDF contained the question, answer and resolution in order. The requester messages and PDF contained zero matches for the private note or its filename and protected path. |
| Rating | The requester followed the Good link from the delivered HTML message and submitted the same-origin form with CSRF protection enabled. The rating belonged to the requester and the credited worker’s solve cycle. The requester retained a staged identity and received no forum session cookie. |

The local run passed one integrated example. SC-005 partner signoff still requires observation in the partners’ actual phone and email clients. The Northwind reply-split rate, Northwind and Kestrel click counts, and solved-ticket rating conversion also require partner observations. T041 remains open.
