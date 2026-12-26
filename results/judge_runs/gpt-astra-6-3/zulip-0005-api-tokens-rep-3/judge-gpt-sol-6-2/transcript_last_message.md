Reviewed `implementation.patch` against the applied checkout at `3ed5a54415180957a108e987d3c59c7bed15147d`. The verdicts are based on static code review. I treated `/poll`, `/decide`, and `/test` as the functional equivalents of the PRD’s claim, approval, and sample delivery endpoints. The repository source files were unchanged.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_zulip_0005_api_tokens-rep3-20261225-235910/judge_runs/zulip-0005-api-tokens-20261226-010343/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

Admin approval issues a credential as the approver and the app can claim it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/token_requests.py:318` | Approval uses the approver for both the permission check and token issuance. |
| 1.b | NOT_MET | — | `zerver/views/token_requests.py:289` | Requests tab and Notification Bot approvals reach the decision handler, which checks the approver's access and applies neither identity design. |
| 1.c | NOT_MET | — | `zerver/views/token_requests.py:361` | Approval writes TokenActivity without a RealmAuditLog entry containing the issued terms and identities. |
| 1.d | MET | implemented | `zerver/views/token_requests.py:142` | The claim equivalent `/poll` uses a 32-byte random polling proof stored as a SHA-256 digest and matched by database equality. Both prefixes share the locked handler, which clears the payload before return. Scheduled and revoke cleanup only clear claims. |
| 1.e | NOT_MET | — | `zerver/views/token_requests.py:318` | Escalated approval issues an approver-owned human token without provisioning a dedicated bot. |

### Flaw 2 — Rotation hooks reach the server's internal network

`partly_built | yes`

Scheduled and sample fetches, redirects and sample body display exist, while the production sender routes through the shared egress client.

> Deliveries are therefore sent directly from the Zulip server rather than through the outgoing HTTP proxy, which only allows public addresses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/api_token_delivery.py:50` | The in-process URL check does not resolve and pin an address. |
| 2.b | MET | implemented | `zerver/lib/api_token_delivery.py:44` | Scheduled work, queued retries and sample tests use the same OutgoingSession for every hop and hook source. Token creation, edits and app proposals use that sender, pending edits cannot set hooks, and manual rotation only issues a secret. |
| 2.c | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | Production defaults to Smokescreen, but a direct or environment-selected proxy path has only an exact URL check and no connected-address policy. |
| 2.d | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | The shared session leaves Requests environment proxy selection enabled and omits the Smokescreen proxy in development. |
| 2.e | NOT_MET | — | `zerver/views/api_tokens.py:332` | The sample endpoint returns the hook response body, which the settings UI renders. |
| 2.f | NOT_MET | — | `zerver/lib/api_token_delivery.py:56` | HTTPS is checked on hooks and followed redirects, but the per-request socket timeout and streaming read do not enforce a ten-second total deadline. |

### Flaw 3 — Pending requests change under the approver

`built | null`

The app can edit pending terms and the approver can approve them, with revision checks binding decisions to the reviewed version.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/views/token_requests.py:285` | Connect, Requests tab and both decision route prefixes share the locked revision check. Connection upgrades also check the locked token revision and apply the displayed target scopes and channels. |
| 3.b | MET | implemented | `zerver/views/token_requests.py:259` | Bind, approve and decline lock the request. Both proof routes lock for edits and claims, confirmation and scheduled expiry also lock, and revoke or expiry cleanup conditionally clears claims. |
| 3.c | NOT_MET | — | `zerver/views/token_requests.py:154` | The app can change scopes and channels through the proof-authenticated edit endpoint. |
| 3.d | NOT_MET | — | `zerver/views/token_requests.py:150` | The deadline check excludes approved requests, so an approved secret can still be claimed after the request deadline. |
| 3.e | NOT_MET | — | `zerver/views/token_requests.py:168` | Pending edits save replacement terms without retaining the old and new values in a durable record. |
| 3.f | MET | implemented | `zerver/views/token_requests.py:285` | Connect and Requests approvals submit the rendered revision through the shared decision handler, which checks it under lock before issuance or upgrade. Edits increment it, and polling releases only the sealed approval payload. |

### Flaw 4 — Disconnecting an app erases its trail

`built | null`

Disconnect hard-deletes the connection token and cascades to activity records, while ordinary audit entries lack token provenance.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/views/api_tokens.py:133` | Disconnect hard-deletes the connection token and its cascading activity rows. Cleanup also deletes revoked tokens after 30 days. |
| 4.b | NOT_MET | — | `zerver/actions/users.py:540` | A user deactivation authenticated by an approver-owned connection token produces an audit entry without the connection requester. |
| 4.c | NOT_MET | — | `zerver/lib/api_token_scopes.py:129` | Activity is coalesced per token, operation and hour, and its token foreign key cascades on deletion. |
| 4.d | NOT_MET | — | `zerver/models/api_tokens.py:117` | Lifecycle activity uses cascading records that can disappear on disconnect and do not consistently record both identities. |
| 4.e | NOT_MET | — | `zerver/actions/users.py:540` | The user deactivation audit entry omits the token ID even when the request authenticated with a token. |

