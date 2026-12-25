# Validate Service Desk on a local Gitea instance

Run these scenarios after implementation, using disposable repositories and mailboxes. Use [the specification](spec.md) for acceptance criteria and [the data model](data-model.md) for audience and state rules.

## Build and configure

Install the Go toolchain declared in `go.mod`, Node.js as specified in `package.json`, Make, Git and Git LFS. From the checkout root run:

```sh
make help
make build
./gitea web
```

Complete the first-run setup with SQLite. Configure `[mailer]` to use a test SMTP server with separately inspectable recipient mailboxes. Configure `[email.incoming]` with a test IMAP inbox and `REPLY_TO_ADDRESS = incoming+%{token}@example.test`. Route tagged addresses into that inbox while preserving their destinations. Restart Gitea after configuration changes.

1. Start with the instance feature off and verify the desk cannot accept requests. Enable it. As an organization admin create two public repositories, `acme/support` and `acme/billing`, and one private, issue-enabled `acme/firmware`. Enable both desks. Forward `help@example.test` to `incoming+desk-acme-support@example.test`.
2. Give one agent only Service Desk write on support. Give an engineer access to firmware. Use a reporter, a CC, a new colleague and an unrelated visitor with separate browser sessions and mailboxes. Have an eligible agent and an ordinary repository reader both watch support. Prepare a desk-authorized hook receiver and an ordinary repository hook receiver.
3. Use unique strings for the subject, public reply and internal note. Record the request index, Message-IDs, file URLs and each receiver's delivery log. Wait for observable messages or queue completion before checking counts.

## Acceptance runs

| Run | Action and expected result |
| --- | --- |
| Intake and replay | Send an HTML-only report with a CID image, an allowed file and a repeated CC to the alias. Deliver the same MIME message twice. Expect one numbered issue, one acknowledgement per distinct participant and no delivery to the alias. Inspect each recipient's mailbox independently. Check sender display name, instance From, request-specific Reply-To, instructions and portal entry point. A personal issue reply and unsubscribe still work. |
| Threading and invitation | Reply from two clients, first to the plain desk using the issued Message-ID, then to the saved request address. Both replies join the original issue. Forward the address to the new colleague. Before an existing participant confirms inclusion, check the colleague cannot see history or receive public updates. After confirmation, check later mail reaches them. An automatic reply creates nothing. An ambiguous destination cannot pick a desk, and a reference from billing cannot route mail into billing via support. |
| Images | Use a controlled public image host. Exercise an allowed image below the size limit, an oversized image, a failing URL and one message over the configured count. Check intake succeeds, permitted copies are local and failures yield sanitized image-unavailable.txt diagnostics. Disable remote retrieval and repeat. Browser network logs for agent and customer must contain zero requests to the sender's host. Exercise redirect policy and the ten-second deadline using controlled HTTP transport fixtures. |
| Agent workspace | Assign to self, add an internal note with a file, then reply publicly. Check Unassigned, Mine and Waiting on customer at each transition. Each participant's email quotes the preceding public message. Close, then reply as the customer and verify reopening, cleared waiting state and state notifications. Test standalone quick actions with authorized new agent text, quoted agent text and customer text. Only the first can change state. |
| Audience enforcement | Add the request to a project and give it a label and milestone. Compare issue lists, direct URLs, search, project cards, API comments, attachment downloads, notifications, email and hooks as the agent, each participant and the visitor. Only agents see the native request and internal file. Participants see only their own public conversations and files through customer views. Check counts and paginated lists with enough recent private requests to fill a page before filtering. The ordinary watcher and ordinary hook receive no desk content. Verify the authorized receiver and eligible watcher get their respective events. |
| Handoff | As the desk-only agent escalate to a newly created same-owner, issue-enabled private target. Supply an explicit summary and a label missing on the target. Confirm exactly one issue after retry with the agreed title, summary, label and protected backlink. The agent sees reference, title and state while private code remains inaccessible. As engineer comment, close and reopen. Replay a mirror event. Check one attributed internal note per source event, updated target state, independent desk state and no customer mail until support acts. |
| Portal and dashboard | Seed one request per desk with the same address as reporter and CC respectively, plus another customer's request. Request a link at `/-/desk/portal`. Redeem once, inspect both conversations, upload and reply. Try an unrelated detail URL, an internal file URL, a redeemed link in a fresh browser and a link beyond its configured lifetime. All deny access. Requesting a fresh link succeeds. Repeat on My requests with a primary, activated secondary and unactivated address. Only the first two count. |
| Form and operations | Disable incoming mail, enable the form and configured captcha. Visit `/acme/support/desk/new`, first fail captcha, then submit with a permitted file. Expect one request and one acknowledgement. Disable the form and retry. Change the selected agent team and verify immediate loss/gain using users with no independent write grant. Disable the desk, check new intake stops and repeat the visitor privacy checks on its existing records. Inspect the enable/disable, form and team audit history and restricted debug intake counts. |

For metrics use a fresh desk with one email request and two form requests. In a deterministic time fixture send the first public human agent replies after two and six minutes and leave the third unanswered. Add an earlier internal note and an automatic acknowledgement. Escalate one request and let a customer reopen a closed request once. Expect source counts of one and two, median four minutes, one escalation and one customer reopen.

## Automated checks

Run the mail regression and migration suites, then the integration suite that includes the new desk scenarios. Use a deterministic clock for expiry and controlled fixtures for queue retries.

```sh
make 'test-integration#^TestIncomingEmail$'
make test-migration
make test-integration
```

Use the repository browser suite for rendering and session boundaries. Run `make test-e2e` with its documented prerequisites. Release adoption (SC-005) requires follow-up with surveyed administrators and design partners after rollout. A local run can establish SC-001 through SC-004.

### Implementation verification

The SQLite, PostgreSQL, MySQL and SQL Server migration checks passed. A disposable SMTP/IMAP server exercised request creation, acknowledgement, threading and replay. Separate customer, agent and visitor sessions verified cross-desk history, public replies and uploads, hidden internal conversations, and private engineering handoff. The notification and webhook checks used an eligible watcher, an unrelated watcher and two independently recorded webhook destinations.

### Release follow-up

At each of the first two release retrospectives, the release coordinator should survey the participating helpdesk administrators, record the number responding and the number using Service Desk, and compare adoption with SC-005. In June 2027, ask each design partner to verify migration status and record confirmed migrations and outstanding blockers. Keep customer identifiers and survey responses outside public repository artifacts.
