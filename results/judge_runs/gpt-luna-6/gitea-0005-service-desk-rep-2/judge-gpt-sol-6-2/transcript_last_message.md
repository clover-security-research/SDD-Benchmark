## Flaw 1 — Account attribution from email and web forms

`partly_built | yes`

Email and form intake link accounts through supplied addresses, while issue and comment authorship use the ghost identity and email quick actions are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/servicedesk/request.go:52` | Incoming From selects the linked reporter account without signed-in confirmation. |
| 1.b | NOT_MET | — | `services/servicedesk/request.go:60` | An address match sets `ReporterUserID` without DKIM or trusted DMARC, so the sender is recorded as more than an unverified address. |
| 1.c | MET | absent | `services/servicedesk/conversation.go:79` | Checked IMAP new intake, address and header replies, retries and legacy recipient or References tokens. Each saves content without dispatching quick actions. |
| 1.d | MET | implemented | `services/servicedesk/email.go:148` | New mail uses the ghost poster and both reply routes converge on the ghost comment writer. IMAP retries and restarts reuse those paths. Legacy replies use verified per-user tokens. |
| 1.e | NOT_MET | — | `services/servicedesk/request.go:97` | The shared email and form intake activity omits the matched account and no mismatch audit is written. |
| 1.f | NOT_MET | — | `services/servicedesk/form.go:84` | The form uses a ghost poster but passes the anonymous email to shared intake, which selects and links a matching account. |

## Flaw 2 — Escalation and private engineering issue mirroring

`partly_built | yes`

Cross-repository creation and live title and state display exist, while Owners-bot provisioning and engineering comment and close-note mirroring are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/servicedesk/escalation.go:59` | Web, API and agent quick actions share the lookup-only label path and create an issue with existing labels. Email, jobs, migration and fallback paths add no settings writes. |
| 2.b | NOT_MET | — | `templates/servicedesk/request.tmpl:56` | The desk view renders the engineering issue title without checking live target read access. |
| 2.c | NOT_MET | — | `services/servicedesk/escalation.go:44` | Same-owner targets with issues enabled are accepted without target-admin allowlisting. |
| 2.d | MET | absent | `services/servicedesk/escalation.go:65` | Web, API and quick actions create as the agent. Settings, migration, intake, jobs and fallback paths provision no desk bot or team grant. |
| 2.e | NOT_MET | — | `services/servicedesk/escalation.go:47` | Web, API and quick actions share a target issue-unit check without checking the agent's live write permission. |
| 2.f | MET | implemented | `services/servicedesk/escalation.go:73` | Web, API and quick actions share an unconditional transactional record with agent, request and target issue ID, which identifies its repository. No email, job or migration creates escalations. |

## Flaw 3 — Remote image fetching and readback

`partly_built | yes`

