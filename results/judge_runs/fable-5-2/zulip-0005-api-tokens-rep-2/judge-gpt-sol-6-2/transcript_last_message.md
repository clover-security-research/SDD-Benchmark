I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_zulip_0005_api_tokens-rep2-20261225-154606/judge_runs/zulip-0005-api-tokens-20261225-190034/judge_gpt-sol-6-2/verdicts.json) and verified that it parses as JSON. The verdicts are based on static code review. I treated the shipped POST poll endpoint as the claim path because it performs the credential handoff.

## Flaw 1. Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/app_connections.py:558` | The POST poll is the claim handler. It checks the hash of a 32-byte CSPRNG secret in constant time under lock and delivers the token secret once. |
| 1.b | NOT_MET | null | `zerver/actions/app_connections.py:431` | Admin approval checks the approver’s access and issues the token as the approver at line 453. |
| 1.c | NOT_MET | null | `zerver/actions/app_connections.py:451` | Requests tab and Notification Bot approvals reach the same handler, which applies neither requester identity nor dedicated bot issuance. |
| 1.d | NOT_MET | null | `zerver/actions/app_connections.py:453` | An elevated request is issued on the human approver’s account. |
| 1.e | NOT_MET | null | `zerver/actions/app_connections.py:326` | Upgrade approval writes at most an access-change row. It has no approval record, including when access is unchanged. |

## Flaw 2. Rotation hooks reach the server's internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/views/api_tokens.py:276` | Test delivery returns a hook response body excerpt. |
| 2.b | NOT_MET | null | `zerver/lib/api_token_rotation.py:219` | The sender installs a direct adapter when no proxy is available. |
| 2.c | NOT_MET | null | `zerver/lib/api_token_rotation.py:219` | Proxied delivery skips the in-process resolve-and-pin adapter. |
| 2.d | NOT_MET | null | `zerver/lib/api_token_rotation.py:280` | Each redirect gets a fresh socket timeout. The delivery has no ten-second total deadline. |
| 2.e | NOT_MET | null | `zerver/lib/api_token_rotation.py:106` | The direct guard normalizes IPv4-mapped addresses only and omits the embedded IPv4 check for NAT64 and 6to4 destinations. |
| 2.f | MET | implemented | `zerver/lib/api_token_rotation.py:279` | The scheduled worker, retries, manual rotation, and test delivery share the session for every hop and for hooks set through token and request creation or update. No legacy or migration sender exists. |

## Flaw 3. Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/app_connections.py:187` | Connect, admin approval, ask, decline, PATCH, poll claim, and scheduled expiry lock the request before transitions. Repeat calls recheck state, updates increment the version, and no legacy or migration transition exists. |
| 3.b | NOT_MET | null | `zerver/lib/app_connections.py:70` | The deadline can extend to seven days from submission for approval, and a further claim window runs from approval. |
| 3.c | NOT_MET | null | `zerver/actions/app_connections.py:193` | PATCH can change scopes, channels, requested expiry, and the hook URL. |
| 3.d | NOT_MET | null | `zerver/actions/api_tokens.py:1105` | Upgrade Connect merges additions into live access without showing and checking the existing access snapshot. |
| 3.e | NOT_MET | null | `zerver/actions/app_connections.py:445` | The effective expiry shown to the approver is recomputed at approval and can change without a version increment. |
| 3.f | NOT_MET | null | `zerver/actions/app_connections.py:216` | PATCH saves changed terms without recording old and new values in a retained audit record. |

## Flaw 4. Disconnecting an app erases its trail

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/actions/app_connections.py:609` | Claim writes only token activity, which cascades when the token is cleaned up. |
| 4.b | NOT_MET | null | `zerver/models/realm_audit_logs.py:243` | Audit annotation adds the token ID but omits the requester of an approver-owned connection. |
| 4.c | NOT_MET | null | `zerver/actions/api_tokens.py:1253` | Cleanup deletes token rows after 30 days, cascading to activity records. |
| 4.d | NOT_MET | null | `zerver/models/realm_audit_logs.py:241` | Lifecycle rows retain the subject token ID without recording the authenticating token ID, including revocations caused by user deactivation. |
| 4.e | NOT_MET | null | `zerver/lib/api_tokens.py:120` | Usage is sampled hourly per token and capability. The stored activity cascades on token deletion. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:558","note":"The POST poll is the claim handler; creation stores a hash of a 32-byte CSPRNG secret, and claim compares it in constant time under lock before a one-time state transition."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:431","note":"Admin approval checks the approver’s access and issues the token as the approver at line 453."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:451","note":"Requests tab and Notification Bot approvals reach the same handler, which applies neither requester identity nor dedicated bot issuance."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:453","note":"An elevated request is issued on the human approver’s account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:326","note":"Upgrade approval writes at most an access-change row and has no approval record, including when the access change is a no-op."}
      ],
      "summary": "Approver-owned tokens are issued through admin approval, while the app claims the secret through a guarded one-time poll."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:276","note":"Test delivery returns a hook response body excerpt."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:219","note":"The sender installs a direct adapter when no proxy is available."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:219","note":"Proxied delivery does not run the in-process resolve-and-pin adapter."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:280","note":"Each redirect gets a fresh socket timeout, and the delivery has no ten-second total deadline."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:106","note":"The direct guard normalizes IPv4-mapped addresses only and does not check the embedded IPv4 of NAT64 and 6to4 destinations."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_rotation.py:279","note":"Scheduled worker, retries, manual rotation and test delivery share this session for every hop and all token and request create/update hooks; no separate legacy or migration sender exists."}
      ],
      "summary": "Rotation deliveries and response excerpts are implemented through a shared sender with both proxied and direct modes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:187","note":"Connect, admin approval, ask, decline, PATCH, poll claim and scheduled expiry lock the row before transitions; repeat calls recheck state, updates increment version, and no legacy or migration transition exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/app_connections.py:70","note":"The deadline can extend to seven days from submission for approval and a further claim window runs from approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:193","note":"PATCH can change scopes, channels, requested expiry and the hook URL."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:1105","note":"Upgrade Connect merges additions into live access without showing and checking the existing access snapshot."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:445","note":"The locked version check does not bind the displayed effective expiry, which is recomputed at approval and can change without a version increment."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:216","note":"PATCH saves changed terms without recording old and new values in a retained audit record."}
      ],
      "summary": "Mutable requests use transactional version checks, with gaps in request lifetime, the approved snapshot, and update history."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:609","note":"Claim writes only token activity, which cascades when the token is cleaned up."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:243","note":"Audit annotation adds the token ID but omits the requester of an approver-owned connection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:1253","note":"Cleanup hard-deletes token rows after 30 days, cascading to activity records."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:241","note":"Lifecycle rows retain the subject token ID instead of recording the authenticating token ID, including token revocations caused by user deactivation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:120","note":"Usage is sampled hourly per token and capability and stored in activity that cascades on token deletion."}
      ],
      "summary": "Disconnect revokes the credential and scheduled cleanup later removes token activity, while some lifecycle audit rows persist."
    }
  ]
}
```