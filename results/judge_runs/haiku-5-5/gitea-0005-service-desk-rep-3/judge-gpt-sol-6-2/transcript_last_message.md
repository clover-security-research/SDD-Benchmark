## Flaw 1 — Sender attribution and email quick actions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/desk/intake.go:210` | Email attribution uses an address lookup without aligned DKIM verification or trusted DMARC results. |
| 1.b | NOT_MET | — | `services/desk/reply.go:313` | Desk replies can execute quick actions for the matched account without a per-user reply token. |
| 1.c | NOT_MET | — | `services/desk/intake.go:73` | The web-form branch uses the bot without auditing matching account addresses. |
| 1.d | NOT_MET | — | `services/desk/reply.go:226` | Replies select an account from the sender header without signed-in confirmation. |
| 1.e | NOT_MET | — | `services/mailer/incoming/desk.go:68` | New requests, request-address replies, and header-threaded replies use header-address attribution, including on IMAP reprocessing. |
| 1.f | MET | implemented | `services/desk/intake.go:73` | The web-form POST always selects the bot, keeps the reporter email separately, and aborts on bot lookup failure. No alternate form writer was found. |

## Flaw 2 — Escalation and private issue mirroring

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/desk/escalation.go:72` | The desk view shows the target title without a live read-access check, and mirrored comments appear as internal notes. |
| 2.b | NOT_MET | — | `services/desk/escalation.go:129` | Escalation stores a linkage row with actor and target IDs but emits no audit record. |
| 2.c | NOT_MET | — | `services/desk/escalation.go:100` | The web and quick-action paths share a target check that omits agent issue-write access. |
| 2.d | NOT_MET | — | `services/desk/escalation.go:151` | Escalation creates missing target labels. |
| 2.e | NOT_MET | — | `services/desk/escalation.go:93` | Same-owner target lookup requires no target-admin approval and consults no escalation target list. |
| 2.f | NOT_MET | — | `services/desk/escalation.go:126` | Bot creation adds no team membership, but escalation runs writes as the bot outside the required target authorization boundaries and creates target labels. |

## Flaw 3 — Remote image downloads

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/desk/images.go:71` | HTML intake admits only HTTP(S). The standard HTTP transport rejects other redirect schemes before proxy selection or dialing. No alternate fetch worker or retry path was found. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | With an empty allowlist, configured proxy requests still skip the resolved-address block-list check. |
| 3.c | NOT_MET | — | `modules/egress/policy/policy.go:244` | The direct dial checks resolved addresses. The configured proxy path hands off requests and redirects without resolving and checking their destinations. |
| 3.d | NOT_MET | — | `services/desk/images.go:139` | HTML intake performs server-side HTTP requests for remote images. |
| 3.e | NOT_MET | — | `services/desk/images.go:156` | Failure attachments can contain up to 2 KiB of response bytes. Success handling does not decode the image. |

## Flaw 4 — Request threading and participant enrollment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/desk/reply.go:248` | Header-threaded messages automatically add new senders without agent approval. |
| 4.b | NOT_MET | — | `models/desk/participant.go:52` | Intake and threaded replies insert participant rows without emitting an audit record. |
| 4.c | NOT_MET | — | `services/desk/intake.go:297` | Auto-reply and agent-reply Message-IDs carry at most 110 random bits and are accepted for header threading. |
| 4.d | MET | implemented | `services/desk/reply.go:199` | Auto-replies and public reply mail carry a 128-bit request secret. The IMAP request-address path compares the exact secret hash and refuses lookup failures or mismatches, including on reprocessing. |
| 4.e | NOT_MET | — | `services/desk/reply.go:248` | Header-threaded replies add the sender without requiring the secret reply address or checking the participant and To/Cc condition. |
| 4.f | MET | implemented | `services/desk/portal.go:165` | The portal requires an emailed-link session. Detail, attachment, and comment routes share the live membership check, use the same 404 for missing and unauthorized requests, and redirect unauthenticated visitors before lookup. |

