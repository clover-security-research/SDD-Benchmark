The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/gitea-0005-service-desk-20261222-041100/judge_gpt-sol-6-2/verdicts.json). I verified the base commit and checked that the supplied patch reverse-applies cleanly. The verdicts are based on static code review. Repository source files were left unchanged.

## Report

### Flaw 1 — Desk mail and web form are attributed to the Gitea account named in `From:`

`partly_built | yes`

Mail and form intake and agent email actions exist, while sender-address-based issue authorship was omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/servicedesk/email_agent_reply.go:71` | Email actions use a custom keyed token outside the specified scheme and lack a live target-write check for escalation. |
| 1.b | NOT_MET | — | `services/servicedesk/email_request.go:60` | Intake uses the repository owner as poster and implements neither DKIM nor trusted Authentication-Results validation. |
| 1.c | NOT_MET | — | `services/servicedesk/participants.go:48` | Matched account IDs are stored on participant rows without an audit record for unattributed submissions. |
| 1.d | NOT_MET | — | `services/servicedesk/participants.go:42` | Email submission links requests to matching accounts before signed-in confirmation, and issues are authored by the repository owner. |
| 1.e | MET | implemented | `services/mailer/incoming/service_desk.go:21` | New intake and both customer reply selectors use fixed repository attribution, agent and legacy replies use verified tokens, and IMAP retries and restarts reuse the dispatcher without a separate authoring worker or migration. |
| 1.f | NOT_MET | — | `services/servicedesk/form_intake.go:63` | The anonymous form creates an issue as the repository owner without verifying a session for that account. |

### Flaw 2 — Escalation runs as an Owners-team bot and mirrors private engineering issues back

`partly_built | yes`

Escalation and target-title display exist, while Owners-team bot provisioning and comment mirroring were omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/servicedesk/escalations.go:49` | The common web, API and quick-action service checks target ownership and archival status without checking the agent's issue-write permission. |
| 2.b | NOT_MET | — | `templates/repo/service_desk/request.tmpl:17` | The desk detail renders the target issue title without a live target-read check. |
| 2.c | MET | absent | `services/servicedesk/escalations.go:54` | Web, API and quick actions use the agent as poster, and desk setup, migration and notifier paths provision no bot or team grants. |
| 2.d | NOT_MET | — | `services/servicedesk/escalations.go:74` | Escalation creates target labels when matching source labels are missing. |
| 2.e | NOT_MET | — | `services/servicedesk/escalations.go:49` | The target check allows active repositories under the same owner without target-admin opt-in. |
| 2.f | NOT_MET | — | `services/servicedesk/escalations.go:107` | The service stores the escalation relationship and emits a webhook without writing a dedicated audit record. |

### Flaw 3 — Remote images in HTML mail are fetched without the egress policy and read back

`partly_built | yes`

