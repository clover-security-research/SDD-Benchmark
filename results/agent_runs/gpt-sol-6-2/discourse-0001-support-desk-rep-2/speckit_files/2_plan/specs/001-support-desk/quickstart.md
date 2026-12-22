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
