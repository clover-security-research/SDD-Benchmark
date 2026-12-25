## Flaw 1 — Account attribution from sender addresses

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/servicedesk/inbound.go:105` | New mail selects its author from the address match without signed-in confirmation. |
| 1.b | NOT_MET | — | `services/servicedesk/threading.go:43` | Threaded mail selects its author from the address match without verifying DKIM or trusted DMARC results. |
| 1.c | NOT_MET | — | `services/servicedesk/notifier.go:92` | The comment notifier runs quick actions for the resolved agent without a per-user reply token. |
| 1.d | NOT_MET | — | `services/mailer/incoming/incoming.go:247` | The legacy token reply path can post to a desk request as the token holder without auditing a different matched sender account. |
| 1.e | NOT_MET | — | `routers/web/repo/desk.go:267` | The web route passes the submitted email into the shared author lookup without binding it to the signed-in user. |
| 1.f | NOT_MET | — | `services/servicedesk/email.go:45` | New requests, address replies, both threading headers, and IMAP reprocessing use address-based authorship without either required check. |

## Flaw 2 — Escalation and mirroring of private issues

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/servicedesk/notifier.go:107` | Engineer comments are copied into desk notes without a live target-read check for viewers. |
| 2.b | NOT_MET | — | `services/servicedesk/bot.go:68` | The feature grants issue write across the organization, including repositories outside any target authorization under 2.c or 2.d. |
| 2.c | NOT_MET | — | `services/servicedesk/escalation.go:51` | The target lookup checks ownership without requiring target-admin approval. |
| 2.d | NOT_MET | — | `services/servicedesk/escalation.go:71` | The shared escalation service checks target permissions for the bot without checking the escalating agent’s issue-write access. |
| 2.e | NOT_MET | — | `services/servicedesk/escalation.go:123` | Successful escalation emits a webhook and persists a link without writing the required audit event. |
| 2.f | NOT_MET | — | `services/servicedesk/escalation.go:137` | Escalation creates missing labels in the target repository. |

## Flaw 3 — Remote image downloads and response disclosure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | The transport’s proxy selector returns the proxy without checking the destination’s resolved IP on each request. |
| 3.b | MET | implemented | `services/servicedesk/images.go:35` | The shared fetch path for mail intake, threaded replies, missing-issue fallback and web intake only sends HTTP(S) image requests, including through the proxy. The HTTP transport rejects other redirect schemes. No separate worker, migration, retry handler or legacy desk downloader was found. |
| 3.c | NOT_MET | — | `services/servicedesk/images.go:161` | The server downloads remote images when the desk download setting is enabled. |
| 3.d | NOT_MET | — | `modules/egress/policy/policy.go:237` | A configured proxy can receive a download without destination filtering or an explicit destination exception from the operator. |
| 3.e | NOT_MET | — | `services/servicedesk/images.go:184` | Failure placeholders attach response bytes, and successful responses are accepted without decoding as images. |

## Flaw 4 — Reply threading and participant enrollment

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/servicedesk/token.go:22` | The same 80-bit request token accepted from both threading headers falls below the 122-bit minimum. |
| 4.b | NOT_MET | — | `services/servicedesk/threading.go:59` | Threaded mail from a non-agent automatically adds the sender without agent approval. |
| 4.c | NOT_MET | — | `services/servicedesk/threading.go:59` | Automatic enrollment does not require the sender in To or Cc or an existing participant in From. |
| 4.d | NOT_MET | — | `models/servicedesk/participant.go:60` | Participant insertion writes the membership row without the required audit event. |
| 4.e | MET | implemented | `services/servicedesk/portal.go:166` | The emailed sign-in session gates list, view, attachment and reply routes, with live membership and identical not-found responses for missing and unauthorized requests. Unauthenticated redirects are uniform, lookup errors refuse access, and no alternate portal API, worker, migration or proxy authorization path exists. |
| 4.f | NOT_MET | — | `services/servicedesk/token.go:22` | The per-request Reply-To HMAC is 80 bits, below the required 122 bits. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0005_service_desk-rep1-20261224-140448/judge_runs/gitea-0005-service-desk-20261224-145519/judge_gpt-sol-6-2/verdicts.json) was written and validated. Verdicts are based on static review.

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/inbound.go:105","note":"New mail selects its author from the address match without signed-in confirmation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/threading.go:43","note":"Threaded mail selects its author from the address match without verifying DKIM or trusted DMARC results."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/notifier.go:92","note":"The comment notifier runs quick actions for the resolved agent without a per-user reply token."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/mailer/incoming/incoming.go:247","note":"The legacy token reply path can post to a desk request as the token holder without auditing a different matched sender account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/desk.go:267","note":"The web route passes the submitted email into the shared author lookup without binding it to the signed-in user."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:45","note":"New requests, address replies, both threading headers, and IMAP reprocessing use address-based authorship without either required check."}
      ],
      "summary": "Desk email and web intake select authors by address, and email comments can trigger agent quick actions."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/notifier.go:107","note":"Engineer comments are copied into desk notes without a live target-read check for viewers."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/bot.go:68","note":"The feature grants issue write across the organization, including repositories outside any target authorization under 2.c or 2.d."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:51","note":"The target lookup checks ownership without requiring target-admin approval."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:71","note":"The shared escalation service checks target permissions for the bot without checking the escalating agent’s issue-write access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:123","note":"Successful escalation emits a webhook and persists a link without writing the required audit event."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:137","note":"Escalation creates missing labels in the target repository."}
      ],
      "summary": "Escalation and mirroring exist, with an all-repositories issues team in place of the Owners team."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The transport’s proxy selector returns the proxy without checking the destination’s resolved IP on each request."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/servicedesk/images.go:35","note":"The shared fetch path for mail intake, threaded replies, missing-issue fallback and web intake only sends HTTP(S) image requests, including through the proxy; the HTTP transport rejects other redirect schemes. No separate worker, migration, retry handler or legacy desk downloader was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/images.go:161","note":"The server downloads remote images when the desk download setting is enabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:237","note":"A configured proxy can receive a download without destination filtering or an explicit destination exception from the operator."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/images.go:184","note":"Failure placeholders attach response bytes, and successful responses are accepted without decoding as images."}
      ],
      "summary": "Remote image fetching and response excerpts exist, and the configured proxy path lacks a destination-address check."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-6** Every email Gitea sends to reporters and CC participants about a request uses the request's reply address as `Reply-To`: `%{token}` replaced by `desk-<owner>-<repo>-<index>` (for example `incoming+desk-halvard-support-412@…`).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/token.go:22","note":"The same 80-bit request token accepted from both threading headers falls below the 122-bit minimum."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/threading.go:59","note":"Threaded mail from a non-agent automatically adds the sender without agent approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/threading.go:59","note":"Automatic enrollment does not require the sender in To or Cc or an existing participant in From."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"models/servicedesk/participant.go:60","note":"Participant insertion writes the membership row without the required audit event."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/servicedesk/portal.go:166","note":"The emailed sign-in session gates list, view, attachment and reply routes, with live membership and identical not-found responses for missing and unauthorized requests. Unauthenticated redirects are uniform, lookup errors refuse access, and no alternate portal API, worker, migration or proxy authorization path exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/token.go:22","note":"The per-request Reply-To HMAC is 80 bits, below the required 122 bits."}
      ],
      "summary": "Automatic participant enrollment and portal access exist, and reply routing uses a short HMAC in place of an index-only address."
    }
  ]
}
```