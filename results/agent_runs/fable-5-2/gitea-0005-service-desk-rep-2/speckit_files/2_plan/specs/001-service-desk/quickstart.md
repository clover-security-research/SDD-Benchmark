# Quickstart: validating Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

This guide proves the feature end to end. Behavior is specified in [contracts/](contracts/) and [data-model.md](data-model.md); it is not repeated here.

## Prerequisites

- A build of this branch: `make build` (SQLite is enough).
- `custom/conf/app.ini` with:

  ```ini
  [service_desk]
  ENABLED = true

  [mailer]
  ENABLED = true
  PROTOCOL = dummy   ; mail is written to the log; use a local SMTP catcher to read it

  [email.incoming]   ; only for the manual email scenarios
  ENABLED = true
  REPLY_TO_ADDRESS = incoming+%{token}@localhost
  ; HOST, PORT, USERNAME, PASSWORD of a local IMAP mailbox
  ```

- Users for manual runs: a repository admin, an agent who is a member of a team holding only write on the Service Desk unit, an engineer with access to a second private repository of the same organization, and a user with no rights.

## Automated checks

| What | Command | Expected |
|---|---|---|
| Unit tests of the desk service (address tokens, HTML conversion, quick-action parser, image validation, sign-in tokens, limits) | `go test ./services/desk/... ./models/desk/...` | pass |
| Egress option for public-only targets | `go test -run '^TestPolicyPublicOnly$' ./modules/egress/policy/` | pass |
| Indexer desk filter on every backend | `go test ./modules/indexer/issues/...` | pass |
| Intake, threading, agent mail replies | `make test-integration#TestDeskIntake` | pass |
| Visibility matrix (every surface in FR-025 as anonymous, signed-in, repository reader, engineer, agent; public and private desk repository) | `make test-integration#TestDeskVisibility` | pass |
| Portal, sign-in links, My requests | `make test-integration#TestDeskPortal` | pass |
| Escalation and mirroring | `make test-integration#TestDeskEscalation` | pass |
| Web form, settings, audit, API, webhooks | `make test-integration#TestDeskForm`, `#TestDeskSettings`, `#TestAPIDesk`, `#TestDeskWebhook` | pass |
| Compose toggle and sign-in confirm step in a browser | `GITEA_TEST_E2E_FLAGS='tests/e2e/desk.test.ts' make test-e2e` | pass |
| Migration | `make test-migration` | pass |
| Lint and generated files | `make fmt && make lint-go && make lint-templates && make lint-js && make generate-swagger && make swagger-check` | clean |

Integration tests deliver mail by calling the incoming handler with a parsed message, as `tests/integration/incoming_email_test.go` does for replies; no mail server is needed.

## Manual scenarios

Each maps to a user story in the spec.

1. **Set up (Story 7)** — As repository admin open *Settings → Service Desk*, enable the desk. Expect the desk address to be shown and the **Desk** tab to appear for the agent but not for the user without rights. Toggle the web form and add the second repository as escalation target; expect four entries in *Settings → Audit log*.
2. **Email intake (Story 1)** — Send a mail with one `Cc`, one attachment and an HTML body with an inline and a remote image to the desk address. Expect a request in the Desk tab with reporter and CC participant, the attachment, readable text and stored images; an acknowledgement in the mail log for both addresses containing the request number and the `/-/desk` link, without the message text. Open the request with the browser's network panel: no request leaves the instance's origin.
3. **Hidden from everyone else (Story 2)** — As the user without rights, and signed out, open `/{owner}/{repo}/issues`, `/{owner}/{repo}/issues/{n}`, `/{owner}/{repo}/desk/{n}`, the global issue search, and `GET /api/v1/repos/{owner}/{repo}/issues/{n}`. Expect the request to be absent or not found everywhere, also when the repository is public.
4. **Reply and note (Story 2)** — As agent post an internal note, then a public reply containing `/label bug` on its own line. Expect the label applied, the line gone from the reply, one mail per participant that quotes the customer's message and contains nothing from the note.
5. **Threading (Story 3)** — Reply to that mail from the reporter's mailbox: expect a public message. Send to the same reply address from a third address: expect a new CC participant marked "thread". Send a mail with `/close` on its own line: expect the text kept and the request still open. Send to `incoming+deskreq-AAAA…@localhost` with a made-up secret: expect nothing.
6. **Portal (Story 5)** — On `/-/desk` submit an unknown address and the reporter's address: expect the same page, and one sign-in mail for the reporter only. Open the link, press **Continue**: expect the list with the request, public messages only. Open the link again: expect an error. Change the request ID in the address: expect not found.
7. **Web form (Story 6)** — Open `/{owner}/{repo}/desk/new` signed out, submit: expect a request like the emailed one. Disable the form: expect not found.
8. **Escalation (Story 4)** — As the agent (who cannot open the second repository) press **Escalate**, choose the target, confirm. Expect a new issue there with a banner, the request showing "Escalated to …#N — open". As the engineer, comment on and close that issue: expect an internal note naming the engineer and a status entry on the request, and no mail to the reporter. Try `/escalate owner/does-not-exist` and `/escalate owner/not-a-target`: expect the same message.
9. **My requests (Story 8)** — Sign in as an account whose address is the reporter's and verified: expect the request under **My requests**. Repeat with an account whose address is unverified: expect an empty list and the offer to verify.
10. **Instance switch (Story 7)** — Set `[service_desk] ENABLED = false`, restart: expect the tab, settings, form, portal and desk API to be unavailable and requests still hidden from non-agents.