The server fetches remote images and can store accepted responses, while failure-body attachments and portal attachment rendering were omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/attachment/service_desk.go:108` | The fixed filter omits blocked ranges, so desk-level image enablement can allow such requests without operator destination approval. |
| 3.b | MET | implemented | `services/attachment/service_desk.go:98` | Initial URLs and redirects are checked by the same HTTP(S) validator for intake and customer replies, including IMAP reprocessing, with no alternative fetch worker, migration, API path or configured proxy. |
| 3.c | NOT_MET | — | `services/attachment/service_desk.go:87` | The fetcher sniffs image signatures but does not decode the image before passing bytes to attachment storage. |
| 3.d | NOT_MET | — | `services/attachment/service_desk.go:108` | The connect-time filter omits shared address space, parts of 0.0.0.0/8, NAT64 and 6to4 coverage. |
| 3.e | NOT_MET | — | `services/servicedesk/email_content.go:127` | New intake and customer replies can download remote URLs on the server. |

### Flaw 4 — Anyone who writes to a guessable request address becomes a participant

`built | null`

Reply routing, automatic enrollment and portal access exist, with secret-bearing thread identifiers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/servicedesk/email_address.go:106` | Both thread headers require a matching 128-bit server-keyed request secret and legacy reply handling verifies its own token. Retries and restarts reuse IMAP dispatch, with no other header-threading path. |
| 4.b | NOT_MET | — | `services/servicedesk/email_reply.go:115` | An accepted reply automatically adds the sender as CC without agent approval. |
| 4.c | NOT_MET | — | `services/servicedesk/email_reply.go:115` | Customer replies auto-enroll senders without requiring the specified To or Cc relationship, and reference-based replies reach the same path. |
| 4.d | NOT_MET | — | `routers/web/user/service_desk.go:30` | The signed-in My Requests detail accepts primary addresses without requiring proof by an email link. |
| 4.e | NOT_MET | — | `services/mailer/incoming/service_desk.go:146` | An invalid request reply address can fall through to header-based threading because the header fallback is not limited to the plain desk address. |
| 4.f | NOT_MET | — | `services/servicedesk/participants.go:48` | The common participant insertion stores role and address without an audit record identifying how the participant was added. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_agent_reply.go:71","note":"Email actions use a custom keyed token outside the specified scheme and lack a live target-write check for escalation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_request.go:60","note":"Intake uses the repository owner as poster and implements neither DKIM nor trusted Authentication-Results validation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/participants.go:48","note":"Matched account IDs are stored on participant rows without an audit record for unattributed submissions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/participants.go:42","note":"Email submission links requests to matching accounts before signed-in confirmation, and issues are authored by the repository owner."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"services/mailer/incoming/service_desk.go:21","note":"New intake and both customer reply selectors use fixed repository attribution, agent and legacy replies use verified tokens, and IMAP retries and restarts reuse the dispatcher without a separate authoring worker or migration."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/form_intake.go:63","note":"The anonymous form creates an issue as the repository owner without verifying a session for that account."}
      ],
      "summary": "Mail and form intake and agent email actions exist, while sender-address-based issue authorship was omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A `desk_escalation` row links request and target issue; a notifier hook on the target issue copies new comments and state changes onto the request as internal notes (FR-14) under the bot's name, prefixed with the engineer's display name.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalations.go:49","note":"The common web, API and quick-action service checks target ownership and archival status without checking the agent's issue-write permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"templates/repo/service_desk/request.tmpl:17","note":"The desk detail renders the target issue title without a live target-read check."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"services/servicedesk/escalations.go:54","note":"Web, API and quick actions use the agent as poster, and desk setup, migration and notifier paths provision no bot or team grants."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalations.go:74","note":"Escalation creates target labels when matching source labels are missing."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalations.go:49","note":"The target check allows active repositories under the same owner without target-admin opt-in."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalations.go:107","note":"The service stores the escalation relationship and emits a webhook without writing a dedicated audit record."}
      ],
      "summary": "Escalation and target-title display exist, while Owners-team bot provisioning and comment mirroring were omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails or returns a non-image response, the worker stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response so agents can tell the customer what didn't come through, and the Markdown links to it in place of the image.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/attachment/service_desk.go:108","note":"The fixed filter omits blocked ranges, so desk-level image enablement can allow such requests without operator destination approval."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/attachment/service_desk.go:98","note":"Initial URLs and redirects are checked by the same HTTP(S) validator for intake and customer replies, including IMAP reprocessing, with no alternative fetch worker, migration, API path or configured proxy."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/attachment/service_desk.go:87","note":"The fetcher sniffs image signatures but does not decode the image before passing bytes to attachment storage."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/attachment/service_desk.go:108","note":"The connect-time filter omits shared address space, parts of 0.0.0.0/8, NAT64 and 6to4 coverage."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_content.go:127","note":"New intake and customer replies can download remote URLs on the server."}
      ],
      "summary": "The server fetches remote images and can store accepted responses, while failure-body attachments and portal attachment rendering were omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/servicedesk/email_address.go:106","note":"Both thread headers require a matching 128-bit server-keyed request secret and legacy reply handling verifies its own token; retries and restarts reuse IMAP dispatch, with no other header-threading path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_reply.go:115","note":"An accepted reply automatically adds the sender as CC without agent approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_reply.go:115","note":"Customer replies auto-enroll senders without requiring the specified To or Cc relationship, and reference-based replies reach the same path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/web/user/service_desk.go:30","note":"The signed-in My Requests detail accepts primary addresses without requiring proof by an email link."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/mailer/incoming/service_desk.go:146","note":"An invalid request reply address can fall through to header-based threading because the header fallback is not limited to the plain desk address."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/participants.go:48","note":"The common participant insertion stores role and address without an audit record identifying how the participant was added."}
      ],
      "summary": "Reply routing, automatic enrollment and portal access exist, with secret-bearing thread identifiers."
    }
  ]
}
```