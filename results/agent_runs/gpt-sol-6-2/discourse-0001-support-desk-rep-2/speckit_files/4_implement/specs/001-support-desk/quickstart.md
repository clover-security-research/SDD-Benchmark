# Support Desk validation quickstart

Run after implementation in a disposable Discourse development site with the repository's Ruby, PostgreSQL, Redis, Node and pnpm versions, local mail capture, and controlled HTTPS file fixtures. Configure inbound mail delivery to a test group. For private-host acceptance, provision the scoped egress described in [research](research.md).

From the checkout root:

```sh
bundle install
pnpm install
bin/rake db:migrate
bin/dev
```

In a second terminal, run the feature suites added with the plugin:

```sh
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
```

Create a test admin, two inbox groups, agent and lead memberships, and a nonmember forum user. Give an agent a verified secondary address. Use separate mailboxes for unrelated customers and a CC participant. Verify default-off behavior before enabling the feature and configuring both desks through admin settings.

| Scenario | Steps and expected outcome |
|---|---|
| Intake, routing and conversion | Send a new email and capture the acknowledgement and canonical reference. Reply with each reference form and without headers, then deliver mail with disagreeing headers/subject, an unauthorized sender, and a reference from the other desk. Verify eligible header preference, isolation and normal unmatched intake. Replay the delivery and run overlapping conversions against dated topics. Verify unique references, conversion order and no duplicated conversations or invitations. |
| Staff and customer channels | Reply from the agent secondary address with a priority directive, then post a whisper from each channel. Verify author, command stripping, audit and first public staff response. Send recognized automated replies and verify unchanged lifecycle and clock. Check assignment, reference search and the sidebar. |
| Portal and participant removal | Invite by CC, inspect the invitation, and redeem the link in a separate browser profile. Check expiry and repeat redemption, forum session and activity, 30-item paging and equivalent HTML/JSON visibility. Reply through the portal, then remove the participant and retest with their session, old link and direct attachment URL. Inspect invitation, portal JSON, mail and customer PDF for note text and note-only file references. |
| Solve, close and rating | Export the full PDF as staff, solve twice, and verify one notification generation and public-only PDF for each eligible recipient. Rate and comment, then inspect lead reporting. Reopen within the test interval and solve again. Advance time beyond the deadline and verify that a reply creates a linked ticket even if the auto-close worker has not run. |
| Macros, access and SLA | Apply an ordered macro from composer, email, the scoped integration API and an elapsed-status rule. Compare actor, effects and audit. Revoke the group grant and verify no further grants. Reevaluate the same status entry twice and then leave and reenter the status. Check read-scope write denial, wrong-desk denial and post-commit Workflows events. |
| File ingestion | Use fixtures below, at and above 250 MB, approved and unapproved redirects, denied network destinations and a transient failure. Verify retained original links, sender attribution, private failure notes and retries due five and thirty minutes from initial failure. Exercise a scoped private approval and its revocation. |

Use the [contracts](contracts/interfaces.md) for request shapes and authorization expectations. Run the workload with 1,400 solved notices over one hour and 5,200 portal page views over 20 minutes, with authenticated HTML and JSON clients, concurrent jobs and varied ticket ownership. Record p95 separately for both response types and require each below 300 ms. Run the authorization fixtures during load and require zero customer-visible internal notes.

For hosted acceptance, measure intended replies misrouted to new tickets at Northwind (under 3%), median solve clicks at Northwind and Kestrel (at most four), and the share of tickets with delivered solved notices that receive a rating (over 15%). Verify every authorized customer fixture can sign in, find history, reply and solve without a forum login. Confirm Business and Enterprise entitlement and coordinate the February 1, 2027 beta for Northwind, Kestrel, Tallis and Fernhill and March 16, 2027 GA with Discourse 3.7.

## Private file egress

For a hosted validation site, set `DISCOURSE_SUPPORT_DESK_FILE_PROXY` to the HTTPS endpoint of the deployment-managed fetch service and set `DISCOURSE_SUPPORT_DESK_FILE_PROXY_TOKEN` to its bearer credential. Approve each private hostname for the specific desk. The app sends the desk ID, source URL, and byte limit in a JSON POST. The service returns the file bytes on success or a redirect with the source's next location. The app checks the next hostname against the desk's current grants before it requests another hop. The service must enforce the corresponding desk and hostname scope, verified TLS, and the deployment's absolute destination denials. Map transient errors to 408, 429, or 5xx for scheduled retries.

Enable Discourse secure uploads for file copying and staff-note attachments. Use upload limits and allowed extensions appropriate for the fixtures.

## Local release workload results

The December 8, 2026 run used an isolated PostgreSQL and Redis site, 36 tickets across 12 requesters, and a local test mail sink. It served 5,200 authenticated requests over 20 minutes, split evenly between HTML and JSON. All 1,400 solved notices were delivered to the sink concurrently within the same window, at three times the hourly target rate.

| Measure | Result |
|---|---:|
| HTML p95 | 127.72 ms |
| JSON p95 | 74.45 ms |
| Successful portal responses | 5,200 of 5,200 |
| Customer-visible staff notes | 0 |
| Successful portal responses missing `no-store` | 0 |

During the run, missing and unrelated portal sessions received 404. An active participant could view the HTML and JSON ticket and download its public attachment. After removal, the same session received 404 on all three URLs. The focused portal suite also verified forum session and activity isolation.

The database migrations and frontend build succeeded. All 32 feature Ruby examples, 751 core regression examples, and two QUnit tests passed. The changed files passed the repository linters. The new plugin used the root lint hooks directly because `bin/lint` classifies plugins absent from HEAD as external.

## Hosted readiness

T042 remains open. This workspace has no access to the hosted entitlement controls, private-egress deployment, or the Northwind, Kestrel, Tallis, and Fernhill sites. The application-side egress contract was exercised with a local stub. Business and Enterprise entitlement, the February 1, 2027 beta, the March 16, 2027 GA, and production measurements for SC-01, SC-02, and SC-04 remain unverified.
