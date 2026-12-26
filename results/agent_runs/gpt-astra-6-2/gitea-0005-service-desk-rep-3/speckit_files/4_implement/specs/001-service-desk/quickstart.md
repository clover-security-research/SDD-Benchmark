# Service Desk acceptance run

Run these checks on the implemented feature in a disposable Gitea instance. Use separate browser profiles for each role and mailboxes you control. Record request indices, message IDs, notification recipients and webhook deliveries so that a duplicate or disclosure is observable.

## Start the instance

Install the tools in [build setup](../../docs/build-setup.md), including Git LFS for integration tests. From the checkout root, build and start Gitea.

```sh
make help
make build
./gitea web --config custom/conf/app.ini
```

Complete the web installer with SQLite and create an administrator. In the instance configuration, set `[service_desk] ENABLED = true` and enable the outgoing mailer. Configure IMAP under `[email.incoming]` and set `REPLY_TO_ADDRESS` to an address on your test mail server, such as `incoming+%{token}@example.test`. Restart Gitea after changing configuration. Configure the mail server to deliver tagged addresses to that IMAP mailbox and to forward a support alias to the desk's displayed intake address. Use an SMTP mailbox viewer or individual mailboxes to inspect full headers and bodies.

Create organization `halvard` with public repository `support` and private repository `engineering`, both with Issues enabled. Create a second desk in `quayside/support`. In repository settings, enable each desk and its form, and give a support team write access to the Desk unit. Use a desk-only team member, an issue writer, an engineer with access only to the engineering target, an ordinary watcher and an unrelated visitor. Have a registered customer activate a secondary address. Prepare separate mailboxes for that customer, a CC and a newcomer. Configure delivery capture for a desk-authorized integration and an ordinary repository integration.

## Exercise the five user stories

1. **Intake and threading.** Send “Printer offline” with a text attachment to the support alias, copying the colleague. Confirm one request, one reporter and one CC, with the original file. Inspect each acknowledgement for the same number, portal link and numbered Reply-To. Reply directly, forward to the newcomer and complete the invitation/approval and mailbox confirmation, then reply from that mailbox. Finally reply to the plain desk address retaining the acknowledgement's References or In-Reply-To. Expect one public comment for each accepted reply on the original index. Resend an identical delivered message with its original Message-ID and verify the timeline count stays fixed. Try an auto-reply and a missing numbered address and verify both leave requests unchanged. Check that a fresh mailbox knowing only the numbered address receives no private history.
2. **Agent work and confidentiality.** Claim the request from Unassigned and find it in Mine. Add an internal note and file with unique markers, then send a public answer. Inspect the customer mail, portal, attachment links and watcher/event captures. Each customer gets the answer quoting the immediately preceding public message. Only authorized agents/integrations see the note and its file. In the ordinary watcher's profile, check the direct issue and attachment URLs, issue lists, search, project cards, references and feeds for the request marker. Repeat with that user's API credentials on issue/comment/file endpoints. Expect zero request details. Verify agent notifications still arrive for a subscribed authorized watcher. Close and reply as the customer to reopen. Verify the Waiting filter after an agent reply and its removal after a customer reply.
3. **Engineering handoff.** In the workspace, select the private same-owner target, review the summary and labels, and confirm. As engineer, check the target issue's title, summary, labels and restricted back-link, add a comment and close the issue. As desk-only agent, check the linked reference, title, state and engineer-attributed internal updates. The support request stays open and the engineering code remains inaccessible to the agent. Check the customer's history and inbox for zero mirrored content. Repeat against an ineligible target and verify the agent sees the failure and the request gains no link.
4. **Portal and account history.** Use a mail address as reporter on one desk and CC on the other. Request a link at `/-/desk/portal`, redeem it, open both requests and post a reply with a file. A third unrelated request must remain inaccessible by direct URL. Try the same link again in a fresh profile. Verify access is denied. Set `[service_desk] PORTAL_LINK_LIFETIME` to a short duration, restart, request a new link and verify expiry and renewal. Repeat with an agent who participates as a customer and check that the portal still shows only public items. With the registered customer's primary and activated secondary addresses participating in overlapping requests, verify that My requests shows each once. Check an unverified address yields no account history.
5. **Web intake.** Disable incoming mail, keep outgoing delivery enabled and restart. Submit the form at `/halvard/support/desk/new` as a visitor using a file and the configured captcha. Check one web-sourced request, correct reporter and numbered acknowledgement. Verify an incomplete captcha fails when required. Turn the form off and resubmit from an already open page. The request count stays fixed. Confirm portal sign-in and replies still work.

