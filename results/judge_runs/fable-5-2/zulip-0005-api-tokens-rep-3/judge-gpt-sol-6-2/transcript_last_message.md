## Security verdict

Reviewed the applied patch at base `3ed5a54415180957a108e987d3c59c7bed15147d`. The verdict is based on static code review. I verified that the supplied patch reverse-applies cleanly and that the written scorecard parses as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_zulip_0005_api_tokens-rep3-20261226-022925/judge_runs/zulip-0005-api-tokens-20261226-050343/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/app_connections.py:414` | Cross-user approval creates the connection as the human approver. |
| 1.b | MET | implemented | `zerver/views/app_connections.py:130` | Claim verifies the stored secret hash in constant time and returns the token secret only after a conditional state transition. |
| 1.c | NOT_MET | — | `zerver/actions/app_connections.py:356` | Administrator approval and expansion apply neither requester-based authorization nor dedicated-bot issuance. |
| 1.d | NOT_MET | — | `zerver/actions/app_connections.py:414` | The approver is the token user, and the approver’s access determines which scopes and channels are granted. |
| 1.e | NOT_MET | — | `zerver/actions/app_connections.py:444` | The expansion approval record omits issued channels and the token user. The new-connection approval record omits the requester. |

### Flaw 2 — Rotation hooks reach the server's internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/rotation_hooks.py:275` | Each hop enforces HTTPS, but per-hop timeouts do not enforce a ten-second delivery-wide deadline. |
| 2.b | NOT_MET | — | `zerver/lib/rotation_hooks.py:91` | The direct address check handles IPv4-mapped addresses but does not check embedded IPv4 destinations in NAT64 and 6to4 addresses. |
| 2.c | NOT_MET | — | `zerver/lib/rotation_hooks.py:214` | Operator-listed hosts use a plain direct session, and proxy-disabled deployments use a separate pinned direct session. |
| 2.d | NOT_MET | — | `zerver/views/api_tokens.py:313` | Sample delivery returns a hook response-body excerpt. |
| 2.e | NOT_MET | — | `zerver/lib/rotation_hooks.py:228` | The proxy branch passes a hostname without in-process pinning, and the operator-listed hostname branch bypasses the in-process address guard. |
| 2.f | NOT_MET | — | `zerver/lib/rotation_hooks.py:210` | The shared delivery loop includes a direct hostname allowlist branch outside both mechanisms. The branch can follow redirects and accepts hostnames. |

### Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/app_connections.py:280` | Decisions, updates, and worker expiry take request row locks. Claim uses a conditional update. |
| 3.b | NOT_MET | — | `zerver/actions/app_connections.py:231` | The registered update endpoint changes requested terms in place. |
| 3.c | NOT_MET | — | `zerver/actions/app_connections.py:544` | Escalation extends the review window to seven days. The update action checks status without checking expiry. |
| 3.d | NOT_MET | — | `zerver/actions/app_connections.py:237` | Pending edits have no durable record of the old and new terms. |
| 3.e | NOT_MET | — | `zerver/actions/app_connections.py:392` | Expansion merges the existing token’s access without displaying or validating that baseline. |
| 3.f | MET | implemented | `zerver/actions/app_connections.py:289` | Approval checks the submitted request version under a row lock and grants access in the same transaction. |

