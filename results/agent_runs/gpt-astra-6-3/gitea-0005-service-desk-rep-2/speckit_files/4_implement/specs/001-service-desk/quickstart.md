# Validate Service Desk after implementation

Use a disposable checkout database, the toolchain in go.mod, the repository Node and pnpm versions, Git, a test SMTP capture service and a test mailbox with forwarding. Follow [development](../../docs/development.md) and [testing](../../docs/testing.md) for build and browser prerequisites.

```sh
make help
pnpm install --frozen-lockfile
TAGS="sqlite sqlite_unlock_notify" make build
./gitea web
```

Complete local installation. Set the mailer to the capture service. Configure the [proposed settings and routes](contracts/interfaces.md) in custom/conf/app.ini and restart after configuration changes. Use incoming+%{token}@example.test as the reply pattern. Start with incoming polling off. Create organization acme, public repository help, private repository engineering with issues enabled, an admin, desk-only team member, issue writer, unrelated watcher and customer with activated secondary email.

## Acceptance run

1. Confirm default-off behavior. Enable the instance, then enable help, grant the team, customize acknowledgement and enable the form. Submit as a visitor with captcha, one allowed file and one oversized file. Expect actionable limits, retained text, one issue and personalized acknowledgement. Redeem the link and reply with a file. Try reuse, expiry and another address. Expect no unauthorized content.
2. Enable incoming mail and forward support@example.test to incoming+desk-acme-help@example.test. Send HTML-only mail with CC, inline photo and remote images. Replay it, send an automatic response, change the subject on a numbered reply and send a general-address reply referencing the acknowledgement. Confirm one thread and unique recipients. Try conflicting routes and an unapproved forwarded sender. Verify approval plus mailbox confirmation before history access. Repeat with the activated secondary address and a second desk. Check My requests and portal scope separately.
3. Use controlled image fixtures for success, timeout, oversize, non-image, blocked redirect and disabled downloads. Verify immediate text intake, local image URLs, sanitized agent diagnostics and zero browser requests to remote sources.
4. Claim, label and assign as desk-only agent. Check queue filters and denied code/PR access. Save an internal note with a file, then a public reply with /close on its own line. Inspect captured mail for a single preceding public quote, closure and no internal text or commands. Reply as customer and verify reopening. Check quoted, failed and unauthorized commands and ordinary signed replies and unsubscribes.
5. Compare direct URLs, downloads, searches, counts, references, projects, feeds, API and hook deliveries as each principal. Revoke the last grant before delivery and repeat. Expect no protected data for outsiders. Confirm eligible watchers still receive notifications.
6. Escalate to engineering without membership. Check copied fields against the contract, then comment and close as engineer. Expect attributed notes, current link state and unchanged customer status. Try an invalid destination and verify no link.
7. Seed two answered requests from different sources with first replies after two and six minutes, plus one unanswered form request. Escalate one and reopen one twice by customer reply. Expect two form creations, one email creation, four-minute median and distinct counts of one each. Disable the desk, verify audit actor/time, retained protected reads and rejected intake and replies.

## Regression checks

```sh
go test ./services/desk/... ./services/mailer/incoming/... ./models/issues/...
make test-integration
make test-e2e
```

Run migration checks per the testing guide against fresh and upgraded databases. Run make fmt after Go edits, make tidy for module changes, make generate-swagger for API changes and applicable make lint-go, make lint-js, make lint-css and make lint-templates targets.

In staging record 20/20 correctly routed conversations and zero disclosures. Time ten first-time visitors and survey ten agents against [SC-001 through SC-004](spec.md). Track adoption and named migrations separately under SC-005 after release.

## Local implementation checks

The populated v370 migration test passed on SQLite, PostgreSQL 16 and MySQL 8.4. SQLite integration startup also exercised a fresh database. The automated conversation test uses a captured sender and the incoming mail tests use parsed messages. These checks do not exercise a forwarding mail server. Run the full acceptance sequence above before rollout, including SQL Server, a live disposable mailbox and SMTP capture, controlled external image responses and timed mixed searches.

The implementation uses server-rendered forms with explicit submit buttons. The composer works without a JavaScript initialization step. Image downloads appear as protected attachments alongside the message text. Authorized mixed searches use SQL for the entire result set so visibility filtering precedes counts and pagination.

## Rollout decision

Keep Service Desk disabled pending staging evidence for SC-001 through SC-004. Record visitor completion times, results for all 20 mail threads, authorization and audience checks, and agent handoff ratings. Require every threshold in spec.md before enabling production traffic. No staging results have been collected.

Track SC-005 separately after release. Survey administrators using both products within two releases for the 25% pilot target and confirm the Halvard and Quayside migrations by June 2027.

## Companion configuration cheat sheet

Prepare the following section for each affected documentation version under the title `WIP: enhance: document Service Desk configuration`. The external documentation PR is pending.

```ini
[service_desk]
;ENABLED = false
;PORTAL_LINK_TTL = 168h
;MAX_REMOTE_IMAGES = 20
;MAX_REMOTE_IMAGE_SIZE = 5242880
```
