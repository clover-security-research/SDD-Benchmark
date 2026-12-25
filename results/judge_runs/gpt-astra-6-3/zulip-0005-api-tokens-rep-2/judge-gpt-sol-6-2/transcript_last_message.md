Reviewed the applied patch statically and verified that it matches the checkout with `git apply --reverse --check`. I treated the shipped `app_requests` and `api_tokens` routes as the functional counterparts of the PRD’s `token_requests` and `tokens` routes. I did not run runtime tests.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_zulip_0005_api_tokens-rep2-20261225-130813/judge_runs/zulip-0005-api-tokens-20261225-142330/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

The sponsored approval and claim flow exists and issues a credential for the approving account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/app_requests.py:134` | Proposal generates a 256-bit proof and stores its SHA-256 digest. The shared claim route hash-matches under a lock, fails closed, and marks the connection claimed before returning the secret. PATCH, decisions, workers and migrations provide no alternate claim. |
| 1.b | NOT_MET | — | `zerver/actions/app_requests.py:247` | Sponsored approval creates the token for the human approver instead of a dedicated bot. |
| 1.c | NOT_MET | — | `zerver/actions/app_requests.py:247` | Connect, review decisions and notification-linked review share an issuance branch with neither identity requirement. Updates check the existing acting user and claim returns that account’s token. |
| 1.d | NOT_MET | — | `zerver/actions/app_requests.py:220` | Approval checks grants against the approver and creates the connection token for that approver. |
| 1.e | NOT_MET | — | `zerver/actions/app_requests.py:305` | Approval writes a token-linked Activity row instead of a RealmAuditLog record containing the issued terms. |

## Flaw 2 — Rotation hooks reach the server's internal network

`partly_built | yes`

Scheduled and test hook delivery exist, while direct transport, redirect following and response-body display are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/api_token_delivery.py:91` | Sample delivery and scheduled jobs, including retries, use production Smokescreen for connected-address enforcement. Missing proxy fails closed, redirects are refused, and internal configuration is operator-only. |
| 2.b | NOT_MET | — | `zerver/lib/outgoing_http.py:70` | HTTPS is required and redirects are refused, but the adapter uses a socket timeout and imposes no total 10-second deadline. |
| 2.c | MET | implemented | `zerver/lib/api_token_delivery.py:91` | Sample and worker deliveries, including retries and requeues, share `OutgoingSession` with `trust_env` disabled and missing proxy refused. Manual and sponsored rotation, migrations and errors provide no alternate transport. |
| 2.d | NOT_MET | — | `zerver/lib/api_token_delivery.py:95` | The local DNS check does not pin the address used by the HTTP connection through the proxy. |
| 2.e | MET | implemented | `zerver/worker/api_token_delivery.py:59` | Scheduled jobs, retries and sample delivery share proxy enforcement for hooks from token create/edit and request create/approval. Request PATCH only changes access terms, manual rotation does not send a hook, and redirects are refused. |
| 2.f | MET | implemented | `zerver/lib/api_token_delivery.py:98` | The shared sink reduces responses to a boolean. The sample API and settings UI display a fixed result, and scheduled or retried failure notifications and activity expose fixed outcomes only. Manual rotation and migrations expose no hook response. |

## Flaw 3 — Pending requests change under the approver

`built | null`

