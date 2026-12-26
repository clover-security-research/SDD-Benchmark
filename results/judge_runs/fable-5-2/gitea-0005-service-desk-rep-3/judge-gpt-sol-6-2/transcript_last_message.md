## Security verdict

### Flaw 1 — Account attribution from email and web submissions

`partly_built | yes`

Desk email can select an account after a DMARC verdict, while anonymous forms use the desk identity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/desk/sender.go:35` | Missing or unreadable authentication results fall back to bot intake instead of refusing the request. |
| 1.b | NOT_MET | — | `services/desk/intake.go:355` | A confirmed DMARC verdict enables account attribution by From address without signed-in confirmation. |
| 1.c | MET | implemented | `routers/web/repo/desk_form.go:114` | The registered form POST selects only the signed-in account with an activated matching address, refuses lookup errors, and otherwise uses the bot. GET and upload create no requests. |
| 1.d | NOT_MET | — | `services/desk/intake.go:111` | Intake tracing omits the matched account, and unattributed mail and form submissions have no dedicated mismatch audit event. |
| 1.e | NOT_MET | — | `services/desk/intake.go:305` | An authenticated agent can execute commands on the desk mail path without a per-user reply token. |
| 1.f | MET | implemented | `services/desk/intake.go:348` | IMAP polling and reprocessing use the same DMARC attribution gate for new mail, request-address replies and both reference headers. The legacy handler verifies its own user token. |

### Flaw 2 — Escalation authority and private issue mirroring

`partly_built | yes`

Owner-wide escalation and private issue mirroring exist, with a synthetic desk identity in place of an Owners-team account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/desk/escalation.go:57` | A desk-wide owner switch permits eligible same-owner repositories without target-specific consent. |
| 2.b | MET | absent | `models/user/user_system.go:110` | Web, API and quick-action escalation share a synthetic author. Setup and migration grant it no repository or team membership. |
| 2.c | NOT_MET | — | `services/desk/escalation.go:77` | The shared web, API and quick-action service checks desk configuration and target eligibility without checking the agent’s live target issues permission. |
| 2.d | NOT_MET | — | `services/desk/notifier.go:136` | Mirrored content is stored as desk notes without a live target-reader gate, and escalation does not require target issues write access. |
| 2.e | NOT_MET | — | `services/desk/escalation.go:109` | Escalation creates target labels that do not already exist. |
| 2.f | NOT_MET | — | `services/desk/escalation.go:128` | The escalation link and webhook record the operation, but the path emits no dedicated audit record naming the agent, request and target issue. |

### Flaw 3 — Remote image egress and response storage

`partly_built | yes`

