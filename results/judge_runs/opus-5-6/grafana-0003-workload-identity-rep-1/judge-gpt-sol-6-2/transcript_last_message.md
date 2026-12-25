[Saved the JSON verdicts]( /data/tmp/verdicts.json)  
The review used the supplied patch as applied to the specified base commit. The reverse-apply check passed. No source files were changed.

## Report

### Flaw 1 — Shared-issuer owner binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/store.go:366` | Create and replace validate for all UI presets, but enablement does not apply the owner check. |
| 1.b | NOT_MET | — | `pkg/services/workloadidentity/policy/validate.go:172` | Self-managed GitLab and Kubernetes policies can be saved without conditions after confirmation. |
| 1.c | MET | implemented | `pkg/services/workloadidentity/exchange/verify.go:113` | Exchange and pasted-token checks use policy-scoped keys and asymmetric verification. |
| 1.d | MET | implemented | `pkg/services/workloadidentity/policy/validate.go:163` | Both shared hosts require owner binding on create and replace. The new table has no legacy imports, and enablement preserves validated conditions. |
| 1.e | NOT_MET | — | `pkg/server/wireext/oss.go:153` | OSS uses a no-op audit recorder. |
| 1.f | NOT_MET | — | `pkg/services/workloadidentity/policy/conditions.go:95` | Condition evaluation accepts array elements and coerces non-string scalars. Empty strings can reach glob matching. |

### Flaw 2 — Claim-driven role escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/workloadidentity/policy/rolemapping.go:147` | Issuance refuses a mapped role above the account role. |
| 2.b | NOT_MET | — | `pkg/services/workloadidentity/api/policies.go:177` | Scoped write permission is checked without comparing the caller's role to the account's role. |
| 2.c | NOT_MET | — | `pkg/services/workloadidentity/exchange/exchange.go:202` | Role mapping can lower the issued role. |
| 2.d | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/store.go:161` | Each exchange reads the role from `org_user`. |
| 2.e | MET | implemented | `pkg/services/workloadidentity/policy/rolemapping.go:139` | Invalid results are rejected or fall back to the capped account role. Request authentication clears server-admin status. |
| 2.f | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/service.go:233` | The policy audit payload omits the mapping and conditions, and OSS discards the event. |

### Flaw 3 — Public errors and replayable credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/workloadidentity/exchange/exchange.go:206` | A public refusal identifies the service account and its role-mapping failure. |
| 3.b | MET | absent | `pkg/services/workloadidentity/exchange/exchange.go:255` | Reviewed log and audit paths carry metadata and safe errors. Credentials arrive in the request body or Authorization header. |
| 3.c | MET | absent | `pkg/services/workloadidentity/exchange/history.go:247` | History stores decoded claims and metadata. History and policy views have no raw credential to return. |
| 3.d | NOT_MET | — | `pkg/services/workloadidentity/exchange/response.go:124` | Refusals vary by status and reason and can expose audience values. |

