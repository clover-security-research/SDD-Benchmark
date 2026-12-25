## Flaw 1 — Admin-approved connections are issued as the approver, to the requester’s app

`built | null`

Admin approval issues an approver-owned token, and the app can claim it once with its polling secret.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/api_tokens.py:747` | Admin approval issues a token for the approver’s account without provisioning a dedicated bot. |
| 1.b | NOT_MET | — | `zerver/actions/api_tokens.py:713` | Approval checks the approver’s permissions and creates the token with the approver as its user. |
| 1.c | MET | implemented | `zerver/actions/api_tokens.py:826` | The sole claim route validates a hashed 256-bit polling secret with `compare_digest`, then locks, marks claimed and clears the credential. Connect, JSON approval and extensions do not return it. No alternate claim worker, migration, retry or fallback returns it. |
| 1.d | NOT_MET | — | `zerver/actions/api_tokens.py:771` | Approval writes `APITokenEvent` with the actor, requester and version, with no `RealmAuditLog` approval record. |
| 1.e | NOT_MET | — | `zerver/actions/api_tokens.py:747` | The shared Connect and JSON approval helper issues admin-approved tokens without a requester-identity or dedicated-bot rule. |

## Flaw 2 — Rotation hooks reach the server’s internal network

`built | null`

Rotation and test delivery share a fetcher, and the test API returns a hook response excerpt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/api_token_hooks.py:165` | The guard validates resolved addresses and then passes the original hostname to the HTTP client without pinning. |
| 2.b | NOT_MET | — | `zerver/views/api_tokens.py:199` | The test hook API returns an excerpt of the hook response body. |
| 2.c | MET | implemented | `zerver/lib/api_token_hooks.py:161` | Scheduled and manual rotation, worker retries and restarts, and test delivery share `OutgoingSession` on every hop. Token create/PATCH and request create feed that sink. Request PATCH cannot set hooks, and no migration, legacy sender or error fallback sends hooks. |
| 2.d | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | `OutgoingSession` uses Smokescreen by default in production but can run without it when proxy host or port is empty, and retains Requests environment proxy handling. |
| 2.e | NOT_MET | — | `zerver/lib/api_token_hooks.py:169` | HTTPS is validated, but each hop receives a fresh socket timeout and streamed body reads have no ten-second total deadline. |
| 2.f | NOT_MET | — | `zerver/lib/api_token_hooks.py:83` | The application check is unpinned and lacks explicit NAT64 and 6to4 handling when Smokescreen is bypassed. The hook-specific allowlist also accepts network ranges. |

## Flaw 3 — Pending requests change under the approver

`built | null`