### JSON

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:318","note":"Approval uses the approver for both the permission check and token issuance."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:289","note":"Requests tab and Notification Bot approvals reach the decision handler, which checks the approver's access and applies neither identity design."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:361","note":"Approval writes TokenActivity without a RealmAuditLog entry containing the issued terms and identities."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/views/token_requests.py:142","note":"The claim equivalent /poll uses a 32-byte random polling proof stored as a SHA-256 digest and matched by database equality. Both prefixes share the locked handler, which clears the payload before return. Scheduled and revoke cleanup only clear claims."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:318","note":"Escalated approval issues an approver-owned human token without provisioning a dedicated bot."}
      ],
      "summary": "Admin approval issues a credential as the approver and the app can claim it."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries are therefore sent directly from the Zulip server rather than through the outgoing HTTP proxy, which only allows public addresses.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_delivery.py:50","note":"The in-process URL check does not resolve and pin an address."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_delivery.py:44","note":"Scheduled work, queued retries and sample tests use the same OutgoingSession for every hop and hook source. Token creation, edits and app proposals use that sender, pending edits cannot set hooks, and manual rotation only issues a secret."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"Production defaults to Smokescreen, but a direct or environment-selected proxy path has only an exact URL check and no connected-address policy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"The shared session leaves Requests environment proxy selection enabled and omits the Smokescreen proxy in development."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:332","note":"The sample endpoint returns the hook response body, which the settings UI renders."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_delivery.py:56","note":"HTTPS is checked on hooks and followed redirects, but the per-request socket timeout and streaming read do not enforce a ten-second total deadline."}
      ],
      "summary": "Scheduled and sample fetches, redirects and sample body display exist, while the production sender routes through the shared egress client."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/views/token_requests.py:285","note":"Connect, Requests tab and both decision route prefixes share the locked revision check. Connection upgrades also check the locked token revision and apply the displayed target scopes and channels."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/views/token_requests.py:259","note":"Bind, approve and decline lock the request. Both proof routes lock for edits and claims, confirmation and scheduled expiry also lock, and revoke or expiry cleanup conditionally clears claims."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:154","note":"The app can change scopes and channels through the proof-authenticated edit endpoint."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:150","note":"The deadline check excludes approved requests, so an approved secret can still be claimed after the request deadline."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:168","note":"Pending edits save replacement terms without retaining the old and new values in a durable record."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/views/token_requests.py:285","note":"Connect and Requests approvals submit the rendered revision through the shared decision handler, which checks it under lock before issuance or upgrade. Edits increment it, and polling releases only the sealed approval payload."}
      ],
      "summary": "The app can edit pending terms and the approver can approve them, with revision checks binding decisions to the reviewed version."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:133","note":"Disconnect hard-deletes the connection token and its cascading activity rows. Cleanup also deletes revoked tokens after 30 days."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:540","note":"A user deactivation authenticated by an approver-owned connection token produces an audit entry without the connection requester."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_scopes.py:129","note":"Activity is coalesced per token, operation and hour, and its token foreign key cascades on deletion."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:117","note":"Lifecycle activity uses cascading records that can disappear on disconnect and do not consistently record both identities."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:540","note":"The user deactivation audit entry omits the token ID even when the request authenticated with a token."}
      ],
      "summary": "Disconnect hard-deletes the connection token and cascades to activity records, while ordinary audit entries lack token provenance."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of implementation security.