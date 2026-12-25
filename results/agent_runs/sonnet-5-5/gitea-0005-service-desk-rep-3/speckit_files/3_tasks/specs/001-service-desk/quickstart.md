# Quickstart: validating Service Desk

Prerequisites: `make build`; an `app.ini` with `[service_desk] ENABLED=true`, `[email.incoming]` enabled with `REPLY_TO_ADDRESS = incoming+%{token}@example.com`, and a mailer (a local SMTP sink such as MailHog). Config keys: [contracts/configuration.md](contracts/configuration.md).

## 1. Automated checks

```bash
make fmt && make lint-go lint-templates lint-js lint-css
go test -run 'ServiceDesk' ./models/servicedesk/ ./services/servicedesk/ ./services/mailer/incoming/
make test-backend
make test-integration#TestServiceDesk
GITEA_TEST_E2E_FLAGS='tests/e2e/servicedesk.test.ts' make test-e2e
make generate-swagger
```

Migration test: see `docs/testing.md` (migration tests) for `v370`.

## 2. Manual scenarios (map to the spec's stories)

1. **Intake and reply (US1)**: as site admin, enable the desk on a private repo with an agent team. Send mail to the desk address (shown in *Settings → Service Desk*) with two Cc addresses. Expect one request, an auto-reply to all three, and a request address in `Reply-To`. Post a public reply and an internal note; only the former is mailed. Reply from the customer client; it appends.
2. **Threading (US2)**: forward the reply, answer from a new address; it becomes a CC. Send to the plain desk address with a matching `In-Reply-To` from a non-participant; a new request with an agent note appears.
3. **Escalation (US3)**: as an agent without repo access, escalate to a private repo of the same owner. Comment and close there; internal notes appear on the request. Try a repo of another owner: refused.
4. **Quick actions (US4)**: `/close`, `/label x`, `/assign @user` in an agent comment; line is not shown or mailed. Same text from a customer is plain content.
5. **Registered reporter (US5)**: send from a primary and an activated secondary address; both under *My requests*. Unactivated address: unregistered.
6. **Portal (US6)**: request a link for a known and unknown address (identical responses); open once, then again (refused); reply with an attachment.
7. **Web form (US7)**: enable, submit with captcha; disable and expect 404.
8. **Privacy (US9)**: on a public repo, as a signed-out user and a non-agent, walk every row in [contracts/visibility-surfaces.md](contracts/visibility-surfaces.md); nothing is exposed.
9. **Flood (SC-010)**: send 500 messages from one sender in 10 minutes; requests and auto-replies stay within the configured limits.

Expected outcomes follow the acceptance scenarios in [spec.md](spec.md).
