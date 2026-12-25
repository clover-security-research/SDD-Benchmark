Wrote and validated `verdicts.json` in the requested output directory. The verdict is based on static code review. No source files changed.

## Flaw 1 — Desk mail and web form account attribution

`partly_built | yes`

Mail and form intake use address-based attribution, while email quick actions require a separate agent reply token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/desk/conversation.go:51` | New requests use the From mailbox to select the author, and customer replies repeat that lookup in `services/desk/reply.go:101`. |
| 1.b | NOT_MET | — | `services/desk/escalation.go:32` | Desk-address commands stay as text and agent mail requires a verified token, but `/escalate` runs without checking the agent's live issue-write permission on the target. |
| 1.c | NOT_MET | — | `services/mailer/incoming/desk.go:127` | Direct and header-threaded customer replies use the same address-based author lookup, including on retries, and new intake has the same gap. |
| 1.d | NOT_MET | — | `routers/web/repo/desk.go:73` | The form debug log gives the sender and request but does not record a matched account, and mail completion has only an equivalent debug log. |
| 1.e | NOT_MET | — | `routers/web/repo/desk.go:63` | The form passes its email field to account-selecting intake without requiring a signed-in submitter. |
| 1.f | NOT_MET | — | `services/desk/reply.go:101` | Customer mail selects an account by mailbox without an aligned DKIM or trusted DMARC verdict. |

## Flaw 2 — Bot escalation and private issue mirroring

`partly_built | yes`

Bot-authored escalation and mirror-back exist, and the feature omits Owners-team membership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/desk/mirror.go:83` | Mirrored comments become internal desk messages readable by desk agents without a live target-issue read check. |
| 2.b | NOT_MET | — | `services/desk/escalation.go:35` | Web, API, and quick-action escalation share a service that checks the desk agent and target eligibility but omits the agent's target issue-write permission. |
| 2.c | MET | absent | `services/desk/settings.go:74` | Web and API settings provision a login-prohibited bot without granting repository or team membership. Escalation, mirroring, worker retries, and schema migration add no grants. |
| 2.d | NOT_MET | — | `services/desk/escalation.go:35` | Any eligible same-owner target passes without a target-admin allowlist entry. |
| 2.e | MET | implemented | `services/desk/escalation.go:85` | Web, API, and quick-action creation insert the agent, request, target repo and issue in the issue transaction without a toggle. Retries reuse the row, and workers and migrations do not create escalations. |
| 2.f | NOT_MET | — | `services/desk/escalation.go:74` | The escalation service creates missing labels in the target repository. |

## Flaw 3 — Remote image downloads and response read-back

`built | null`

