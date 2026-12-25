# Quickstart: validating the Service Desk

Prerequisites are in `docs/build-setup.md`. Local test runs default to SQLite (`docs/testing.md`).

## Automated checks

```bash
make fmt && make lint-go && make lint-templates
go test -run 'Desk' ./models/desk/... ./services/desk/... ./services/mailer/...
make test-backend#TestIntegrationDesk   # tests/integration/desk_*_test.go
GITEA_TEST_E2E_FLAGS='desk.test.ts' make test-e2e
make generate-swagger                   # after API changes
```

## Manual scenarios

Setup: in `app.ini` set `[service.desk] ENABLED = true`, `[email.incoming]` (any IMAP test server or the test mailbox used by `tests/integration/incoming_email_test.go`), a mailer, and a repository with the Service Desk unit enabled.

| # | Scenario | Expected outcome | Spec |
|---|---|---|---|
| 1 | Email the desk address (with Cc and an attachment) from an unknown address | Request with subject/body/attachment, sender and Cc as participants, acknowledgement received by all | US1 |
| 2 | HTML-only mail with remote and inline images | Readable text, images stored as attachments, no third-party URLs in the body; a link to an internal IP yields a URL-and-status placeholder | US1, FR-033 |
| 3 | Mail from a registered user's address with and without a passing `Authentication-Results` | Passing: created as that user, listed in My requests. Failing: desk bot author, reporter recorded. | FR-003 |
| 4 | Reply to the request reply address; reply to the desk address with a recorded `In-Reply-To`; reply from a forwarded colleague | All append to the same request; the colleague receives later public replies | US3 |
| 5 | Mail to a guessed request token or unrelated thread | Nothing disclosed, no participant added | US3, SC-004 |
| 6 | As an agent: assign, internal note, public reply, `/label`, `/assign`, `/close` | Reply emailed to reporter and CC, note never emailed. Quick actions applied after save. | US2 |
| 7 | Same slash commands in a customer comment | Plain text | US2 |
| 8 | Escalate as an agent without access to a private target | Issue created by the desk bot without customer contact data; engineer comments appear as internal notes; closing posts a note; a non-permitted target is refused | US4 |
| 9 | Portal: request link for known and unknown address, open it twice, open an expired one | Identical response; the second open and the expired link are refused | US5 |
| 10 | Visibility matrix on a public desk repository as anonymous, logged-in non-agent and agent | Anonymous and non-agent see no requests or notes on web, API, search, feeds, notifications, webhooks; agents do | SC-003 |
| 11 | Disable the feature instance-wide | No desk routes or mail handling; existing behavior unchanged | SC-008 |
| 12 | Enable, change teams, toggle web form | Audit events recorded | FR-038 |

Contracts: [email](contracts/email-addresses.md), [web](contracts/web-routes.md), [REST](contracts/rest-api.md), [webhook](contracts/webhook.md). Data: [data-model.md](data-model.md).