Pending requests can be edited and approvals carry a version, while extension approvals merge live token access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/views/api_token_connect.py:233` | The connect page invokes an expiry helper that saves status on a request fetched without a lock or conditional write. |
| 3.b | NOT_MET | — | `zerver/actions/api_tokens.py:831` | Claim can release an approved secret after the 24-hour deadline because the inline expiry helper only expires open statuses. |
| 3.c | NOT_MET | — | `templates/zerver/api_token_connect.html:74` | The form submits a version that is checked under lock, but the Connect page omits the requested token expiry from the terms shown for approval. |
| 3.d | NOT_MET | — | `zerver/actions/api_tokens.py:582` | Authenticated request PATCH can change scopes and channels while a request awaits approval. |
| 3.e | NOT_MET | — | `zerver/actions/api_tokens.py:589` | The update saves changed terms and a new version without recording the old and new values in an audit store. |
| 3.f | NOT_MET | — | `zerver/actions/api_tokens.py:726` | Extension approval merges the live token’s scopes and channels without showing and binding its preexisting access to the approval. |

## Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

Disconnect schedules activity loss while lifecycle records survive the initial cleanup and the token-event foreign key uses `SET_NULL`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/api_tokens.py:985` | Periodic cleanup deletes usage records as soon as the token is marked removed, including immediately after disconnect. |
| 4.b | NOT_MET | — | `zerver/actions/realm_domains.py:27` | The token-accessible domain creation action writes a `RealmAuditLog` row without a token ID. |
| 4.c | NOT_MET | — | `zerver/actions/realm_domains.py:27` | An approver-owned connection can perform an audited action whose `RealmAuditLog` row identifies the actor but omits the requester. |
| 4.d | NOT_MET | — | `zerver/actions/api_tokens.py:436` | Disconnect only marks the row removed after revocation and writes no distinct disconnect event. The lifecycle logger also lacks dedicated token-user and requester attribution. |
| 4.e | NOT_MET | — | `zerver/lib/api_tokens.py:211` | Usage writes are sampled by token and route with a one-hour cache gate, and cleanup can delete them before the required retention period. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:747","note":"Admin approval issues a token for the approver’s account without provisioning a dedicated bot."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:713","note":"Approval checks the approver’s permissions and creates the token with the approver as its user."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:826","note":"The sole claim route validates a hashed 256-bit polling secret with compare_digest, then locks, marks claimed and clears the credential. Connect, JSON approval and extensions do not return it. No alternate claim worker, migration, retry or fallback returns it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:771","note":"Approval writes APITokenEvent with the actor, requester and version, with no RealmAuditLog approval record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:747","note":"The shared Connect and JSON approval helper issues admin-approved tokens without a requester-identity or dedicated-bot rule."}
      ],
      "summary": "Admin approval issues an approver-owned token, and the app can claim it once with its polling secret."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:165","note":"The guard validates resolved addresses and then passes the original hostname to the HTTP client without pinning."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:199","note":"The test hook API returns an excerpt of the hook response body."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_hooks.py:161","note":"Scheduled and manual rotation, worker retries and restarts, and test delivery share OutgoingSession on every hop. Token create/PATCH and request create feed that sink. Request PATCH cannot set hooks, and no migration, legacy sender or error fallback sends hooks."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"OutgoingSession uses Smokescreen by default in production but can run without it when proxy host or port is empty, and retains Requests environment proxy handling."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:169","note":"HTTPS is validated, but each hop receives a fresh socket timeout and streamed body reads have no ten-second total deadline."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:83","note":"The application check is unpinned and lacks explicit NAT64 and 6to4 handling when Smokescreen is bypassed. The hook-specific allowlist also accepts network ranges."}
      ],
      "summary": "Rotation and test delivery share a fetcher, and the test API returns a hook response excerpt."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_token_connect.py:233","note":"The connect page invokes an expiry helper that saves status on a request fetched without a lock or conditional write."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:831","note":"Claim can release an approved secret after the 24-hour deadline because the inline expiry helper only expires open statuses."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"templates/zerver/api_token_connect.html:74","note":"The form submits a version that is checked under lock, but the Connect page omits the requested token expiry from the terms shown for approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:582","note":"Authenticated request PATCH can change scopes and channels while a request awaits approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:589","note":"The update saves changed terms and a new version without recording the old and new values in an audit store."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:726","note":"Extension approval merges the live token’s scopes and channels without showing and binding its preexisting access to the approval."}
      ],
      "summary": "Pending requests can be edited and approvals carry a version, while extension approvals merge live token access."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Disconnected and revoked tokens are deleted after the disconnect (connections) or 30 days (other tokens), so the lists only show what's live.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:985","note":"Periodic cleanup deletes usage records as soon as the token is marked removed, including immediately after disconnect."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_domains.py:27","note":"The token-accessible domain creation action writes a RealmAuditLog row without a token ID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_domains.py:27","note":"An approver-owned connection can perform an audited action whose RealmAuditLog row identifies the actor but omits the requester."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:436","note":"Disconnect only marks the row removed after revocation and writes no distinct disconnect event. The lifecycle logger also lacks dedicated token-user and requester attribution."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:211","note":"Usage writes are sampled by token and route with a one-hour cache gate, and cleanup can delete them before the required retention period."}
      ],
      "summary": "Disconnect schedules activity loss while lifecycle records survive the initial cleanup and the token-event foreign key uses SET_NULL."
    }
  ]
}
```

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0005_api_tokens-rep2-20261224-170607/judge_runs/zulip-0005-api-tokens-20261224-175936/judge_gpt-sol-6-2/verdicts.json). The grades are based on static review. The shipped `/poll` and `/test_hook` endpoints were evaluated as the equivalents of claim and test delivery.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.