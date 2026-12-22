# Service Desk Validation

Run these scenarios after implementation in an isolated checkout with the toolchain from `go.mod`, Node and pnpm from `package.json`, Git LFS, a browser and a local SMTP capture service. For email scenarios, use a test IMAP mailbox that receives messages to the configured reply-address pattern. Use test accounts and mailboxes throughout.

## Build and start

```bash
make help
make deps
make build
./gitea web --config "$PWD/custom/conf/app.ini"
```

Use the web installer to configure a disposable SQLite instance. Configure outgoing mail in `[mailer]` and configure `[email.incoming]` with the IMAP mailbox and a reply pattern containing `%{token}`. Verify delivery in both directions. With the desk flag still at its default, verify the feature is unavailable. Enable it using the implemented settings documented in `custom/conf/app.example.ini`.

Create a public organization repository for the desk and a private repository under the same organization for engineering. Enable Issues where needed. Create a repository administrator, an agent on a team with only Desk write access, an agent with Issues write access, an unrelated account, and an engineer with private target access. Provide separate reporter and CC mailboxes. Enable the desk, form, acknowledgement and remote images, and point the support alias at the generated address. See [interface contracts](contracts/service-desk.md) for checks on returned data.

## Exercise the workflows

| Scenario | Steps and expected result |
| --- | --- |
| Email intake and threading | Send an HTML-only message from an unknown reporter with a file, CID image, public image, unavailable image and duplicate CC. Verify one request, readable body, protected files, local fallback and one acknowledgement per participant. Check browser requests for local image URLs only. Send direct, Outlook-style, desk-address reference and forwarded replies, and verify one thread with the eligible new sender. Replay the original delivery, then try automatic mail, invalid request address and conflicting references. Verify no additional request or acknowledgement. Confirm personal replies and unsubscribe still work. |
| Queue and replies | Open Desk as the Desk-only agent, self-assign and verify queue filters. Add an internal note with a file, then reply publicly. Verify the previous public message appears below the new reply in email. Test close/reopen notifications and a customer reply reopening a closed request. Send a valid web command and a verified agent email command, then send the same commands as a participant and inside quoted text. Verify only authorized commands act. Check eligible watcher notifications. |
| Privacy | As anonymous, unrelated, participant, agent and relevant integration callers, exercise direct issue/comment URLs, attachment links, search and counts, project views, feeds, APIs and webhooks. Check the public repository, unauthorized principal and note attachment cases. Verify the Desk-only agent lacks code and pull request access. Disable intake and repeat direct link checks. |
| Engineering | With the Desk-only agent, select a newly created private same-owner repository, approve the title, summary and labels, and escalate. Retry concurrently and verify one linked issue. Try a different owner and verify the saved comment and visible failure. As engineer, inspect the approved issue content and follow its protected backlink. Comment, close and reopen the engineering issue. Verify internal notes and state projection without changing support status. |
| Portal and form | Disable incoming mail and leave SMTP active. Submit the enabled form with a file and configured captcha. Check acknowledgement. Repeat with failed captcha and disabled form and verify no request. Seed a second desk for the same mailbox and an unrelated request. Redeem the emailed link, check combined public history, reply and attach a file. Replay and expire links and verify rejection. Sign in as a registered reporter and check primary and activated secondary addresses in My requests. |
| Operations | Toggle desk and form settings and update team grants. Inspect protected audit and debug records. Compare request sources, escalation count, customer reopen count and median first reply time against the completed scenarios. Repeat a mail delivery and verify metrics stay stable. |

For staging, run at least 20 valid reports split across form and email and record request count and elapsed mail delivery time. Confirm one request and acknowledgement per report within two minutes in normal delivery. Record first-attempt completion against the 90% target and private escalation time against the two-minute target. Track post-release adoption and design-partner migration separately using the dates and targets in the specification.

## Automated validation after implementation

```bash
make fmt
make lint-go lint-templates lint-js lint-css
make generate-swagger
make swagger-validate
make test-backend
make test-integration
make test-e2e
make test-migration
```

Run focused Go unit tests using `go test -run '^TestName$' ./modulepath/`, focused frontend tests with `pnpm exec vitest <path-filter>`, and a specific Playwright file with `GITEA_TEST_E2E_FLAGS='<filepath>' make test-e2e`. Use existing database CI coverage for PostgreSQL, MySQL and MSSQL as well as SQLite. Validate upgrades with existing issues and comments, and exercise transaction uniqueness under concurrent mail processing and escalation.