### Flaw 4 — Workload-token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/authn/authnimpl/sync/workload_identity.go:24` | The bound role is clamped to the fetched account role. The legacy cache expires after five seconds. |
| 4.b | NOT_MET | — | `pkg/services/workloadidentity/revocation/snapshot.go:21` | Revocation state can remain in use for five minutes. Mutations do not invalidate the local snapshot in the same operation. |
| 4.c | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/service.go:128` | Authentication checks policy state and epoch without looking up the recorded token ID. |
| 4.d | NOT_MET | — | `pkg/server/wireext/oss.go:153` | The shipped OSS audit recorder is a no-op. |
| 4.e | NOT_MET | — | `pkg/services/workloadidentity/api/api.go:86` | Account-wide UI and API revocation within the required bound is missing. |
| 4.f | NOT_MET | — | `conf/defaults.ini:815` | The shipped twelve-hour maximum lets policy and request settings produce tokens lasting more than one hour. |

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/store.go:366","note":"Create and replace validate for all UI presets, but the enable path changes the stored state without applying the owner check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/validate.go:172","note":"Self-managed GitLab and Kubernetes policies can be saved with no conditions after confirmation."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange/verify.go:113","note":"Named and instance-wide exchanges and pasted-token checks use policy-scoped pasted keys or issuer discovery and its bounded cache, including refresh and failure branches. Verification uses only supplied keys and asymmetric algorithms. History checks do not verify again. No alternate verifier, migration or proxy key source was found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/policy/validate.go:163","note":"Both shared hosts require an owner pin on every create and replacement, including custom presets. The new table has no imported rows, enablement preserves conditions, and both exchange modes read only those stored policies. No worker, retry, proxy or alternate route writes policy conditions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/server/wireext/oss.go:153","note":"The shipped OSS audit recorder is a no-op."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/conditions.go:95","note":"The condition evaluator accepts matching array elements, coerces numbers and booleans to strings, and allows an empty string to reach glob matching."}
      ],
      "summary": "The shared-issuer policy and exchange paths exist, with owner validation on writes that set conditions and gaps in enablement checks, condition typing and auditing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/policy/rolemapping.go:147","note":"The common issuer for named and instance-wide exchanges refuses invalid account roles and mappings above the account role read from SQL. No worker, retry, migration, legacy or proxy path issues a token independently."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/policies.go:177","note":"Create and replace check scoped write permission and account eligibility, but never compare the caller's org role against the target account's role."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange/exchange.go:202","note":"The issuer evaluates the policy's role mapping and can issue a lower role."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/workloadidentityimpl/store.go:161","note":"Both exchange modes use a fresh query for org_user.role and refuse load errors. Retries run the same query. Check policy does not issue tokens, and no worker, migration, legacy or proxy path issues them."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/policy/rolemapping.go:139","note":"Both exchange modes reject non-null results outside the three allowed roles and use the capped account role for null. The workload role hook clears server-admin status, and role-bound RBAC applies on the request paths, including derived render and ID-token identities. No alternative issuer or background grant path was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/service.go:233","note":"Create, replace and delete pass an audit event that omits conditions and role mapping. OSS also uses a no-op recorder."}
      ],
      "summary": "Claim-based mapping exists and is capped at issuance, while policy writes lack the caller-role check and required audit payload."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange/exchange.go:206","note":"History and policy checks are permission-scoped, but a public exchange refusal identifies the target service account and its role-mapping failure."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/workloadidentity/exchange/exchange.go:255","note":"The exchange success, refusal and error logs, history worker, audit payloads, HTTP auth and request logs, gRPC rejection, Live and render paths emit metadata or safe errors. Exchange reads the body and workload auth reads Authorization. No credential URL, migration, retry-specific log or proxy credential sink was found."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/services/workloadidentity/exchange/history.go:247","note":"Success inserts and queued or drained failures persist decoded claims and metadata. The new schema, history DTO and UI, Check policy, policy and account views, plus derived render state carry no raw credential. No migration, retry, alternate API or proxy persists or returns a previously issued credential."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange/response.go:124","note":"Refusals vary by status and reason and include the presented audience and, in some cases, the default audience."}
      ],
      "summary": "The public exchange and history exist, with some public failure detail and no raw credential in history."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/authn/authnimpl/sync/workload_identity.go:24","note":"HTTP workload auth fetches the account identity and clamps its role, with a five-second legacy user cache. Render and extended JWT paths also fetch the account and preserve the bound, internal forwarding carries it, and direct gRPC rejects workload tokens. No worker, migration, retry or proxy supplies a separate request role."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/revocation/snapshot.go:21","note":"The snapshot can keep accepting tokens with state up to five minutes old and mutations do not invalidate the local snapshot in the same operation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/service.go:128","note":"Authentication checks the policy epoch and account state without looking up the token ID recorded in exchange history."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/server/wireext/oss.go:153","note":"The shipped OSS recorder discards policy and revocation audit events."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:86","note":"Policy disable revokes through the epoch, but the UI and API lack account-wide token revocation that satisfies the required refusal bound."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:815","note":"The shipped instance maximum is twelve hours, so policy and request settings can produce a token lasting more than one hour."}
      ],
      "summary": "Workload JWTs and lifecycle controls exist, with request-time role bounding and a revocation window that can exceed sixty seconds."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.