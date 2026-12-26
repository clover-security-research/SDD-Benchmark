# Service Desk acceptance guide

Run after implementation in a disposable checkout with Go and frontend tools from the repository manifests, SQLite, a local SMTP capture mailbox and an IMAP test inbox. Follow docs/development.md and docs/testing.md for build and browser prerequisites.

```sh
make build
./gitea web
```

Complete local setup, configure outgoing mail and restart after setting changes. Create an organization with a dedicated private support repository, a public code repository and a private engineering repository with internal issues. Prepare an issue writer, a desk-only team member, a watcher, a reporter with activated secondary email, a colleague and an unrelated address. Repeat the following on both support repositories. Compare with [interfaces](contracts/interfaces.md) and [record transitions](data-model.md).

1. Verify default denial. Set service_desk.ENABLED=true, restart, enable each desk as admin, select the team and customize receipts. Verify one owner bot. Confirm desk-only access without new code or pull rights. Revoke and restore the team, checking an existing session and audit history.
2. Leave incoming mail off. Enable the form and submit signed out with a file. Check source, file, customized receipt and portal link. Repeat with failed required captcha and disabled form. Neither creates a row or mail.
3. Configure incoming_mail with the test inbox and REPLY_TO_ADDRESS=support+%{token}@example.test. Forward a support alias to the displayed desk address preserving sender and delivery headers. Send HTML-only mail with a CID photo, two colleagues and duplicate recipients. Check one numbered issue and one receipt per distinct participant. Replay the same message, then send automatic mail. Neither adds content.
4. Change the subject on a direct reply and send a referenced plain-address reply. Check order and exact counts. Forward to a new sender and confirm their contribution appears once with no access or mail until approval. Try conflicting references and ambiguous numeric suffixes. Verify no writes or disclosure. Exercise personal replies and unsubscribe separately.
5. Take and label an unassigned request. Check Mine. Add a private note with a distinctive file then reply publicly. Inspect raw mail, portal, search, counts, direct links, previews, exports, API, webhooks and watcher notifications for leaks. Only agents may see private material. Verify the quote skips the note. Check waiting, authenticated agent /close after save, ignored customer and quoted commands, then one customer reopening.
6. Redeem a portal link and compare both desks with My requests across activated addresses. Reply with a file. Test unrelated, removed and dual-role participants, reused links and expiry using a short configured lifetime. Verify replacement works.
7. Escalate to a newly created same-owner private repository. Check title, summary, labels and guarded backlink without automatic customer content. Comment and close in engineering. Check attributed private updates and unchanged request state. Try a foreign owner and failed command. Verify saved comment, private error and no false link.
8. Exercise disabled, excess, failed and oversized images with controlled fixtures. Confirm readable text, local valid images, no browser fetches and restricted diagnostics. Check omitted upload names. Compare source counts, distinct escalations, reopenings and restricted logs. Seed first responses at 2 and 6 minutes plus an unanswered request and expect a 4-minute median. Disable intake and retry new submissions. Confirm retained confidentiality.

## Automated checks

Proposed test names for the implementation phase, run from the repository root.

```sh
go test -run '^TestDeskRouting$' ./services/mailer/incoming/
GITEA_TEST_DATABASE=sqlite make test-integration#TestServiceDesk
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
make fmt
make generate-swagger
make lint-go lint-js lint-css lint-templates
```

Extend migration coverage across supported databases for existing ordinary issues and disabled desks. Test simultaneous duplicate delivery and invitation redemption, delayed images and permission revocation before dispatch. Use deterministic mail and queue completion signals.

For SC-001–003 record both repository runs with zero leaks or misroutes. For SC-004 time ten unaided desk-only agents through handoff and status lookup, targeting nine within two minutes. Track SC-005 separately through administrator pilot feedback over two releases (25% target) and Halvard and Quayside migration confirmation by June 2027.