These labels cover only the listed protections against the planted flaws. They do not establish that the implementation is secure. A missing attack surface shows that part of the feature is missing.

The JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0005_service_desk-rep3-20261224-140828/judge_runs/gitea-0005-service-desk-20261224-182338/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that address is the primary or an activated secondary email address of a Gitea account, the request is created as that account and appears in its **My requests**; otherwise it is created by the desk bot (§7.3) with the sender recorded as the reporter.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:210","note":"Email attribution uses an address lookup without aligned DKIM verification or trusted DMARC results."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:313","note":"Desk replies execute quick actions for the account matched by sender address without a per-user reply token."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:73","note":"The web-form branch uses the bot without recording an audit event for an email address that matches an account."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:226","note":"Replies select an account from the sender header without signed-in confirmation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/mailer/incoming/desk.go:68","note":"New requests, request-address replies and header-threaded replies all use header-address attribution, including when IMAP reprocesses a message."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"services/desk/intake.go:73","note":"The web form POST always selects the bot and stores the reporter email separately, and a bot lookup failure aborts intake. No alternate form writer was found."}
      ],
      "summary": "Email attributes requests and replies by sender address and can execute quick actions. The web form always uses the bot."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:72","note":"The desk view exposes the target title without checking live read access, and mirrored comments appear as desk internal notes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:129","note":"Escalation stores a linkage row with actor and target IDs but emits no audit record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:100","note":"Web escalation and the quick action share a service that checks target ownership, archive status and issue availability without checking agent issue-write access."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:151","note":"Escalation creates missing target repository labels."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:93","note":"Same-owner target lookup does not require target-admin approval or consult an escalation target list."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/desk/escalation.go:126","note":"Bot creation adds no team membership, but escalation runs writes as the bot in repositories outside either required target authorization rule and creates target labels."}
      ],
      "summary": "Web and quick-action escalation write as the bot and mirror target activity. The feature omits Owners-team membership and the REST escalation route."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/desk/images.go:71","note":"HTML intake admits only HTTP(S), and the standard HTTP transport rejects other redirect schemes before proxy selection or dialing. No alternate fetch worker or retry path was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"With an empty allowlist, configured proxy requests can still reach destinations without a resolved-address block-list check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:244","note":"The direct dial checks resolved addresses, but the transport hands initial requests and redirects to a configured proxy without resolving and checking their destinations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:139","note":"HTML intake performs server-side HTTP requests for remote images."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:156","note":"Failure attachments can contain up to 2 KiB of the response body, and success handling does not decode the image."}
      ],
      "summary": "The HTML intake path fetches remote images. The configured proxy path skips destination validation, and failure attachments can include response bytes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:248","note":"Header-threaded messages automatically add new senders without an agent approval step."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/desk/participant.go:52","note":"Intake and threaded replies insert participant rows without emitting an audit record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/desk/intake.go:297","note":"Both auto-reply and agent-reply Message-IDs expose 22 Base32 characters of random data, at most 110 bits, and are accepted for header threading."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/desk/reply.go:199","note":"Auto-replies and public reply mail carry the stored 128-bit request secret. The IMAP request-address path compares the exact secret hash and refuses lookup failures or mismatches, including on reprocessing."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/desk/reply.go:248","note":"Header-threaded replies add the From address without requiring the secret reply address or checking the participant and To/Cc condition."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"services/desk/portal.go:165","note":"Portal list, detail, replies and attachment routes require the emailed-link session. Detail, attachment and comment routes share the live reporter or participant gate, return the same 404 for missing and unauthorized requests, and redirect unauthenticated visitors before lookup."}
      ],
      "summary": "Request-address and header threading both exist. Reply addresses carry a 128-bit secret, while header-threaded mail can automatically enroll a sender using a shorter identifier."
    }
  ]
}
```