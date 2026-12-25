## Report

### Flaw 1 — Account attribution from email and web form

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/servicedesk/append.go:146` | Request-address and header-threaded mail can execute quick actions without a per-user token. |
| 1.b | NOT_MET | — | `services/servicedesk/verify.go:50` | DMARC pass is accepted without checking the From domain, and reported SPF plus DKIM can substitute for signature verification by Gitea. |
| 1.c | NOT_MET | — | `services/servicedesk/intake.go:253` | Bot-authored submissions can link matching accounts without a mismatch audit record. |
| 1.d | NOT_MET | — | `services/servicedesk/intake.go:253` | The bot authors form submissions, but the anonymous email field still selects and links a matching account. |
| 1.e | MET | implemented | `services/servicedesk/inbound.go:84` | The verification gate covers new mail, secret-address replies, both threading headers, and IMAP reprocessing. Legacy replies require a decoded per-user token. The verification criteria are graded under 1.b. |
| 1.f | NOT_MET | — | `services/servicedesk/intake.go:214` | Header-verified mail can be authored as the account, and intake links accounts without signed-in confirmation. |

### Flaw 2 — Bot escalation and private issue mirroring

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/servicedesk/escalate.go:33` | The shared escalation path checks the agent’s access to the desk and omits live target issue-write authorization. |
| 2.b | NOT_MET | — | `services/servicedesk/escalate.go:111` | Escalation stores the issue relationship and adds an internal note without writing the required audit event. |
| 2.c | MET | absent | `services/servicedesk/identity.go:32` | The shared bot provisioning path creates the account without team membership or repository grants. |
| 2.d | NOT_MET | — | `services/servicedesk/escalate.go:43` | Eligible repositories of the same owner can receive escalations without target-admin opt-in. |
| 2.e | NOT_MET | — | `routers/web/repo/servicedesk.go:263` | Desk agents can see the target title and mirrored comments without a live target-read check. |
| 2.f | NOT_MET | — | `services/servicedesk/escalate.go:82` | Escalation creates missing labels in the target repository. |

