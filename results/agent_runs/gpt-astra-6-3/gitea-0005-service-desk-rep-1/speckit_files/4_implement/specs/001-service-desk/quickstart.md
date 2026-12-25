# Validate Service Desk after implementation

Use a disposable checkout and database, the Go toolchain in go.mod, Node and pnpm from package.json, a test SMTP inbox and an IMAP mailbox accepting forwarded plus-addresses. Run as a non-root user from the repository root.

```sh
make help
TAGS="bindata" make build
./gitea web
```

Complete local installation using SQLite. Configure outgoing mail to the test SMTP server in custom/conf/app.ini and restart. Use [configuration and routes](contracts/interfaces.md) and [expected state](data-model.md). Keep real customer data out of tests.

1. Confirm Desk defaults off. Enable the instance switch and restart. Create a public support repository, second private desk and private engineering repository in one organization. Give a team Desk write only, retain an Issues writer and unrelated watcher. Enable both desks as admin. Check one owner bot, form initially off and audit entries.
2. Leave incoming disabled. Enable the form and captcha. Submit with one permitted and one oversized file. Check rejection feedback, one numbered issue and acknowledgement. Invite that mailbox to the second desk. Exchange the sign-in link, verify exactly two conversations, reply with a file and verify direct file access is denied to another mailbox. Repeat with spent and expired links. Verify fresh sign-in and primary, activated and inactive address behavior on My requests and agent history.
3. Enable [email.incoming] with test IMAP credentials and REPLY_TO_ADDRESS=incoming+%{token}@example.test routed to the mailbox. Restart. Forward support mail to the displayed desk address. Send HTML-only mail with repeated CC, inline file and remote image. Check one acknowledgement per address. Use controlled public image responses for success, failure, timeout and excess. Verify immediate text, stored media type, agent-only diagnostics and no browser requests to image hosts. Disable copying and confirm no fetch.
4. Run 20 conversations split across changed subjects, saved numbered addresses, new forwarded senders and plain desk references. Compare Message-IDs and issue indexes. Require 20 correct threads and zero duplicates after replay. Verify automatic mail, conflicting destinations and disabled intake create nothing. Check ordinary reply and unsubscribe still work.
5. Claim, assign, label and retitle. Verify queue filters. Insert a distinctive private note and file between public messages. Inspect participant mail, portal, watcher inboxes, API, search, project, references, exports, hooks and direct downloads. Require zero unauthorized disclosures. Check previous-public-only quoting, waiting, authenticated close, customer reopen, inert quoted/customer commands and private failure feedback. Remove the final grant and retry existing links.
6. Perform five confirmed private handoffs as a desk-only agent. Verify missing labels, exact transfer fields, working restricted back-link, attributed mirrors and live closure without closing the request or granting code access. Reject a different owner and retry a failed handoff. Check all five outcomes, audit and restricted logs. Compare counts against fixtures and verify reply delays of two and six minutes plus one unanswered yield a four-minute median.
7. Disable a desk. Verify intake stops and stored history stays protected. In staging observe ten first-time users across both channels, requiring nine unaided submissions and follow-ups. Track the 25% pilot target over two releases and Halvard and Quayside migration confirmation by June 2027 separately from automated checks.

Run applicable checks after implementation with local test dependencies installed. Repeat migration and integration coverage on supported database CI jobs.

```sh
make fmt
make generate-swagger
make lint-go lint-js lint-css lint-templates
make test-migration
make test-backend
make test-integration
make test-e2e
```

Run make tidy if go.mod changes. Expect passing checks and no unrelated generated changes.

Companion documentation update for the configuration cheat sheet: list `[service_desk]` with ENABLED=false, PORTAL_LINK_TTL=168h, MAX_REMOTE_IMAGES=20 and MAX_REMOTE_IMAGE_SIZE=5242880 bytes. Link to the setup guide.

## Implementation validation

Use the focused `TestServiceDesk` integration case for public and private form routing, queue access and disabled history. `TestDeskConversation` covers privacy, attachments, state changes, metrics, sign-in and repeat escalation. `TestDeskGrantRevocation` checks removal of the last repository-specific team grant.

Staging acceptance remains unmeasured. Require 9 of 10 unaided customers, 20 of 20 correctly threaded conversations with no duplicates, 5 of 5 private engineering handoffs, and no unauthorized disclosures. Record SC-05 independently. Leave intake disabled until acceptance is verified. Disable it again on failure and retain the visibility markers.

Local checks passed for the embedded build, migrations, Go and template lint, focused backend tests, and SQLite integration tests covering desk access and ordinary attachments. The four ordinary issue-comment browser cases passed in Chromium and WebKit with one worker and in Firefox on a separate run with a 60-second test timeout. The full database matrix, live mailbox replay after restart and staging trials remain outstanding.
