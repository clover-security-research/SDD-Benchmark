# Validate Service Desk

Run these checks on the implemented feature in a disposable local or staging Gitea instance. Use Go 1.27.4, Node 22.18 or newer, pnpm 12.17.0, a local SMTP capture service and an IMAP mailbox for incoming mail tests.

## Build and Set Up

From the repository root:

```sh
make help
make build
./gitea web --config "$PWD/custom/conf/app.ini"
```

Complete local installation with SQLite. Configure outgoing SMTP and an incoming reply-address pattern with the existing incoming-mail setting. Use the example configuration and implementation's admin guide for the desk settings. Verify the instance desk defaults to off, then enable it. Create an owner with a public support repository, a private support repository and a private engineering repository. Enable Issues in the target repositories. Create an admin, an Issues writer, a desk-only team agent and an engineer, plus unrelated and customer accounts. Use separate reporter, CC and forwarded-recipient mailboxes and an activated secondary email on the customer account.

## Acceptance Scenarios

1. **Mail and retries** — Send a report to the desk address with a To/Cc mix, attachment and a stable Message-ID. Reinject it, then send an automated response. Verify one request, one acknowledgement per eligible mailbox and deduplicated participants. Reply to the request address, then to the plain desk address using an outbound reference. Forward the request address to another mailbox and reply from it. Verify one thread and future public delivery to the new participant. Try conflicting and cross-desk reference combinations and verify no writes. Exercise ordinary issue reply and unsubscribe in the same mailbox.
2. **Workspace and privacy** — Assign and label from the Desk tab. Post an internal note with an attachment and a public reply. Verify queue filters, waiting state, quoting and delivery. Reply from an existing participant after closing and verify reopening and metric increment. Reply from a new participant to another closed request and verify it stays closed. Check both public and private repositories as an agent, verified participant and unrelated viewer. Inspect issue list/detail, search, projects, references, API, notification capture, webhook capture and direct attachment downloads against the [visibility matrix](contracts/interfaces.md).
3. **Actions and handoff** — Use web commands and an authorized agent mail proof. Check ordered execution, preserved comments on errors and no privileged execution from customer mail or quoted content. As the desk-only agent, escalate into a newly created same-owner private issue repository. Verify issue content, mapped labels, restricted backlink and desk projection. Try an ineligible target and retry a successful handoff. Verify no partial or duplicate issue/link. Comment as the engineer, close and reopen the target. Check desk notes and state with no customer delivery of engineering content.
4. **Web and portal with incoming mail off** — Enable the form and configured captcha, submit a valid request with a file and verify acknowledgement. Try disabled intake and failed captcha. Redeem a portal proof, reply with an attachment and download a public file. Test expired and replayed links and access to another participant's request. Use the same mailbox across desks and verify My requests with a current activated secondary address.
5. **Images and operations** — Send HTML-only mail with inline images and controlled remote fixtures that succeed, time out, exceed size or resolve outside policy. Verify the request appears while downloads are pending and the renderer uses authorized stored files or readable placeholders. Inspect agent-only diagnostics. Change desk settings and verify audit entries. Check per-desk intake sources, escalation, reopen and median first public reply metrics. Submit 20 valid staging requests and record elapsed time from acceptance to agent visibility. At least 19 must appear within 30 seconds.
6. **Usability and rollout** — Have representative customers attempt intake or portal reply independently. Have representative desk-only agents run a prepared escalation. Record first-attempt customer completion and two-minute escalation success against the 90% targets. Track adoption and named pilot milestones separately after release using SC-05.

## Automated Checks

```sh
make fmt
make generate-swagger
make swagger-validate
make lint-go lint-js lint-css lint-templates
go test -run '^TestExtractReply$' ./services/mailer/incoming/
make test-integration
make test-e2e
```

Use the actual desk test names and paths for focused runs. Run the repository's database integration matrix for schema/transaction behavior, and use an existing-data fixture to verify ordinary issues and teams retain access behavior after upgrade.
