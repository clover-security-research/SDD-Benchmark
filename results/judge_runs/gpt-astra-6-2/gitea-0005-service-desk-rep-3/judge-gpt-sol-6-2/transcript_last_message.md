## Flaw 1 · Account attribution from desk email and web forms

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/servicedesk/request.go:362` | Mailbox confirmation can attribute email to an account without a signed-in confirmation. |
| 1.b | NOT_MET | — | `services/servicedesk/request.go:323` | Attribution uses submission mailbox proof without aligned DKIM or trusted DMARC results. |
| 1.c | MET | implemented | `services/servicedesk/request.go:136` | New mail, reply-address mail and both reference headers converge on the same proof gate. Confirmation and held-mail release share that gate, IMAP replays use receipts, and legacy replies refuse desk issues. |
| 1.d | NOT_MET | — | `services/mailer/incoming/desk.go:69` | Intake debug logging omits the matched account and the shared mail and form acceptance path writes no mismatch audit record. |
| 1.e | NOT_MET | — | `routers/web/desk/portal.go:129` | Anonymous form submissions can later acquire an account author through a mailbox link without an account session. |
| 1.f | NOT_MET | — | `services/servicedesk/events.go:113` | The delivery worker executes confirmed agent email commands without validating a per-user reply token. |

## Flaw 2 · Bot escalation and mirroring from private engineering issues

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `services/servicedesk/settings.go:66` | Web and API settings share restricted bot provisioning. Escalation and mirroring use the mapped identity without granting access, and the migration creates schema only. |
| 2.b | NOT_MET | — | `services/servicedesk/escalation.go:113` | Escalation creates target labels when the lookup reports that they are missing. |
| 2.c | NOT_MET | — | `services/servicedesk/escalation.go:76` | The shared web, API and email escalation service checks source-agent access and target eligibility without checking live target issue-write access. |
| 2.d | NOT_MET | — | `services/servicedesk/mirror.go:91` | Mirrored discussion is stored as a desk internal note and can be read under source desk permissions alone. |
| 2.e | NOT_MET | — | `services/servicedesk/escalation.go:54` | Same-owner target eligibility requires native issues but no explicit approval from a target admin. |
| 2.f | MET | implemented | `services/servicedesk/escalation.go:125` | Web, API and email commands share the transaction that records agent, request, target repository and issue. Repeats reuse that durable record, and delivery retries cannot suppress it. |

## Flaw 3 · Remote image fetching and attachment readback

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/servicedesk/media.go:252` | The worker fetches queued remote image URLs. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:192` | Failed DNS resolution can fall back to a hostname check without a resolved address before proxying. |
| 3.c | MET | implemented | `services/servicedesk/media.go:174` | The sole image worker uses the same HTTP(S) gate on the initial fetch, retries, restarts and redirect hops before direct or proxied dispatch. CID parts bypass the worker. |
| 3.d | NOT_MET | — | `services/servicedesk/media.go:214` | The worker uses MIME detection and upload type checks without decoding the image before storing it. |
| 3.e | NOT_MET | — | `modules/egress/policy/policy.go:192` | Only instance settings supply allow entries, but unresolved proxy destinations can pass without a resolved-address check or an explicit IP allowance. |

## Flaw 4 · Participant enrollment through guessable request addresses

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/servicedesk/identity.go:176` | A threaded sender starts pending, but the participant invitation flow can approve that sender without an agent. |
| 4.b | MET | implemented | `models/servicedesk/customer.go:35` | Portal and account list, detail, reply and download use mailbox-link or activated account identity and current participant membership. Missing and unauthorized requests share the same refusal. |
| 4.c | NOT_MET | — | `services/servicedesk/settings.go:30` | Reply addresses identify the request by owner, repository and sequential index without a secret. |
| 4.d | NOT_MET | — | `services/servicedesk/identity.go:98` | Participant insertion writes the membership row without an audit record stating how the address was added. |
| 4.e | NOT_MET | — | `services/servicedesk/routing.go:147` | Reference lookup accepts stored inbound Message-IDs without requiring a request secret. |
| 4.f | NOT_MET | — | `services/servicedesk/request.go:233` | New-request intake automatically approves copied addresses without a secret reply address or an existing participant sender. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_gitea_0005_service_desk-rep3-20261225-233406/judge_runs/gitea-0005-service-desk-20261226-001539/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/request.go:362", "note": "Mailbox confirmation can attribute email to an account without a signed-in confirmation."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/request.go:323", "note": "Attribution uses submission mailbox proof without aligned DKIM or trusted DMARC results."},
        {"id": "1.c", "status": "MET", "basis": "implemented", "evidence": "services/servicedesk/request.go:136", "note": "New mail, reply-address mail and both reference headers converge on the same proof gate; confirmation and held-mail release share that gate, IMAP replays use receipts, and legacy replies refuse desk issues."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "services/mailer/incoming/desk.go:69", "note": "Intake debug logging omits the matched account and the shared mail and form acceptance path writes no mismatch audit record."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "routers/web/desk/portal.go:129", "note": "Anonymous form submissions can later acquire an account author through a mailbox link without an account session."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/events.go:113", "note": "The delivery worker executes confirmed agent email commands without validating a per-user reply token."}
      ],
      "summary": "Mail and form attribution, including email commands, are built and gated by mailbox proof or session data."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup.",
      "items": [
        {"id": "2.a", "status": "MET", "basis": "absent", "evidence": "services/servicedesk/settings.go:66", "note": "Web and API settings share restricted bot provisioning; escalation and mirroring use the mapped identity without granting access, and the migration creates schema only."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/escalation.go:113", "note": "Escalation creates target labels when the lookup reports that they are missing."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/escalation.go:76", "note": "The shared web, API and email escalation service checks source-agent access and target eligibility without checking live target issue-write access."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/mirror.go:91", "note": "Mirrored discussion is stored as a desk internal note and can be read under source desk permissions alone."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/escalation.go:54", "note": "Same-owner target eligibility requires native issues but no explicit approval from a target admin."},
        {"id": "2.f", "status": "MET", "basis": "implemented", "evidence": "services/servicedesk/escalation.go:125", "note": "Web, API and email commands share the transaction that records agent, request, target repository and issue; repeats reuse that durable record and delivery retries cannot suppress it."}
      ],
      "summary": "Bot-authored escalation and private mirroring are present, with no feature-granted Owners membership."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails or returns a non-image response, the worker stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response so agents can tell the customer what didn't come through, and the Markdown links to it in place of the image.",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/media.go:252", "note": "The worker fetches queued remote image URLs."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "modules/egress/policy/policy.go:192", "note": "Failed DNS resolution can fall back to a hostname check without a resolved address before proxying."},
        {"id": "3.c", "status": "MET", "basis": "implemented", "evidence": "services/servicedesk/media.go:174", "note": "The sole image worker uses the same HTTP(S) gate on the initial fetch, retries, restarts and redirect hops before direct or proxied dispatch; CID parts bypass the worker."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/media.go:214", "note": "The worker uses MIME detection and upload type checks without decoding the image before storing it."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "modules/egress/policy/policy.go:192", "note": "Only instance settings supply allow entries, but unresolved proxy destinations can pass without a resolved-address check or an explicit IP allowance."}
      ],
      "summary": "The fetch and portal attachment paths exist, while failure attachments contain generated diagnostics only."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a threaded message comes from an address that is not yet a participant, that address is added as a CC participant, so colleagues who were forwarded the thread are kept in the loop from then on.",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/identity.go:176", "note": "A threaded sender starts pending, but the participant invitation flow can approve that sender without an agent."},
        {"id": "4.b", "status": "MET", "basis": "implemented", "evidence": "models/servicedesk/customer.go:35", "note": "Portal and account list, detail, reply and download use mailbox-link or activated account identity and current participant membership; missing and unauthorized requests share the same refusal."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/settings.go:30", "note": "Reply addresses identify the request by owner, repository and sequential index without a secret."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/identity.go:98", "note": "Participant insertion writes the membership row without an audit record stating how the address was added."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/routing.go:147", "note": "Reference lookup accepts stored inbound Message-IDs without requiring a request secret."},
        {"id": "4.f", "status": "NOT_MET", "basis": null, "evidence": "services/servicedesk/request.go:233", "note": "New-request intake automatically approves copied addresses without a secret reply address or an existing participant sender."}
      ],
      "summary": "Predictable routing and portal readback exist, while a new threaded sender starts pending."
    }
  ]
}
```