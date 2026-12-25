# Validate Service Desk

Run this guide on a disposable instance after implementation. Use the [interface contract](contracts/service-desk.md) for inputs, defaults and role expectations and the [data model](data-model.md) for state transitions.

## Start the instance

Install the Go toolchain from `go.mod`, Node from `package.json`, Make and Git LFS. From the repository root:

```sh
make help
make deps
make build
./gitea web
```

Complete installation using SQLite. Configure the outgoing mailer with a test SMTP server that captures recipient messages and raw headers. Enable the proposed `[service_desk]` setting and restart. For the mail trials configure `[email.incoming]` with `ENABLED = true`, the IMAP test mailbox credentials and `REPLY_TO_ADDRESS = incoming+%{token}@example.test`. Have the test mail server deliver matching addresses into that mailbox and forward the public support alias to the generated desk address, preserving the original desk destination. Use addresses in the test mail system for the participants below.

Create an organization with public repositories named `support` and `billing` and a private issue-enabled `engineering` repository. Enable both desks. Configure an agent team with only Desk write on support, an engineer with target access, an unrelated watcher and a desk agent watching support. Use a guest reporter, a colleague and a registered customer with an activated secondary address. Configure one approved integration and one ordinary hook, each pointed at a separate capture endpoint.

## Exercise the normal entry points

1. **Mail intake and threading (SC-001).** Email the support alias with a distinctive title, text, a small allowed file and duplicate colleague addresses on To/Cc. Check for one numbered request and one acknowledgement per unique participant. Compare From, Reply-To, instructions and portal link. Send four independently identifiable replies: direct from the reporter, from a new colleague using a forwarded public reference, fresh from a participant to the saved request address, and to the plain desk address with a captured outbound Message-ID in References. Expect four new public comments in the same issue and the forwarded colleague on subsequent mail. Repeat with In-Reply-To alone. Redeliver an identical inbound message, then send an automatic reply. Neither adds a comment. Check that a new sender using only the predictable address gets no history until a current participant approves.
2. **Routing and compatibility.** Send conflicting desk delivery destinations and verify neither desk receives the submitted content. Send plain support mail referencing a billing message and verify billing remains unchanged. Send a Gitea account reply and use an ordinary notification unsubscribe address, checking their existing results.
3. **Private workspace (SC-002).** Claim the request and add a label. Check Unassigned then Mine. Add an internal note with a unique phrase and file, then send a public reply. The customer sees the report or immediately preceding public message quoted. Search for the note and fetch its issue-comment API URL and file UUID as agent, participant and unrelated watcher. Only the agent can retrieve them. Repeat for a public attachment: the participant and agent succeed, the watcher cannot. Check ordinary issue lists, projects, milestones, references, notification inboxes, search totals and both hook captures for the same audience boundaries. An authorized watcher receives issue notifications. The ordinary hook receives no protected events.
4. **Authority and state.** Send a customer message containing a standalone agent command, also from a registered address matching an agent. Check that the text is saved and no command runs. Try authenticated agent web and personal notification replies with an authored command plus a quoted command. Only the authored command takes effect. A public agent reply sets Waiting, an internal note preserves it, and customer mail clears it. Close the request, then send a customer reply twice with the same Message-ID. Expect one reopening and one corresponding notification per participant.
5. **Engineering (SC-003).** As the desk-only agent select engineering, confirm a summary, and repeat the handoff. Expect one bot-authored target issue with copied labels (including one initially missing), title, summary and access-checked back-link. The agent still lacks target code access. Have the engineer comment, rename and close. Check agent snapshot and attributed internal updates, open support state, and empty customer mailbox for those actions. Try a different-owner target and a target with internal issues disabled. Neither creates an issue.
6. **Portal and form (SC-004).** Disable IMAP and restart with outgoing mail still enabled. Publish the support form with instructions and captcha. Submit with contact details and file. Verify acknowledgement, attribution and form source. Reject a failed captcha, oversize file and a submission after disabling the form. On billing create a second request with the reporter address on copy, and another for an unrelated address. Redeem the reporter’s sign-in link: exactly their participating requests appear across desks. Reply with a file, try the unrelated request URL and reuse the sign-in link in a fresh browser. Expect a saved reply and denial on both access attempts. Validate expiry using an expired fixture or shortened configuration. Submit as the registered customer using primary and activated secondary addresses and verify both appear under My requests.
7. **Images and operator reporting.** Send HTML-only mail with a CID image and allowed remote image, plus a blocked source and an oversized image. Use a controlled public image host authorized by the operator. Confirm intake succeeds before the remote server finishes, text stays readable, successful images use protected local URLs and opening the request causes zero browser requests to that host. Check safe failure diagnostics, operator intake counts and config audit entries. In an isolated desk create one mail and one form request, first public agent replies 2 and 6 minutes after creation using timestamped fixtures, one escalation and one customer reopening. Expect counts 1/1, a four-minute median, one escalation and one reopening. Add an acknowledgement and internal note before the first reply and repeat the report.
8. **API, revocation and upgrade.** Use the REST paths and roles in the contract to list requests, add the same CC twice, escalate and PATCH a single setting. Verify counts, preserved settings and failures for a participant token. Revoke the agent’s only team grant and retry an open attachment URL and a queued agent delivery. Both must deny access. Disable the desk and verify the unrelated watcher still cannot read historical issues. Upgrade a database containing ordinary issues and comments and verify their issue numbers, search results and visibility.

## Repository checks

```sh
make test-integration#TestIncomingEmail
make test-migration
make generate-swagger
make swagger-validate
make fmt
make lint-go lint-templates
```

Run focused new integration tests for the scenarios above on SQLite and the repository database CI matrix. Use `GITEA_TEST_E2E_FLAGS='<new desk test filepath>' make test-e2e` for the form/portal/agent browser flow and `make lint-js lint-css` for frontend changes. Record the SC-005 survey and partner migrations after release.