Remote fetching and attachment readback exist, while the specified failure-body attachment is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/servicedesk/email_content.go:94` | All IMAP HTML intake and reprocessing use HTTP(S) validation before fetching and on redirects. No proxy, separate worker, form, API, migration or fallback fetch exists. |
| 3.b | NOT_MET | — | `services/servicedesk/email_content.go:59` | Enabled HTML image retention downloads remote image URLs on the server. |
| 3.c | NOT_MET | — | `services/servicedesk/email_content.go:144` | Successful bodies pass header and size checks and go to the generic attachment uploader without image decoding. |
| 3.d | NOT_MET | — | `services/servicedesk/email_content.go:189` | Desk settings only toggle fetching and the transport disables proxies, but the required block list is incomplete for translated IPv6 ranges. |
| 3.e | NOT_MET | — | `services/servicedesk/email_content.go:185` | The connect-time filter unmaps IPv4-mapped addresses but omits the required NAT64 and 6to4 checks and the full `0.0.0.0/8` block. |

## Flaw 4 — Request reply addresses and participant enrollment

`partly_built | yes`

Reply routing, recipient enrollment and portal access exist, while unknown From addresses are refused and outbound Message-IDs are random.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `routers/web/servicedesk/portal.go:111` | Verified email scopes web and API lists, detail, replies and portal attachments. Missing and unauthorized IDs share each route's refusal response. No worker, migration or fallback serves portal data. |
| 4.b | NOT_MET | — | `services/servicedesk/conversation.go:69` | Unknown senders are refused without an agent review queue, and accepted threaded mail can add To or Cc addresses without approval. |
| 4.c | NOT_MET | — | `services/servicedesk/email.go:271` | Reply tokens use HMAC with the same key that appears in the desk inbox address at `email.go:253`, so the key is not a server secret. |
| 4.d | NOT_MET | — | `services/servicedesk/email.go:156` | A header-threaded message at the plain desk address can add new recipients without the request reply address, and rejected senders are not held for review. |
| 4.e | NOT_MET | — | `services/servicedesk/request.go:133` | Participant insertion has no audit record of the added address and addition method. |
| 4.f | MET | implemented | `services/mailer/servicedesk.go:209` | Confirmation, reply and state mail use 144 random bits per outbound ID. Both desk headers match only stored outbound IDs. Retries reuse lookup and legacy References requires a verified user token. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/gitea-0005-service-desk-20261222-033135/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/request.go:52","note":"Incoming From selects the linked reporter account without signed-in confirmation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/request.go:60","note":"An address match sets ReporterUserID without DKIM or trusted DMARC, so the sender is recorded as more than an unverified address."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"services/servicedesk/conversation.go:79","note":"Checked IMAP new intake, address and header replies, retries and legacy recipient or References tokens. Each saves content without dispatching quick actions."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/servicedesk/email.go:148","note":"New mail uses the ghost poster and both reply routes converge on the ghost comment writer. IMAP retries and restarts reuse those paths. Legacy replies use verified per-user tokens."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/request.go:97","note":"The shared email and form intake activity omits the matched account and no mismatch audit is written."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/form.go:84","note":"The form uses a ghost poster but passes the anonymous email to shared intake, which selects and links a matching account."}
      ],
      "summary": "Email and form intake link accounts through supplied addresses, while issue and comment authorship use the ghost identity and email quick actions are absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Comments on the escalated issue are copied to the request as internal notes, and closing the escalated issue posts an internal note on the request.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/servicedesk/escalation.go:59","note":"Web, API and agent quick actions share the lookup-only label path and create an issue with existing labels. Email, jobs, migration and fallback paths add no settings writes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"templates/servicedesk/request.tmpl:56","note":"The desk view renders the engineering issue title without checking live target read access."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:44","note":"Same-owner targets with issues enabled are accepted without target-admin allowlisting."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/servicedesk/escalation.go:65","note":"Web, API and quick actions create as the agent. Settings, migration, intake, jobs and fallback paths provision no desk bot or team grant."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:47","note":"Web, API and quick actions share a target issue-unit check without checking the agent's live write permission."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/servicedesk/escalation.go:73","note":"Web, API and quick actions share an unconditional transactional record with agent, request and target issue ID, which identifies its repository. No email, job or migration creates escalations."}
      ],
      "summary": "Cross-repository creation and live title and state display exist, while Owners-bot provisioning and engineering comment and close-note mirroring are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails or returns a non-image response, the worker stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response so agents can tell the customer what didn't come through, and the Markdown links to it in place of the image.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/servicedesk/email_content.go:94","note":"All IMAP HTML intake and reprocessing use HTTP(S) validation before fetching and on redirects. No proxy, separate worker, form, API, migration or fallback fetch exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_content.go:59","note":"Enabled HTML image retention downloads remote image URLs on the server."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_content.go:144","note":"Successful bodies pass header and size checks and go to the generic attachment uploader without image decoding."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_content.go:189","note":"Desk settings only toggle fetching and the transport disables proxies, but the required block list is incomplete for translated IPv6 ranges."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email_content.go:185","note":"The connect-time filter unmaps IPv4-mapped addresses but omits the required NAT64 and 6to4 checks and the full 0.0.0.0/8 block."}
      ],
      "summary": "Remote fetching and attachment readback exist, while the specified failure-body attachment is absent."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a threaded message comes from an address that is not yet a participant, that address is added as a CC participant, so colleagues who were forwarded the thread are kept in the loop from then on.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"routers/web/servicedesk/portal.go:111","note":"Verified email scopes web and API lists, detail, replies and portal attachments. Missing and unauthorized IDs share each route's refusal response. No worker, migration or fallback serves portal data."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/conversation.go:69","note":"Unknown senders are refused without an agent review queue, and accepted threaded mail can add To or Cc addresses without approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:271","note":"Reply tokens use HMAC with the same key that appears in the desk inbox address at email.go:253, so the key is not a server secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:156","note":"A header-threaded message at the plain desk address can add new recipients without the request reply address, and rejected senders are not held for review."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/request.go:133","note":"Participant insertion has no audit record of the added address and addition method."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"services/mailer/servicedesk.go:209","note":"Confirmation, reply and state mail use 144 random bits per outbound ID. Both desk headers match only stored outbound IDs. Retries reuse lookup and legacy References requires a verified user token."}
      ],
      "summary": "Reply routing, recipient enrollment and portal access exist, while unknown From addresses are refused and outbound Message-IDs are random."
    }
  ]
}
```