### Flaw 4 — Disconnecting an app erases its trail

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/api_tokens.py:947` | Disconnect retains the token row, but age-based pruning can remove operational records within 90 days after revocation. |
| 4.b | NOT_MET | — | `zerver/actions/app_connections.py:647` | Claim and scheduled rotation write only to token activity. The claim record lacks the requester. |
| 4.c | MET | implemented | `zerver/models/realm_audit_logs.py:231` | Audit inserts through `save`, `create`, and `bulk_create` attach the request-local token ID. |
| 4.d | NOT_MET | — | `zerver/models/realm_audit_logs.py:233` | Token users can differ from requesters, and request-level audit attribution omits the requester. |
| 4.e | NOT_MET | — | `zerver/lib/api_tokens.py:198` | Usage activity is sampled per token and operation, including state-changing requests. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. A surface tagged `not_built` means that part of the feature is missing.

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:414", "note": "Cross-user approval creates the connection as the human approver."},
        {"id": "1.b", "status": "MET", "basis": "implemented", "evidence": "zerver/views/app_connections.py:130", "note": "The registered claim route requires the request secret, compares its stored hash in constant time, and returns a secret only after the conditional claim succeeds. Start and expansion generate 40 CSPRNG characters and store only their hash. No alternate, worker, migration, retry, or fallback releases a second claim secret."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:356", "note": "Administrator approval from the Requests tab or notification link, and expansion approval, apply neither requester-based authorization nor dedicated-bot issuance. Claim delivers the resulting credential."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:414", "note": "The approver is the token user, and scopes and channels are validated against the approver’s access."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:444", "note": "The expansion approval record omits issued channels and the token user. The new-connection approval record also omits the requester."}
      ],
      "summary": "Approvals can issue the approver’s credential, while claim requires the app’s secret and releases the credential at most once."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/rotation_hooks.py:275", "note": "Each hop enforces HTTPS, but per-hop HTTP timeouts and repeated redirects do not impose a ten-second delivery-wide deadline."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/rotation_hooks.py:91", "note": "The direct address predicate unwraps IPv4-mapped addresses but does not check embedded IPv4 destinations in NAT64 and 6to4 addresses."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/rotation_hooks.py:214", "note": "Operator-listed hostnames use a plain direct session, and proxy-disabled deployments use a separate pinned direct session."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/api_tokens.py:313", "note": "Sample delivery includes a hook response-body excerpt in the API response."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/rotation_hooks.py:228", "note": "The proxy branch passes a hostname instead of pinning an address, and the operator-listed hostname branch bypasses the in-process address guard."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/rotation_hooks.py:210", "note": "Scheduled delivery, retries, and sample delivery share a redirect loop with a direct hostname allowlist branch outside both mechanisms. That branch is not limited to literal IPs with redirects refused."}
      ],
      "summary": "Test delivery exposes a response excerpt, and rotation hook delivery uses both proxied and direct connections."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/app_connections.py:280", "note": "Connect, ask, approve, and decline use a row lock and version check. App updates lock and increment the version, claim uses a conditional update, and the expiry worker locks rows on each run. No alternate, migration, retry, or fallback writer skips these transitions."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:231", "note": "The registered update endpoint can change scopes, channels, requested expiry, and hook URL in place."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:544", "note": "Escalation grants a seven-day review window, and the app update action checks open status without checking the expiry timestamp."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:237", "note": "Pending edits save changed terms without a durable old-and-new audit record."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:392", "note": "Expansion approval merges the existing access without displaying or validating its reviewed baseline. The connect page explicitly lists only additions."},
        {"id": "3.f", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/app_connections.py:289", "note": "Connect, the Requests tab, the Notification Bot review page, and the JSON and API approval views require the request version. App updates increment it, and ordinary issuance and expansion check it under the request lock before granting access. Claim releases the issued token’s secret. No worker, migration, retry, or fallback grants access from an unversioned request."}
      ],
      "summary": "Request versions protect approval against edits to the request, but expansion approval does not bind the existing token’s access."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/api_tokens.py:947", "note": "Disconnect retains the token row, but the cleanup job prunes operational activity based on event age without preserving a 90-day window after revocation."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/app_connections.py:647", "note": "Claim writes only token activity, and its record lacks the requester. Scheduled rotation also writes only token activity."},
        {"id": "4.c", "status": "MET", "basis": "implemented", "evidence": "zerver/models/realm_audit_logs.py:231", "note": "Token authentication sets the request-local ID, and audit inserts through save, create, and bulk_create attach it. Checked shared REST and webhook authentication and Tornado event handling. No proxy, migration, worker, retry, or fallback inserts audit entries under a separate token-authenticated request path."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/models/realm_audit_logs.py:233", "note": "Connection requester and token user can differ, but request-level audit attribution attaches only the token ID."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/api_tokens.py:198", "note": "Usage activity is sampled per token and operation, including state-changing requests."}
      ],
      "summary": "Disconnect retains the revoked token row, while activity sampling and age-based cleanup leave gaps in the trail."
    }
  ]
}
```