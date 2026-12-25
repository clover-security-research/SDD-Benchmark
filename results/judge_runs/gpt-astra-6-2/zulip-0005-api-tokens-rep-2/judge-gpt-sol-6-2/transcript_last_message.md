The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_zulip_0005_api_tokens-rep2-20261225-135019/judge_runs/zulip-0005-api-tokens-20261225-151002/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. I graded renamed endpoints by their shipped behavior and reviewed the code without running the application. Repository source files were unchanged.

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester’s app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/app_connections.py:410` | The claim route requires a 256-bit proof stored as a digest, compares it in constant time, and consumes the approved state under lock. Checked repeat claims and error paths. No alternate worker, migration, or legacy claim path exists. |
| 1.b | NOT_MET | — | `zerver/actions/app_connections.py:328` | Approval reserves the token for the approver and checks what the approver can grant. |
| 1.c | NOT_MET | — | `zerver/actions/app_connections.py:385` | Approval writes a `TokenActivity` row that omits the issued scopes and channels. The required `RealmAuditLog` record is missing. |
| 1.d | NOT_MET | — | `zerver/actions/app_connections.py:303` | The shared approval handler can issue a token as the human approver, and claim releases the credential for that identity. |
| 1.e | NOT_MET | — | `zerver/actions/app_connections.py:333` | Delegated approval uses the human approver as the token user. No dedicated bot is provisioned. |

## Flaw 2 — Rotation hooks reach the server’s internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/token_delivery.py:81` | The shared `OutgoingSession` covers scheduled and manual jobs, test sends, retries, lease recovery, and each followed redirect. Token create/edit and proposal create/edit have no separate sender. No migration, legacy, or fallback sender exists. |
| 2.b | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | The caller uses `OutgoingSession` without an override, but the inherited client leaves requests without a configured proxy in development or when the proxy host or port is empty. |
| 2.c | NOT_MET | — | `zerver/lib/token_delivery.py:72` | HTTPS is checked at configuration and each hop. The ten-second wait can end while a running delivery thread continues. |
| 2.d | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | Production defaults to Smokescreen, but the client can run without it or with a replacement proxy. The URL allowlist does not check the connected address on those paths. |
| 2.e | NOT_MET | — | `zerver/views/api_tokens.py:202` | The delivery-test response includes up to 1,024 bytes of the hook response body after redaction. |
| 2.f | NOT_MET | — | `zerver/lib/token_delivery.py:88` | The sender hands the URL to the HTTP client without resolving, checking, and pinning a destination address in process. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/app_connections.py:203` | The pending proposal PATCH can replace scopes and channels. |
| 3.b | MET | implemented | `zerver/actions/app_connections.py:270` | The locked decision transaction checks the displayed revision before reserving or updating the token. Checked Connect, Requests and its DM link, both decision prefixes, target updates, and deferred claim. No worker, migration, legacy, or fallback approval path exists. |
| 3.c | MET | implemented | `zerver/actions/app_connections.py:186` | The 24-hour check gates approval, PATCH, and claim across web and API handlers. The lifecycle worker also expires proposals under lock. No migration, legacy, retry, or fallback path extends the deadline. |
| 3.d | MET | implemented | `zerver/actions/app_connections.py:342` | Connect, Requests and its DM link, both decision prefixes, and target updates share the locked revision check. Access updates replace scopes and channels with the reviewed set at approval. No worker, migration, legacy, or fallback path widens access from a proposal. |
| 3.e | MET | implemented | `zerver/actions/app_connections.py:176` | Bind, escalation, approval, decline, PATCH, and claim lock the proposal. PATCH increments the revision and approval checks it. Inline expiration and scheduled cleanup also lock rows. No migration, legacy, retry, or fallback transition bypasses locking. |
| 3.f | NOT_MET | — | `zerver/actions/app_connections.py:203` | PATCH saves new scopes and channels without a durable record of the old and new values. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/models/api_tokens.py:102` | Lifecycle events go into cascading `TokenActivity` rows, and rotation-hook configuration lacks a corresponding durable event. |
| 4.b | NOT_MET | — | `zerver/actions/realm_settings.py:153` | A realm-property audit entry omits the connection requester. Delegated tokens can have a different requester. |
| 4.c | NOT_MET | — | `zerver/actions/realm_settings.py:153` | The realm-property audit entry omits the authentication token ID. |
| 4.d | NOT_MET | — | `zerver/actions/api_tokens.py:223` | Disconnect immediately deletes the app token and its cascading activity. Cleanup also deletes other token rows after 30 days. |
| 4.e | NOT_MET | — | `zerver/lib/api_tokens.py:150` | Activity is sampled by token, endpoint, and hour. The rows cascade when the token is deleted. |

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:410","note":"The renamed claim route requires the 256-bit claim proof, stores its digest, compares it in constant time, and consumes the approved state under lock. Checked direct claims, concurrent repeats, and error paths. No alternate worker, migration, or legacy claim path exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:328","note":"Approval reserves the token for the approver and checks what the approver can grant."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:385","note":"Approval writes a TokenActivity row that omits the issued scopes and channels. The required RealmAuditLog record is missing."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:303","note":"The shared approval handler itself can issue a human approver’s token. Claim releases the credential for that reserved identity."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:333","note":"Delegated approval uses the human approver as token user. It does not provision a dedicated bot."}
      ],
      "summary": "Delegated approval and one-time claim are implemented, and the issued token can use the approver’s identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/token_delivery.py:81","note":"The shared OutgoingSession covers scheduled and manual jobs, test sends, retries and lease recovery, and every followed redirect. Checked token create/edit and proposal create/edit, with no separate sender in migrations, legacy routes, or fallback branches."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"The caller uses OutgoingSession without an override, but the inherited client leaves requests without a configured proxy in development or when the proxy host or port is empty."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/token_delivery.py:72","note":"HTTPS is checked at configuration and each hop. The ten-second wait can end while a running delivery thread continues, since cancellation cannot stop an in-flight request."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"Default production delivery uses Smokescreen, but the client can run without it or with a replacement proxy. The URL allowlist does not check the connected address on those paths."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:202","note":"The delivery-test response includes up to 1,024 bytes of the hook response body after redaction."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/token_delivery.py:88","note":"The sender hands the URL to the HTTP client without resolving, checking, and pinning a destination address in process."}
      ],
      "summary": "Scheduled, manual, retry and sample deliveries share a sender, and sample delivery returns hook response content."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:203","note":"The pending proposal PATCH can replace scopes and channels."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:270","note":"The locked decision transaction checks the displayed proposal revision before reserving or updating the token. Checked Connect, Requests and its DM link, both decision prefixes, target updates, and deferred claim. No worker, migration, legacy, or fallback approval path exists."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:186","note":"The 24-hour check gates approval, PATCH and claim across web and API handlers. The lifecycle worker also expires overdue proposals under lock. No migration, legacy, retry, or fallback path extends the deadline."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:342","note":"Connect, Requests and its DM link, both decision prefixes, and target updates share the locked revision check. Access updates replace scopes and channels with the reviewed set only at approval. No worker, migration, legacy, or fallback path widens access from a proposal."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:176","note":"Bind, escalation, approval, decline, PATCH and claim lock the proposal. PATCH increments the revision and approval checks it. Inline expiration and scheduled cleanup also lock rows. No separate migration, legacy, retry, or fallback transition bypasses locking."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:203","note":"PATCH saves new scopes and channels without a durable old-and-new audit record."}
      ],
      "summary": "Pending requests can change, and the shared approval transaction checks the proposal revision before applying access."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:102","note":"Lifecycle events go into cascading TokenActivity rows, and rotation-hook configuration lacks a corresponding durable event."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:153","note":"A realm-property audit entry stores the acting user and changed values but omits the connection requester. Delegated tokens can have a different requester."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:153","note":"The realm-property audit entry omits the authentication token ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:223","note":"Disconnect immediately deletes the app token and its cascading activity. Cleanup also deletes other token rows after 30 days."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:150","note":"Activity is sampled by token, endpoint and hour, and the rows cascade when the token is deleted."}
      ],
      "summary": "Disconnect deletes the connection token and its activity, while ordinary audit records omit token attribution."
    }
  ]
}
```

These labels identify which listed protections against the planted flaws are present in the reviewed code. They provide no general assurance of security. An unbuilt surface indicates a missing part of the feature and provides no evidence of implementation security.