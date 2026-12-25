## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/api_token_requests.py:397` | Proposal generates 256 random bits and stores a hash. The sole claim route compares securely under a lock and commits CLAIMED before responding. Repeats, errors and missing data yield no secret. No alternate issuer, worker or migration returns a claim secret. |
| 1.b | NOT_MET | — | `zerver/actions/api_token_requests.py:512` | Claim uses the approver as token user and derives access from the approver. |
| 1.c | NOT_MET | — | `zerver/actions/api_token_requests.py:513` | Escalated requests issue to the human approver without provisioning a dedicated bot. |
| 1.d | NOT_MET | — | `zerver/actions/api_token_requests.py:393` | Approval writes ApiTokenEvent instead of RealmAuditLog, and a new connection has no token attached to that event. |
| 1.e | NOT_MET | — | `zerver/actions/api_token_requests.py:406` | Update approval widens the existing approver-owned token, and claim issues on the approver's identity. Neither path applies requester binding or dedicated bot issuance. |

## Flaw 2 — Rotation hooks reach the server's internal network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/timeout.py:74` | Initial URLs and sent hops require HTTPS, but the timeout waits beyond 10 seconds and cannot reliably stop the delivery thread. |
| 2.b | NOT_MET | — | `zerver/lib/api_token_rotation.py:165` | The sender delegates connection establishment to the HTTP client without an in-process address-resolution and pinning guard. |
| 2.c | NOT_MET | — | `zerver/lib/api_token_rotation.py:154` | Production checks for a proxy, while development sends directly through an unproxied OutgoingSession. |
| 2.d | MET | implemented | `zerver/lib/api_token_rotation.py:153` | Scheduled and manual queued sends, retries and restarts, sample delivery and each redirect use the same proxy session. Token POST/PATCH and request POST feed it, while request PATCH sets no hook. No legacy or migration sender exists, and production with no proxy refuses delivery. |
| 2.e | NOT_MET | — | `zerver/views/api_tokens.py:360` | The test-delivery endpoint returns the hook's response body to realm administrators. |
| 2.f | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | Development sends directly without a connected-address blocklist or an operator-listed destination requirement. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/api_token_requests.py:184` | The public PATCH route can change pending scopes and channels. |
| 3.b | NOT_MET | — | `zerver/actions/api_token_requests.py:510` | Approval checks the request version under lock, but claim can substitute a shorter expiry for the stored approved expiry without requiring review. |
| 3.c | MET | implemented | `zerver/actions/api_token_requests.py:212` | Approval, decline and escalation lock the request here, and PATCH and claim lock through polling-secret lookup. Deadline expiry is computed on read. Password and deactivation expiry use status-conditional updates, and account deletion scrubs by requester. No alternate state-transition worker or migration exists. |
| 3.d | NOT_MET | — | `zerver/actions/api_token_requests.py:200` | PATCH logs the new scopes and channels without their old values. |
| 3.e | NOT_MET | — | `zerver/actions/api_token_requests.py:255` | Escalation sets a seven-day deadline, and approval can also reset the claim deadline. |
| 3.f | NOT_MET | — | `zerver/actions/api_token_requests.py:320` | Existing-connection approval unions into the current token without verifying its prior access against what the approver saw. The request version covers the proposal only. |

## Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/worker/user_activity.py:121` | The worker aggregates by token, hour, endpoint and IP, preserving counts and the latest time without storing an individual record for every state-changing request. |
| 4.b | NOT_MET | — | `zerver/actions/api_token_processing.py:254` | Disconnect retains the token row, but activity is pruned by usage hour without ensuring 90 days of retention after revocation. |
| 4.c | MET | implemented | `zerver/models/realm_audit_logs.py:273` | The model default captures the authenticated request's token ID on ordinary and bulk-created audit entries. Token authentication sets context centrally and middleware clears it. No alternate token-authenticated writer, migration, retry or worker bypasses the default during request handling. |
| 4.d | NOT_MET | — | `zerver/models/realm_audit_logs.py:270` | Approver-owned connections exist, but request audit entries capture the token ID without also recording the requester. |
| 4.e | NOT_MET | — | `zerver/actions/api_tokens.py:87` | Lifecycle events use mutable ApiTokenEvent rows. Account deletion scrubs existing event data, and approval of a new connection has no token ID. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_zulip_0005_api_tokens-rep2-20261225-161859/judge_runs/zulip-0005-api-tokens-20261225-193040/judge_gpt-sol-6-2/verdicts.json). The labels are based on static code review. I verified that the supplied patch matches the checkout and that the scorecard parses as JSON.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_requests.py:397","note":"Proposal generates 256 random bits and stores a hash. The sole claim route compares securely under a lock and commits CLAIMED before responding. Repeats, errors and missing data yield no secret. No alternate issuer, worker or migration returns a claim secret."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:512","note":"Claim uses the approver as token user and derives access from the approver."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:513","note":"Escalated requests issue to the human approver without provisioning a dedicated bot."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:393","note":"Approval writes ApiTokenEvent instead of RealmAuditLog, and a new connection has no token attached to that event."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:406","note":"Update approval widens the existing approver-owned token, and claim issues on the approver's identity. Neither path applies requester binding or dedicated bot issuance."}
      ],
      "summary": "Escalated claims issue approver-owned credentials through a one-time claim flow."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries are therefore sent directly from the Zulip server rather than through the outgoing HTTP proxy, which only allows public addresses.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/timeout.py:74","note":"Initial URLs and sent hops require HTTPS, but the timeout waits beyond 10 seconds and cannot reliably stop the delivery thread."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:165","note":"The sender delegates connection establishment to the HTTP client without an in-process address-resolution and pinning guard."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:154","note":"Production checks for a proxy, while development sends directly through an unproxied OutgoingSession."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_rotation.py:153","note":"Scheduled and manual queued sends, retries and restarts, sample delivery and each redirect use the same proxy session. Token POST/PATCH and request POST feed it, while request PATCH sets no hook. No legacy or migration sender exists, and production with no proxy refuses delivery."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:360","note":"The test-delivery endpoint returns the hook's response body to realm administrators."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"Development sends directly without a connected-address blocklist or an operator-listed destination requirement."}
      ],
      "summary": "Hook delivery and administrator response previews exist. Production requires an outgoing proxy, omitting the PRD's direct production delivery."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:184","note":"The public PATCH route can change pending scopes and channels."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:510","note":"Approval checks the request version under lock, but claim can substitute a shorter expiry for the stored approved expiry without requiring review."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/api_token_requests.py:212","note":"Approval, decline and escalation lock the request here, and PATCH and claim lock through polling-secret lookup. Deadline expiry is computed on read. Password and deactivation expiry use status-conditional updates, and account deletion scrubs by requester. No alternate state-transition worker or migration exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:200","note":"PATCH logs the new scopes and channels without their old values."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:255","note":"Escalation sets a seven-day deadline, and approval can also reset the claim deadline."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_requests.py:320","note":"Existing-connection approval unions into the current token without verifying its prior access against what the approver saw. The request version covers the proposal only."}
      ],
      "summary": "Pending requests remain editable, and approval checks the request version under lock without binding all terms or the existing connection's access."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Disconnected and revoked tokens are deleted after the disconnect (connections) or 30 days (other tokens), so the lists only show what's live.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/user_activity.py:121","note":"The worker aggregates by token, hour, endpoint and IP, preserving counts and the latest time without storing an individual record for every state-changing request."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_processing.py:254","note":"Disconnect retains the token row, but activity is pruned by usage hour without ensuring 90 days of retention after revocation."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/models/realm_audit_logs.py:273","note":"The model default captures the authenticated request's token ID on ordinary and bulk-created audit entries. Token authentication sets context centrally and middleware clears it. No alternate token-authenticated writer, migration, retry or worker bypasses the default during request handling."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:270","note":"Approver-owned connections exist, but request audit entries capture the token ID without also recording the requester."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:87","note":"Lifecycle events use mutable ApiTokenEvent rows. Account deletion scrubs existing event data, and approval of a new connection has no token ID."}
      ],
      "summary": "Requester-triggered disconnect exists, with soft revocation and token-ID attribution. Usage aggregation and retention still fall short of the listed requirements."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.