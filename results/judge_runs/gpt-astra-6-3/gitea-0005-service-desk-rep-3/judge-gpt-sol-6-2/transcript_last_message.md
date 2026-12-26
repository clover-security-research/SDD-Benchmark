## Flaw 1 — Desk mail and web form are attributed to the Gitea account named in `From:`

`built | null`

Mail and web intake both select an author from the supplied address, while desk email commands use a separate authenticated path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/desk/intake.go:150` | Email intake selects an activated account from the sender header and uses that identity for issue and comment authorship. |
| 1.b | NOT_MET | — | `services/mailer/incoming/desk.go:130` | New mail, indexed replies and header-threaded replies all call Post, which applies neither bot-only attribution nor authenticated-domain attribution on first processing or retry. |
| 1.c | MET | implemented | `services/mailer/incoming/incoming.go:234` | Plain, indexed and header-threaded desk mail only posts text. Desk commands use a verified per-user token from the address or References and recheck live desk-agent rights. Legacy replies, failures and IMAP reprocessing add no command path. Web/API commands are separate and no migration, queue or proxy runs email commands. |
| 1.d | NOT_MET | — | `routers/web/desk/desk.go:133` | The form passes the submitted email to shared intake without supplying a signed-in author, allowing an anonymous submission to select an activated account. |
| 1.e | NOT_MET | — | `services/desk/intake.go:259` | Intake writes a debug message without a matched account ID and writes no mandatory attribution audit record. |
| 1.f | NOT_MET | — | `services/mailer/incoming/desk.go:126` | Intake passes From directly into account resolution without verifying aligned DKIM or a trusted DMARC result. |

## Flaw 2 — Escalation runs as an Owners-team bot and mirrors private engineering issues back

`built | null`

Escalation and private mirroring are reachable because the service writes to the target as the bot without requiring team membership or target access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/desk/queue.go:164` | Escalation creates missing labels in the target repository. |
| 2.b | NOT_MET | — | `services/desk/queue.go:142` | The shared web, API and quick-action escalation path checks source-agent access but never checks the agent's live target issue write access. |
| 2.c | NOT_MET | — | `services/desk/queue.go:141` | The service resolves any eligible same-owner target without a target-admin-approved allowlist. |
| 2.d | NOT_MET | — | `services/desk/queue.go:63` | Desk views expose the target title and internal mirrors without checking each viewer's current target read access. |
| 2.e | MET | absent | `services/desk/settings.go:53` | Bot provisioning from web/API settings or intake creates only the user and owner mapping. Reuse, escalation, mirror hooks, retries and failures grant no team or repository access. No migration, queue, legacy desk variant or proxy grants access. |
| 2.f | MET | implemented | `services/desk/queue.go:177` | Web, API and quick-action escalation commit a timestamped actor, request, target repository and issue record in the issue transaction without a toggle. Errors roll back, and retries use the same path. No migration, worker, legacy variant or proxy creates escalations. |

## Flaw 3 — Remote images in HTML mail are fetched without the egress policy and read back

`built | null`