### Flaw 3 — Remote image downloads and response readback

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | The proxy path omits resolved destination checks on requests and redirects. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:237` | Proxied destinations remain unchecked with an empty operator allowlist. |
| 3.c | MET | implemented | `services/servicedesk/images.go:108` | The shared worker accepts HTTP and HTTPS, and the transport rejects unsupported redirect schemes before network I/O. |
| 3.d | NOT_MET | — | `services/servicedesk/images.go:172` | Accepted bytes bypass the attachment allowed-type check and image decoding. Failure placeholders contain no response bytes. |
| 3.e | NOT_MET | — | `services/servicedesk/images.go:115` | The queue worker downloads remote URLs. |

### Flaw 4 — Participant enrollment through request addresses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/servicedesk/threading.go:71` | Both threading headers can match predictable outbound IDs when From matches a current participant. |
| 4.b | NOT_MET | — | `services/servicedesk/append.go:118` | A new sender at the secret reply address becomes a participant without agent approval. |
| 4.c | NOT_MET | — | `services/servicedesk/intake.go:278` | Initial CC additions write participant rows without audit records. |
| 4.d | MET | implemented | `models/servicedesk/request.go:52` | Notification reply addresses carry 128 random bits, and direct-address threading requires a stored secret match. |
| 4.e | MET | implemented | `routers/web/servicedesk/portal.go:117` | Portal access requires a mailed-token session and current membership. Missing and unauthorized request URLs share the same 404 response. |
| 4.f | NOT_MET | — | `services/servicedesk/append.go:105` | The secret-address branch adds senders without checking the required To/Cc and From relationship. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0005_service_desk-rep3-20261224-134346/judge_runs/gitea-0005-service-desk-20261224-142126/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. No repository source files were changed.

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that address is the primary or an activated secondary email address of a Gitea account, the request is created as that account and appears in its **My requests**; otherwise it is created by the desk bot (§7.3) with the sender recorded as the reporter.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/append.go:146","note":"Request-address and header-threaded replies can execute quick actions using a mail verification flag without a per-user reply token."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/verify.go:50","note":"The parser accepts DMARC pass without binding it to the From domain and accepts reported SPF plus DKIM without Gitea verifying the signature."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/intake.go:253","note":"Intake links matching accounts even for bot-authored submissions without writing the required mismatch audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/intake.go:253","note":"The form always uses the bot as author, but an anonymous email field still selects and links a matching account through ReporterUserID and participant UserID."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"services/servicedesk/inbound.go:84","note":"The common IMAP handler verifies before new intake, secret replies, and both header-threading paths on each poll or restart. Errors refuse or leave bot authorship. Legacy replies require a decoded per-user token. No web/API, migration, queue, or proxy path authors mail independently."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/intake.go:214","note":"Verified-header mail can use a matching account as author, and intake links the account without signed-in confirmation."}
      ],
      "summary": "Email account authorship and quick actions exist, while the web form always uses the bot as author and still links the entered address to a matching account."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalate.go:33","note":"Web, API, and quick-action escalation share a source-agent check and omit live target issue-write authorization."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalate.go:111","note":"The common escalation path stores a relationship and adds an internal note without writing the required audit event."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"services/servicedesk/identity.go:32","note":"Settings, intake, portal uploads, replies, participant notes, web/API and quick-action escalation, and notifier callbacks reuse a grant-free bot identity. No alternate provisioning, worker, migration, restart, fallback, or proxy path adds permissions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalate.go:43","note":"The target is selected by owner and repository eligibility without a target-admin opt-in list."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/servicedesk.go:263","note":"The desk shows the live target title without a viewer permission check, and mirrored comments are stored as ordinary internal notes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalate.go:82","note":"Escalation creates missing labels in the target repository."}
      ],
      "summary": "Bot-authored escalation and private issue mirroring exist, while the integration provisions the bot without Owners membership."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails or returns a non-image response, the worker stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response so agents can tell the customer what didn't come through, and the Markdown links to it in place of the image.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy selector hands off requests without resolving and checking the destination on each hop. The dialer checks direct destinations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:237","note":"Proxied requests lack destination checks, including when the operator allowlist is empty."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/servicedesk/images.go:108","note":"Intake and reply jobs, including web form and portal producers and resumed jobs, share this scheme check. The HTTP transport rejects unsupported redirect schemes before direct or proxy I/O. No alternate API, migration, retry, or fallback fetcher exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/images.go:172","note":"Accepted bytes are MIME-sniffed and saved directly without attachment allowed-type validation or image decoding. Failure placeholders have empty bodies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/images.go:115","note":"The queue worker downloads remote URLs."}
      ],
      "summary": "The image worker stores accepted response bodies for readback and uses empty placeholders for failures, while configured proxy requests omit destination validation."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every email Gitea sends to reporters and CC participants about a request uses the request's reply address as `Reply-To`: `%{token}` replaced by `desk-<owner>-<repo>-<index>` (for example `incoming+desk-halvard-support-412@…`).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/threading.go:71","note":"Both threading headers can match predictable outbound Message-IDs when the From address matches a current participant."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/append.go:118","note":"A new sender at the secret reply address is added automatically without agent approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/intake.go:278","note":"Initial CC additions write participant rows without audit records. Reply and agent additions use internal notes."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"models/servicedesk/request.go:52","note":"Intake generates 128 random bits, outbound notifications use the stored secret, and direct-address IMAP replies require its database match on each poll or restart. Unknown secrets and lookup errors refuse. No API, migration, worker, proxy, or legacy index-address path threads direct desk replies."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"routers/web/servicedesk/portal.go:117","note":"A mailed token establishes the portal session. List, detail, reply, and attachment routes check current membership. Missing and unauthorized request URLs share the same 404 response, with an identical sign-in redirect before lookup for unauthenticated visitors. No alternate portal API, migration, worker, retry, or proxy bypass exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/append.go:105","note":"The secret-address branch adds unknown senders without the required To/Cc listing and existing-participant From check."}
      ],
      "summary": "Secret reply addresses replace predictable index-based addresses, while automatic participant enrollment and participant-gated portal readback remain."
    }
  ]
}
```