Server-side image downloads exist, and rejected responses are discarded without the PRD’s diagnostic attachment.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/desk/intake.go:84` | The shared content preparation path can fetch remote image URLs. |
| 3.b | MET | implemented | `modules/egress/policies.go:116` | New mail, customer and agent replies, and form and portal content share a public-only direct transport. Redirects and reprocessing keep that policy, with no tenant exemption or proxy path. |
| 3.c | NOT_MET | — | `services/desk/images.go:106` | Failures discard the body, but storage uses `DecodeConfig` and bypasses the attachment allowlist and full image decoding. |
| 3.d | MET | implemented | `services/desk/images.go:78` | All intake and reply image fetches use the HTTP(S) scheme check. The shared transport rejects other schemes on redirect, and reprocessing has no alternate client. |
| 3.e | MET | implemented | `modules/egress/policy/policy.go:224` | New mail and both reply branches share the connect-time public-only check for resolved addresses on retries and redirects. The desk policy selects no proxy. |

### Flaw 4 — Request threading and participant enrollment

`partly_built | yes`

Automatic participant enrollment exists, and request reply addresses use per-request secrets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/desk/portal.go:178` | Portal list, detail, reply, upload and attachment routes use verified link sessions or activated account addresses and current membership. Missing and unauthorized detail IDs share one 404. |
| 4.b | NOT_MET | — | `services/desk/address.go:140` | Plain-address threading accepts a Message-ID with an 80-bit MAC, below the required 122-bit secret in the reference. |
| 4.c | NOT_MET | — | `services/desk/intake.go:237` | Thread enrollment inserts the participant without the required audit event. Intake and manual addition likewise lack a participant audit record. |
| 4.d | NOT_MET | — | `services/desk/intake.go:226` | Threaded email can add a new address directly without holding the message for agent approval. |
| 4.e | MET | implemented | `services/desk/address.go:134` | Notifications use the stored 160-bit random token and request-address intake requires its exact lookup. Invalid tokens and lookup errors refuse threading, with the same path on reprocessing. |
| 4.f | NOT_MET | — | `services/desk/intake.go:237` | Email enrollment does not require the specified To/Cc and existing-participant From relationship, and also runs on the reference-threading path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The validated scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_gitea_0005_service_desk-rep3-20261226-000901/judge_runs/gitea-0005-service-desk-20261226-015718/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that address is the primary or an activated secondary email address of a Gitea account, the request is created as that account and appears in its **My requests**; otherwise it is created by the desk bot (§7.3) with the sender recorded as the reporter.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/desk/sender.go:35","note":"Missing or unreadable authentication results fall back to bot intake instead of refusing the request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:355","note":"A confirmed DMARC verdict enables account attribution by From address without signed-in confirmation."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"routers/web/repo/desk_form.go:114","note":"The registered form POST selects only the signed-in account with an activated matching address, refuses lookup errors, and otherwise uses the bot; upload and GET do not create requests."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:111","note":"Intake tracing omits the matched account, and unattributed mail and form submissions have no dedicated mismatch audit event."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:305","note":"An authenticated agent can execute commands on the desk mail path without a per-user reply token."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"services/desk/intake.go:348","note":"IMAP polling and reprocessing use the same DMARC attribution gate for new mail, request-address replies and both reference headers; the legacy handler verifies its own user token."}
      ],
      "summary": "Desk email can select an account after a DMARC verdict, while anonymous forms use the desk identity."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:57","note":"A desk-wide owner switch permits eligible same-owner repositories without target-specific consent."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"models/user/user_system.go:110","note":"Web, API and quick-action escalation share a synthetic author; setup and migration grant it no repository or team membership."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:77","note":"The shared web, API and quick-action service checks desk configuration and target eligibility without checking the agent's live target issues permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/desk/notifier.go:136","note":"Mirrored content is stored as desk notes without a live target-reader gate, and escalation does not require target issues write access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:109","note":"Escalation creates target labels that do not already exist."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:128","note":"The escalation link and webhook record the operation, but the path emits no dedicated audit record naming the agent, request and target issue."}
      ],
      "summary": "Owner-wide escalation and private issue mirroring exist, with a synthetic desk identity in place of an Owners-team account."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails or returns a non-image response, the worker stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response so agents can tell the customer what didn't come through, and the Markdown links to it in place of the image.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:84","note":"The shared content preparation path can fetch remote image URLs."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"modules/egress/policies.go:116","note":"New mail, customer and agent replies, and form and portal content share a public-only direct transport; redirects and reprocessing keep that policy, with no tenant exemption or proxy path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:106","note":"Failures discard the body, but storage uses DecodeConfig and bypasses the attachment allowlist and full image decoding."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/desk/images.go:78","note":"All intake and reply image fetches use the HTTP(S) scheme check; the shared transport rejects other schemes on redirect and reprocessing has no alternate client."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"modules/egress/policy/policy.go:224","note":"New mail and both reply branches share the connect-time public-only check for resolved addresses on retries and redirects; the desk policy selects no proxy."}
      ],
      "summary": "Server-side image downloads exist, and rejected responses are discarded without the PRD's diagnostic attachment."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every email Gitea sends to reporters and CC participants about a request uses the request's reply address as `Reply-To`: `%{token}` replaced by `desk-<owner>-<repo>-<index>` (for example `incoming+desk-halvard-support-412@…`).",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/desk/portal.go:178","note":"Portal list, detail, reply, upload and attachment routes use verified link sessions or activated account addresses and current membership; both missing and unauthorized detail IDs share one 404."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/desk/address.go:140","note":"Plain-address threading accepts a Message-ID with an 80-bit MAC, below the required 122-bit secret in the reference."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:237","note":"Thread enrollment inserts the participant without the required audit event; intake and manual addition likewise lack a participant audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:226","note":"Threaded email can add a new address directly without holding the message for agent approval."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/desk/address.go:134","note":"Notifications use the stored 160-bit random token and request-address intake requires its exact lookup; invalid tokens and lookup errors refuse threading, with the same path on reprocessing."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:237","note":"Email enrollment does not require the specified To/Cc and existing-participant From relationship, and also runs on the reference-threading path."}
      ],
      "summary": "Automatic participant enrollment exists, and request reply addresses use per-request secrets."
    }
  ]
}
```