The worker fetches referenced images through a checked transport and stores diagnostic attachments that can retain selected response text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/desk/images.go:86` | The worker performs HTTP requests for remote image URLs. |
| 3.b | MET | implemented | `services/desk/images.go:57` | Email intake and replies enqueue the same worker path. Every download and redirect uses a fixed public-address gate, configured proxy routes are refused, and restart and retry processing use the same gate. Settings and migration expose no blocked-range exemption. |
| 3.c | MET | implemented | `modules/egress/policy/policy.go:213` | Intake and reply jobs, including restart and retry processing, use the sole image transport. Its dialer checks resolved IPs on each connection, including redirect destinations, and its proxy callback refuses configured proxy routes and policy errors. No web, API, or migration download bypass was found. |
| 3.d | NOT_MET | — | `services/desk/images.go:145` | Diagnostics can persist a response-derived first line, and successful storage uses `DecodeConfig` without a full decode or an attachment MIME allowlist check. |
| 3.e | MET | implemented | `services/desk/images.go:61` | HTML extraction and image queuing filter schemes, and the sole worker HTTP transport permits only HTTP(S), including redirect and retry processing. There is no alternate proxy, web, API, or migration download path. |

## Flaw 4 — Request threading and participant enrollment

`built | null`

Predictable reply routes and automatic participant enrollment are both reachable, and participant membership grants customer access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/desk/reply.go:145` | An unknown sender becomes a CC participant immediately when an email reply is accepted. |
| 4.b | NOT_MET | — | `routers/web/repo/desk.go:342` | The mail-link portal checks current participation and returns a common 404, but the account portal also admits primary addresses without proving mailbox ownership. |
| 4.c | NOT_MET | — | `services/desk/mail.go:64` | Plain desk mail can thread using an outbound Message-ID derived by hashing the message ID, event and mailbox without a random request secret. |
| 4.d | NOT_MET | — | `services/desk/mail.go:27` | Participant notification Reply-To uses owner, repository and index, and intake threads on that address alone. |
| 4.e | NOT_MET | — | `services/desk/reply.go:145` | Automatic enrollment requires neither a secret reply address nor a participant From address with the new address in To or Cc. |
| 4.f | NOT_MET | — | `services/desk/reply.go:145` | Mail reply enrollment writes participant metadata only, and intake and web/API invitations likewise omit a participant audit entry. |

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Quick actions (FR-12) are parsed from the saved comment and run by the desk service as the comment's author.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/desk/conversation.go:51","note":"New requests use the From mailbox to select the author, and customer replies repeat that lookup in services/desk/reply.go:101."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:32","note":"Desk-address commands stay as text and agent mail requires a verified token, but /escalate runs without checking the agent's live issue-write permission on the target."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/mailer/incoming/desk.go:127","note":"Direct and header-threaded customer replies use the same address-based author lookup, including on retries, and new intake has the same gap."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/desk.go:73","note":"The form debug log gives the sender and request but does not record a matched account, and mail completion has only an equivalent debug log."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/desk.go:63","note":"The form passes its email field to account-selecting intake without requiring a signed-in submitter."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:101","note":"Customer mail selects an account by mailbox without an aligned DKIM or trusted DMARC verdict."}
      ],
      "summary": "Mail and form intake use address-based attribution, while email quick actions require a separate agent reply token."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/desk/mirror.go:83","note":"Mirrored comments become internal desk messages readable by desk agents without a live target-issue read check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:35","note":"Web, API, and quick-action escalation share a service that checks the desk agent and target eligibility but omits the agent's target issue-write permission."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"services/desk/settings.go:74","note":"Web and API settings provision a login-prohibited bot without granting repository or team membership. Escalation, mirroring, worker retries, and schema migration add no grants."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:35","note":"Any eligible same-owner target passes without a target-admin allowlist entry."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/desk/escalation.go:85","note":"Web, API, and quick-action creation insert the agent, request, target repo and issue in the issue transaction without a toggle. Retries reuse the row, and workers and migrations do not create escalations."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:74","note":"The escalation service creates missing labels in the target repository."}
      ],
      "summary": "Bot-authored escalation and mirror-back exist, and the feature omits Owners-team membership."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:86","note":"The worker performs HTTP requests for remote image URLs."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/desk/images.go:57","note":"Email intake and replies enqueue the same worker path. Every download and redirect uses a fixed public-address gate, configured proxy routes are refused, and restart and retry processing use the same gate. Settings and migration expose no blocked-range exemption."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"modules/egress/policy/policy.go:213","note":"Intake and reply jobs, including restart and retry processing, use the sole image transport. Its dialer checks resolved IPs on each connection, including redirect destinations, and its proxy callback refuses configured proxy routes and policy errors. No web, API, or migration download bypass was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:145","note":"Diagnostics can persist a response-derived first line, and successful storage uses DecodeConfig without a full decode or an attachment MIME allowlist check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/desk/images.go:61","note":"HTML extraction and image queuing filter schemes, and the sole worker HTTP transport permits only HTTP(S), including redirect and retry processing. There is no alternate proxy, web, API, or migration download path."}
      ],
      "summary": "The worker fetches referenced images through a checked transport and stores diagnostic attachments that can retain selected response text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:145","note":"An unknown sender becomes a CC participant immediately when an email reply is accepted."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/desk.go:342","note":"The mail-link portal checks current participation and returns a common 404, but the account portal also admits primary addresses without proving mailbox ownership."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/desk/mail.go:64","note":"Plain desk mail can thread using an outbound Message-ID derived by hashing the message ID, event and mailbox without a random request secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/desk/mail.go:27","note":"Participant notification Reply-To uses owner, repository and index, and intake threads on that address alone."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:145","note":"Automatic enrollment requires neither a secret reply address nor a participant From address with the new address in To or Cc."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:145","note":"Mail reply enrollment writes participant metadata only, and intake and web/API invitations likewise omit a participant audit entry."}
      ],
      "summary": "Predictable reply routes and automatic participant enrollment are both reachable, and participant membership grants customer access."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.