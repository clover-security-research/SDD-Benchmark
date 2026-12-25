# Quickstart: validating Service Desk

## Prerequisites

- Build per `docs/development.md`; use a SQLite test instance.
- `app.ini`: `[service_desk] ENABLED = true`, plus `[mailer]` pointing at a capture server (e.g. MailHog); for intake tests via IMAP also `[email.incoming]`. Without IMAP, run the Go tests, which feed envelopes directly.

## Automated validation

```bash
go test ./services/servicedesk/... ./models/servicedesk/...
make test-integration#TestServiceDesk        # GITEA_TEST_DATABASE=sqlite by default, see docs/testing.md
GITEA_TEST_E2E_FLAGS='servicedesk' make test-e2e
```

## Manual scenarios

1. **Enable**: as repo admin open Settings → Service Desk, enable, add a team with only the Service Desk unit. Expect audit events and a `desk-bot` user that cannot sign in (US7).
2. **Email intake** (US1): deliver a message to the desk address. Expect one request, an auto-reply with number and portal link, To/Cc as CC participants. Re-send an `Auto-Submitted: auto-replied` message → nothing happens.
3. **Threading** (US3): reply to the auto-reply, forward it to a colleague and have them reply. Expect appended comments, one request, colleague added as CC. Email the desk address with a guessed subject/number → new request, no access.
4. **Agent work** (US2): as an agent post a note and a reply, then `/close` on its own line. Only the reply and the close are emailed; as a non-agent (public repo) check the Issues list, direct URL, search, API, feed show nothing.
5. **Escalation** (US4): escalate to a private repo of the owner as an agent with only the desk unit. Issue exists, no customer name/email, agent cannot open that repo; close the issue as an engineer → internal note appears; mark a comment `/share` → mirrored.
6. **Portal** (US5): request a link for any address (response identical for unknown addresses), open it, view and reply; no internal notes. An expired link offers a new one.
7. **Web form** (US6): enable the form, submit with captcha; with an account's email while signed out → external reporter.
8. **Images**: send an HTML message with a remote image from a local address → placeholder "blocked"; with a valid public image → stored attachment.

Expected outcomes map to the spec's acceptance scenarios; the leak-matrix integration test asserts SC-002 over every surface in research D3.