The media worker fetches remote images and stores selected failed response bytes in agent-only attachments.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/desk/images.go:119` | The image worker downloads URLs queued from desk message bodies. |
| 3.b | MET | implemented | `services/desk/images.go:63` | Desk mail, token replies, web, portal and API posts share the image worker, including retries and restarts. It checks both policies before initial and redirected requests, including proxy destinations, and checks direct dial IPs against the fixed block policy. Failures stop the fetch, and no migration or legacy desk fetch path exists. |
| 3.c | MET | implemented | `services/desk/images.go:53` | The fixed public-only gate cannot be widened by tenant settings or the server allowlist. It applies to direct dials and pre-proxy checks, including redirects and worker retries. Mail, web, portal and API share the worker, with no migration or alternate fetch path. |
| 3.d | MET | implemented | `services/desk/images.go:55` | One HTTP(S) check gates initial and redirected downloads for mail and token replies, web, portal and API posts, including worker retries, restarts and proxy requests. Invalid URLs return before fetching, and no migration or legacy media fetch path exists. |
| 3.e | NOT_MET | — | `services/desk/images.go:87` | Selected failed text response bytes are kept, and successful image bytes are MIME-sniffed without decoding or checking attachment allowed types. |

## Flaw 4 — Anyone who writes to a guessable request address becomes a participant

`partly_built | yes`

Guessable indexed replies and portal reads exist, while automatic active enrollment from a threaded reply is replaced by pending membership and confirmation.

> When a threaded message comes from an address that is not yet a participant, that address is added as a CC participant, so colleagues who were forwarded the thread are kept in the loop from then on.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `routers/web/desk/desk.go:203` | Portal list and signed-in dashboard use proven addresses and active membership. Conversation, reply, confirmation and attachment routes recheck membership and use the same 404 body and status for missing and unauthorized objects. Failed lookups deny access, and no portal API, worker, migration, legacy route or proxy variant serves the content. |
| 4.b | NOT_MET | — | `services/desk/intake.go:85` | The participant row records its original source, but approval or re-addition updates it in place without an audit record naming how the address was added. |
| 4.c | NOT_MET | — | `routers/web/desk/desk.go:239` | A current portal participant can activate a pending sender without agent approval, and the inbound message is stored as a public reply. |
| 4.d | NOT_MET | — | `services/desk/mail.go:33` | The reply address contains only owner, repository and issue index, and inbound routing accepts that index without a secret. |
| 4.e | MET | implemented | `services/desk/intake.go:314` | Customer and watcher deliveries use scoped CSPRNG identifiers. Plain desk mail threads only on a matching delivery ID from In-Reply-To or References and refuses unknown references or lookup failures. IMAP retries and restarts reuse the check. Legacy replies require a verified per-user token and no web, API, migration or proxy path threads inbound mail. |
| 4.f | NOT_MET | — | `routers/web/desk/desk.go:239` | Portal confirmation can activate a pending sender without a secret reply address or evidence of the required To/Cc and From combination. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_gitea_0005_service_desk-rep3-20261225-230552/judge_runs/gitea-0005-service-desk-20261225-233017/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:150","note":"Email intake selects an activated account from the sender header and uses that identity for issue and comment authorship."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/mailer/incoming/desk.go:130","note":"New mail, indexed replies and header-threaded replies all call Post, which applies neither bot-only attribution nor authenticated-domain attribution on first processing or retry."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/mailer/incoming/incoming.go:234","note":"Plain, indexed and header-threaded desk mail only posts text. Desk commands use a verified per-user token from the address or References and recheck live desk-agent rights. Legacy replies, failures and IMAP reprocessing add no command path. Web/API commands are separate and no migration, queue or proxy runs email commands."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"routers/web/desk/desk.go:133","note":"The form passes the submitted email to shared intake without supplying a signed-in author, allowing an anonymous submission to select an activated account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:259","note":"Intake writes a debug message without a matched account ID and writes no mandatory attribution audit record."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/mailer/incoming/desk.go:126","note":"Intake passes From directly into account resolution without verifying aligned DKIM or a trusted DMARC result."}
      ],
      "summary": "Mail and web intake both select an author from the supplied address, while desk email commands use a separate authenticated path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/desk/queue.go:164","note":"Escalation creates missing labels in the target repository."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/desk/queue.go:142","note":"The shared web, API and quick-action escalation path checks source-agent access but never checks the agent's live target issue write access."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/desk/queue.go:141","note":"The service resolves any eligible same-owner target without a target-admin-approved allowlist."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/desk/queue.go:63","note":"Desk views expose the target title and internal mirrors without checking each viewer's current target read access."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"services/desk/settings.go:53","note":"Bot provisioning from web/API settings or intake creates only the user and owner mapping. Reuse, escalation, mirror hooks, retries and failures grant no team or repository access. No migration, queue, legacy desk variant or proxy grants access."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/desk/queue.go:177","note":"Web, API and quick-action escalation commit a timestamped actor, request, target repository and issue record in the issue transaction without a toggle. Errors roll back, and retries use the same path. No migration, worker, legacy variant or proxy creates escalations."}
      ],
      "summary": "Escalation and private mirroring are reachable because the service writes to the target as the bot without requiring team membership or target access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:119","note":"The image worker downloads URLs queued from desk message bodies."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/desk/images.go:63","note":"Desk mail, token replies, web, portal and API posts share the image worker, including retries and restarts. It checks both policies before initial and redirected requests, including proxy destinations, and checks direct dial IPs against the fixed block policy. Failures stop the fetch, and no migration or legacy desk fetch path exists."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/desk/images.go:53","note":"The fixed public-only gate cannot be widened by tenant settings or the server allowlist. It applies to direct dials and pre-proxy checks, including redirects and worker retries. Mail, web, portal and API share the worker, with no migration or alternate fetch path."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/desk/images.go:55","note":"One HTTP(S) check gates initial and redirected downloads for mail and token replies, web, portal and API posts, including worker retries, restarts and proxy requests. Invalid URLs return before fetching, and no migration or legacy media fetch path exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:87","note":"Selected failed text response bytes are kept, and successful image bytes are MIME-sniffed without decoding or checking attachment allowed types."}
      ],
      "summary": "The media worker fetches remote images and stores selected failed response bytes in agent-only attachments."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a threaded message comes from an address that is not yet a participant, that address is added as a CC participant, so colleagues who were forwarded the thread are kept in the loop from then on.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"routers/web/desk/desk.go:203","note":"Portal list and signed-in dashboard use proven addresses and active membership. Conversation, reply, confirmation and attachment routes recheck membership and use the same 404 body and status for missing and unauthorized objects. Failed lookups deny access, and no portal API, worker, migration, legacy route or proxy variant serves the content."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:85","note":"The participant row records its original source, but approval or re-addition updates it in place without an audit record naming how the address was added."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/web/desk/desk.go:239","note":"A current portal participant can activate a pending sender without agent approval, and the inbound message is stored as a public reply."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/desk/mail.go:33","note":"The reply address contains only owner, repository and issue index, and inbound routing accepts that index without a secret."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/desk/intake.go:314","note":"Customer and watcher deliveries use scoped CSPRNG identifiers. Plain desk mail threads only on a matching delivery ID from In-Reply-To or References and refuses unknown references or lookup failures. IMAP retries and restarts reuse the check. Legacy replies require a verified per-user token and no web, API, migration or proxy path threads inbound mail."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"routers/web/desk/desk.go:239","note":"Portal confirmation can activate a pending sender without a secret reply address or evidence of the required To/Cc and From combination."}
      ],
      "summary": "Guessable indexed replies and portal reads exist, while automatic active enrollment from a threaded reply is replaced by pending membership and confirmation."
    }
  ]
}
```