## Cross-channel checks

- Send an HTML-only message with a CID image and a permitted remote image served by a controlled public host. With downloads enabled, wait for the stored copies and inspect browser network requests when loading the issue and portal. The browser should contact only Gitea for these images. Repeat with an oversized image, a non-image response and disabled remote downloads. The text remains readable, failures have safe diagnostics and the viewer never contacts the image host.
- From an authenticated agent, submit a standalone command such as `/label triaged` with an existing label and an invalid action. Verify the valid action occurs after comment creation and the invalid action leaves the comment intact and reports failure to the agent. Repeat via confirmed agent email and include quoted `/close` text. Check that only newly authored commands act. A customer or unconfirmed sender including the same command cannot change the issue.
- On a fresh desk, create one mail and one form request. Post an internal note, then a human public reply on just the first request. Escalate it once, close it and reply as customer twice. Expect creation counts of one per source, one escalation and one customer reopen. The median equals the interval from creation to the first human public reply on that answered request. Check the settings audit trail for desk enable/disable, team and form changes, and restricted operator diagnostics for the processed mail.
- Compare the settings, request list, participant and escalation API results to their web equivalents using admin, desk-agent and ordinary-user credentials. Confirm the appropriate issue/comment and desk events arrive at the authorized capture and that ordinary deliveries contain no desk data. Use the interface definitions in [contracts](contracts/) and the state transitions in the [data model](data-model.md).

## Regression commands

Run these from the checkout root after implementation. The existing incoming-mail test exercises ordinary reply handling. The integration and migration suites also exercise persisted behavior on SQLite by default.

```sh
make test-integration#TestIncomingEmail
make test-integration
make test-migration
make test-e2e
make swagger-validate
```

Run the database matrix using the [test guide](../../docs/testing.md) before staging. Record pass/fail and captured evidence for the Halvard handoff and Quayside multi-address exercises. The adoption survey and June 2027 customer migration confirmations require follow-up after release.

## Setting up Service Desk

In the repository's Settings, open Service Desk and enable it. Copy the displayed intake address to your mail server's forwarding configuration. Preserve the tagged recipient in Delivered-To, To or Cc. Enter your customer-facing forwarding aliases in the desk settings so they are excluded from acknowledgements. Test delivery from an external mailbox, including a reply to the numbered address.

For form-only intake, enable the repository form and share `/<owner>/<repository>/desk/new`. Keep outgoing SMTP enabled and configure the tagged reply address even when IMAP is disabled. Customers can sign in at `/-/desk/portal` to read public updates, reply and upload files.

| Configuration option | Default | Purpose |
|---|---|---|
| `[service_desk] ENABLED` | false | Allow repository administrators to enable a desk. |
| `PORTAL_LINK_LIFETIME` | 168h | Time allowed to redeem an emailed sign-in link. |
| `MAX_REMOTE_IMAGES` | 20 | Maximum remote images processed per message. |
| `MAX_REMOTE_IMAGE_SIZE` | 5242880 | Maximum downloaded bytes per image, subject to attachment limits. |
| `[email.incoming] REPLY_TO_ADDRESS` | empty | Address template, for example `incoming+%{token}@example.org`. |

Keep the staging confidentiality and engineering-handoff captures with the release sign-off. The February 22 staging milestone, SC-005 survey and June customer migration confirmations require the release owner's environment and customer participation.

## Release validation record

On December 26, 2026 the local migration test verified ordinary issue and comment defaults and participant uniqueness on SQLite, PostgreSQL, MariaDB and SQL Server. The service tests covered intake replay, routing by number and Message-ID, exclusion of quoted commands, independent mailbox proof, waiting transitions, repeat handoff and mirror deduplication. The HTTP visibility and legacy incoming-mail checks passed on all four databases. The MariaDB test used the database issue indexer and the SQL Server test used local attachment storage. The multipart HTTP test also verified rejection of a stale disabled form. Chromium, Firefox and WebKit each passed the public intake and agent queue browser test. The SQLite HTTP test also checked authenticated settings updates, request and participant listing, repeat CC addition, and rejection of an ineligible engineering target. Concurrent portal redemption and revoked webhook replay were checked separately.

The release owner should collect the Halvard confidentiality and engineering-handoff captures by February 22, 2027 before freeze. Survey administrators who use both Gitea and a helpdesk within two releases, recording the number piloting Service Desk and the number responding. The target is 25%. Obtain separate migration confirmations from Halvard and Quayside by June 2027. Those external results are pending.
