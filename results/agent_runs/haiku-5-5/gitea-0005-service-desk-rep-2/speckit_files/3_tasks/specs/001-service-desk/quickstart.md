# Quickstart: Service Desk validation

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide shows how to check that the feature works end-to-end once implemented. It names the commands and the expected outcomes; the behavior itself is defined in the spec and contracts.

## Prerequisites

- Build prerequisites from [docs/build-setup.md](../../docs/build-setup.md), including Go 1.27 and Git LFS for integration tests.
- SQLite is the default test database; no service is needed for the default run.
- For email scenarios, an IMAP mailbox the test can use. The incoming-mail settings are in `custom/conf/app.ini` (see `custom/conf/app.example.ini`).

## 1. Build and lint what changed

```bash
make build
make fmt
make lint-go
make lint-templates
make lint-js
make lint-css
```

Run `make generate-swagger` after any API change (contracts/http-api.md) and `make tidy` only if `go.mod` changed.

Expected: all commands succeed with no new warnings.

## 2. Backend unit tests

Run the test packages for each new or changed area. Single tests use the `go test` selector from [docs/testing.md](../../docs/testing.md#unit-tests).

```bash
go test -run '^TestDeskIntake' ./services/desk/
go test -run '^TestDeskThreading' ./services/desk/
go test -run '^TestDeskQuickActions' ./services/desk/
go test -run '^TestDeskEscalation' ./services/desk/
go test -run '^TestDeskPortal' ./services/desk/
go test -run '^TestDeskTokens' ./services/mailer/token/
go test -run '^TestDeskVisibility' ./models/issues/
go test -run '^TestDeskUnitAccess' ./models/perm/access/
```

Expected:

- Intake creates one request and one first comment for a message; the same message ID again creates nothing (research R3).
- Threading attaches a reply by `In-Reply-To` or `References` to the request and never by subject.
- A desk-reply token verifies without a user and fails once its signature is altered.
- Internal notes are absent from every non-agent load of comments.
- A user holding only the Service Desk unit can use the desk, and cannot read code, pull requests or other repositories (FR-031, SC-004).

The test names above are planned for implementation in `tasks.md`; they do not exist yet.

## 3. Integration tests

```bash
make test-integration#TestAPIDesk
make test-integration#TestDeskIntake
```

Expected:

- Anonymous email from an unknown address with a Cc creates a request, a CC participant and acknowledgements to both (US2.1, US2.2).
- An out-of-office message creates nothing (US2.4).
- Duplicate delivery creates nothing (spec edge case).
- A customer reply to a request's reply address adds a public comment and reopens a closed request, counting one customer reopen.
- An escalation to a same-owner repository the agent cannot access opens an issue with a link back, and a comment on that issue appears on the request as an internal note naming the commenter (US5.1, US5.3).
- A non-agent `/escalate` in email creates no escalation (US5.6).

## 4. End-to-end workflow

```bash
GITEA_TEST_E2E_FLAGS='tests/e2e/desk.test.ts' make test-e2e
```

Expected: an admin enables a desk, grants Service Desk to a team, and an agent works a request from the Desk tab through an internal note and a public reply, using semantic locators (role and label), within the per-test budget in [AGENTS rules](../../AGENTS.md).

## 5. Manual check with a local instance

1. Start the app (`make watch-backend` or run the built binary) with a database and a test organization.
2. Enable the desk on a repository owned by the organization. Confirm the Desk tab appears for an agent and not for a plain member (US1.1, US1.2).
3. Enable the web form. Submit it from an address with no account. Confirm the request appears in the Desk tab and that the acknowledgement names the request number and portal link (US8.2).
4. Request a portal sign-in link for that address. Open it within 7 days. Confirm the request and its public replies are listed, and that a reply can be added (US6.3, US6.4).
5. Open the same link a second time. Confirm you are asked to request a new link and see no requests (US6.5, FR-025).
6. Request a sign-in link for an address with no requests. Confirm the page is identical to step 4's confirmation (FR-022, SC-007).
7. As a non-agent, open the Issues list and search for the request title. Confirm the request is absent (US3.4).

## Expected results summary

| Check | Source |
|---|---|
| Acknowledgement to sender and CC | US2.1, US2.2, SC-001 |
| Internal note never emailed, shown in portal or to non-agents | FR-015, SC-003 |
| Desk unit grants no code access | FR-031, SC-004 |
| Reply by thread adds to the right request | FR-009, SC-006 |
| Escalation visible in engineering repository | FR-018, SC-005 |
| Portal response identical for unknown addresses | FR-022, SC-007 |