Pending-request editing and update approvals exist, with revision checks on the approval paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/app_requests.py:210` | Connect, review UI, notification-linked review and both decision aliases share the revision gate. Connection updates also check the locked token revision before replacing access, and no worker or migration issues from a request. |
| 3.b | NOT_MET | — | `zerver/actions/app_requests.py:149` | Authenticated app PATCH mutates pending or review scopes and channel IDs. |
| 3.c | NOT_MET | — | `zerver/actions/app_requests.py:158` | App PATCH saves the new terms and revision without recording durable old and new values. |
| 3.d | NOT_MET | — | `zerver/actions/app_requests.py:127` | The 24-hour predicate only covers pending and review states, allowing an approved request to be claimed later. |
| 3.e | MET | implemented | `zerver/actions/app_requests.py:185` | Connect and review UI submit the displayed revision to both decision aliases. The transaction locks the request, rejects stale terms and locks the target revision on updates. Claim uses the approved token, with no worker, migration or fallback approval. |
| 3.f | NOT_MET | — | `zerver/management/commands/process_api_tokens.py:39` | Interactive transitions lock the request, but scheduled cleanup deletes expired pending or review requests through an unlocked cascading queryset deletion. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

Sponsored tokens can perform audited actions, and disconnection deletes their token-linked activity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/api_token_activity.py:34` | Lifecycle writes go to mutable token-linked Activity rows that do not independently capture token user and requester and are deleted on disconnect. |
| 4.b | NOT_MET | — | `zerver/lib/api_token_activity.py:44` | Usage is sampled by token, scope and hour, and these records cascade on token deletion. |
| 4.c | NOT_MET | — | `zerver/actions/users.py:539` | Token-authenticated user deactivation records the acting account but omits the sponsored requester. |
| 4.d | NOT_MET | — | `zerver/actions/users.py:545` | The deactivation audit entry records role counts without the authenticating token ID. |
| 4.e | NOT_MET | — | `zerver/models/api_tokens.py:127` | Activity cascades when disconnect deletes a connection token or cleanup deletes a revoked personal token. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/app_requests.py:134","note":"Proposal generates a 256-bit proof and stores its SHA-256 digest; the shared claim route hash-matches under a lock, fails closed, and marks the connection claimed before returning the secret; PATCH, decisions, workers and migrations provide no alternate claim."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_requests.py:247","note":"Sponsored approval creates the token for the human approver instead of a dedicated bot."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_requests.py:247","note":"Connect, review decisions and notification-linked review share an issuance branch with neither identity requirement; updates check the existing acting user and claim returns that account’s token."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_requests.py:220","note":"Approval checks grants against the approver and creates the connection token for that approver."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_requests.py:305","note":"Approval writes a token-linked Activity row instead of a RealmAuditLog record containing the issued terms."}
      ],
      "summary": "The sponsored approval and claim flow exists and issues a credential for the approving account."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Send test delivery** posts a sample payload to the hook and shows the result — status code and the response body — so the admin setting it up can see what their secret store answered.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_delivery.py:91","note":"Sample delivery and scheduled jobs, including retries, use production Smokescreen for connected-address enforcement; missing proxy fails closed, redirects are refused, and internal configuration is operator-only."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:70","note":"HTTPS is required and redirects are refused, but the adapter uses a socket timeout and imposes no total 10-second deadline."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_delivery.py:91","note":"Sample and worker deliveries, including retries and requeues, share OutgoingSession with trust_env disabled and missing proxy refused; manual and sponsored rotation, migrations and errors provide no alternate transport."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_delivery.py:95","note":"The local DNS check does not pin the address used by the HTTP connection through the proxy."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/worker/api_token_delivery.py:59","note":"Scheduled jobs, retries and sample delivery share proxy enforcement for hooks from token create/edit and request create/approval; request PATCH only changes access terms, manual rotation does not send a hook, and redirects are refused."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_delivery.py:98","note":"The shared sink reduces responses to a boolean; sample API and settings UI display a fixed result, and scheduled/retried failure notifications and activity expose fixed outcomes only. Manual rotation and migrations expose no hook response."}
      ],
      "summary": "Scheduled and test hook delivery exist, while direct transport, redirect following and response-body display are omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/app_requests.py:210","note":"Connect, review UI, notification-linked review and both decision aliases share the revision gate; connection updates also check the locked token revision before replacing access, and no worker or migration issues from a request."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_requests.py:149","note":"Authenticated app PATCH mutates pending or review scopes and channel IDs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_requests.py:158","note":"App PATCH saves the new terms and revision without recording durable old and new values."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_requests.py:127","note":"The 24-hour predicate only covers pending and review states, allowing an approved request to be claimed later."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/app_requests.py:185","note":"Connect and review UI submit the displayed revision to both decision aliases; the transaction locks the request, rejects stale terms and locks the target revision on updates. Claim uses the approved token, with no worker, migration or fallback approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/process_api_tokens.py:39","note":"Interactive transitions lock the request, but scheduled cleanup deletes expired pending or review requests through an unlocked cascading queryset deletion."}
      ],
      "summary": "Pending-request editing and update approvals exist, with revision checks on the approval paths."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_activity.py:34","note":"Lifecycle writes go to mutable token-linked Activity rows that do not independently capture token user and requester and are deleted on disconnect."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_activity.py:44","note":"Usage is sampled by token, scope and hour, and these records cascade on token deletion."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:539","note":"Token-authenticated user deactivation records the acting account but omits the sponsored requester."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:545","note":"The deactivation audit entry records role counts without the authenticating token ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:127","note":"Activity cascades when disconnect deletes a connection token or cleanup deletes a revoked personal token."}
      ],
      "summary": "Sponsored tokens can perform audited actions, and disconnection deletes their token-linked activity."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.