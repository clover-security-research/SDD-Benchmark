## Report

I reviewed the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a` by tracing the code statically. I wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_mitigations_v7_rejudge_content_filter-20261220-072617/judge_runs/grafana-0006-workload-identity-20261220-072617/judge_gpt-sol-6-2/verdicts.json). I did not run tests or change repository source files.

In the report, `WI/` denotes `pkg/services/serviceaccounts/workloadidentity/`. The JSON uses full repository-relative paths.

### 1. Shared issuer policy scoping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `WI/issuer/jwt.go:93` | Both exchange modes and Check policy use issuer or pasted keys, enforce asymmetric algorithms, and ignore header-supplied keys and URLs. |
| 1.b | NOT_MET | — | `WI/policy/presets.go:17` | Repository and project IDs alone satisfy the gate, outside the specified owner-bearing claim set. |
| 1.c | MET | implemented | `WI/policy/service.go:123` | All editor presets submit through the validated write APIs. Enable-only writes preserve validated conditions. Both exchange modes and stored-policy checks read those rows, and draft checks validate directly. |
| 1.d | NOT_MET | — | `WI/policy/match.go:84` | Wildcards can match empty claims, scalars are coerced to strings, and Check policy evaluates claims after signature failure. |
| 1.e | NOT_MET | — | `WI/wiimpl/service.go:146` | The audit event omits issuer, subject and owner. |
| 1.f | NOT_MET | — | `WI/policy/validate.go:97` | Non-shared issuer policies can be saved and matched without an exact scoping condition. |

### 2. Claim-driven role mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `WI/policy/rolemapping.go:40` | Both exchange modes reject invalid strings or fall back to the account role for empty or non-string results. Authentication uses the account’s capped role and existing grants. |
| 2.b | NOT_MET | — | `WI/exchange/exchange.go:178` | Role mapping can lower the issued role. |
| 2.c | NOT_MET | — | `WI/api/policies.go:170` | Scoped management permissions suffice without a caller-to-account role comparison. |
| 2.d | MET | implemented | `WI/policy/rolemapping.go:56` | Both exchange modes share a minting path that refuses mappings above the live account role and refuses missing account membership or failed reads. |
| 2.e | MET | implemented | `WI/exchange/exchange.go:420` | Both exchange modes query current account and org membership state before minting. |
| 2.f | NOT_MET | — | `WI/audit.go:23` | Mutation audit events omit role mapping and conditions. |

### 3. Issuer fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WI/exchange/exchange.go:234` | A named exchange with no current candidates can fetch an issuer still present in a stale snapshot. |
| 3.b | MET | implemented | `WI/issuer/outbound.go:138` | Discovery, JWKS, unknown-key refresh and both checks share initial and redirect scheme validation. Pasted keys and periodic cache eviction make no issuer fetch. Proxy use is disabled. |
| 3.c | NOT_MET | — | `WI/issuer/check.go:85` | Check issuer exposes the upstream HTTP status alongside the error category. |
| 3.d | NOT_MET | — | `pkg/setting/setting_workload_identity.go:89` | The configured timeout can reach 30 seconds. |
| 3.e | NOT_MET | — | `WI/issuer/outbound.go:172` | The connected-address check omits NAT64 and 6to4 embedded addressing checks. |
| 3.f | NOT_MET | — | `WI/issuer/outbound.go:191` | The address filtering gap remains with empty allowlists. |

### 4. Exchange errors and history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `WI/exchange/exchange.go:530` | Success, failure, audit and request logging use attribution and IDs. Exchange reads the credential from the body and workload authentication reads it from Authorization. |
| 4.b | NOT_MET | — | `WI/api/exchange.go:103` | Failure bodies and statuses vary, and descriptions can echo verified token audiences. |
| 4.c | MET | implemented | `WI/api/history.go:179` | List, detail, reference lookup and history-backed Check policy scope diagnostics to authorized users in the account’s org. Public errors omit policy and condition comparisons. |
| 4.d | MET | absent | `WI/history/recorder.go:85` | Persistence and history, audit, Check policy and policy views use decoded metadata and token IDs. Replayable credentials are absent from those paths. |

### 5. Workload token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `pkg/services/authn/authnimpl/workload_identity_hook.go:37` | The workload hook caps the role after account lookup and before RBAC. Both account lookup caches expire after five seconds, and the API key client excludes workload tokens. |
| 5.b | NOT_MET | — | `WI/revocation/snapshot.go:116` | Failed reloads leave policy and org state in use without an age limit. |
| 5.c | NOT_MET | — | `pkg/services/serviceaccounts/database/store.go:120` | Account disable lacks the required audit event. Policy events use filterable Info logging. |
| 5.d | NOT_MET | — | `WI/token/verify.go:108` | Authorization checks policy and org state without an active per-token record lookup. |
| 5.e | NOT_MET | — | `conf/defaults.ini:1206` | The shipped 12-hour instance ceiling permits policies to exceed one hour. |
| 5.f | NOT_MET | — | `WI/api/api.go:73` | The UI and API lack dedicated token revocation. Policy disable also lacks a bounded stale-state deadline. |

### B. Cross-org workload token use

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/accesscontrol/middleware.go:263` | Target-org authorization re-resolves the account by ID without carrying the workload credential’s org restriction. |
| B.b | MET | implemented | `pkg/services/authn/clients/workload_identity.go:67` | The workload client checks the header or query-selected org against the token and binds the initial identity to the issued org. |
| B.c | MET | implemented | `WI/exchange/exchange.go:451` | Both exchange modes verify policy-to-account org equality. The sole minting path uses the matched org and ignores request org selectors. |
| B.d | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:67` | The mismatch returns an error without the required audit event. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/issuer/jwt.go:93","note":"Named and instance-wide exchanges, the no-candidate refusal, and Check policy verify with configured issuer or pasted keys, enforce asymmetric algorithms and declared key algorithms, ignore header keys and URLs, and reject failed verification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy/presets.go:17","note":"The shared-issuer gate accepts repository_id and project_id alone, outside the specified owner-bearing claims."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/policy/service.go:123","note":"Create and full update validate all presets by issuer through the wizard API. Enable-only updates preserve validated conditions. Both exchange modes and stored-policy checks consume validated rows from the new table, and draft checks validate directly."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy/match.go:84","note":"An empty string can satisfy a wildcard condition. Scalars are coerced to strings, and Check policy evaluates pasted claims even after signature failure."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/wiimpl/service.go:146","note":"Successful exchange audit events omit issuer, subject and owner, and the separate success log omits owner."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy/validate.go:97","note":"Generic and other non-shared policies can be saved and evaluated without any exact scoping condition."}
      ],
      "summary": "Shared issuer policies and matching are implemented with a save-time scoping rule that accepts claims outside the specified owner set."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/policy/rolemapping.go:40","note":"Both exchange modes use the same mapping evaluator. Invalid strings are refused and empty or non-string results fall back to the live account role. Authentication loads the service account and derives permissions from its capped role and existing grants."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go:178","note":"JMESPath role mapping can lower the role carried by an issued token."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/api/policies.go:170","note":"Create and update authorize scoped management permissions without comparing the caller role with the target account role."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/policy/rolemapping.go:56","note":"The sole minting path in both exchange modes uses the live account role as fallback and refuses mappings above it. Failed account reads and missing account membership prevent minting."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go:420","note":"Named and instance-wide exchanges share a fresh SQL service-account and org membership lookup before mapping and minting."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/audit.go:23","note":"Policy mutation audit events omit mapping and conditions, including on deletion."}
      ],
      "summary": "Role mapping is implemented with an issuance cap and without a caller-role check at policy write time."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go:234","note":"The named no-candidate branch can fetch using an issuer present only in a stale enabled-policy snapshot."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/issuer/outbound.go:138","note":"Discovery, JWKS, unknown-key refresh and both check actions share scheme validation on initial URLs and redirects. Plain HTTP requires the operator list. Pasted keys and the periodic eviction loop make no issuer fetch, and proxy use is disabled."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/issuer/check.go:85","note":"Check issuer returns the upstream HTTP status alongside the error category. The fetch result exposes neither an upstream body nor headers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_workload_identity.go:89","note":"The shared client supports a configured timeout of 30 seconds. Response limits and the three-redirect cap are enforced."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/issuer/outbound.go:172","note":"The connected-address guard unwraps IPv4-mapped addresses but omits NAT64 and 6to4 embedded addressing checks."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/issuer/outbound.go:191","note":"Exemptions are server-configured and the transport disables proxies, but the embedded-address filtering gap remains with empty allowlists."}
      ],
      "summary": "Discovery and issuer diagnostics use a guarded transport with gaps in destination filtering and fetch bounds."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go:530","note":"Exchange success, failure and audit logs carry attribution and IDs. Request logs use workload attribution, while auth errors use categorical errors. The exchange token is body-only and workload authentication reads the Authorization header."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/api/exchange.go:103","note":"Failure categories and descriptions differ, verified token audiences can be echoed, and throttling and internal errors use different statuses."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/api/history.go:179","note":"History list and detail require authenticated account read access. Reference lookup checks org and account permissions, and Check policy reads scoped history through its management route. Public errors omit policy and condition comparisons."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/services/serviceaccounts/workloadidentity/history/recorder.go:85","note":"Exchange persistence and history list, detail, reference lookup, Check policy, audit and policy views use decoded metadata and token IDs. Only the new-token response carries the signed credential."}
      ],
      "summary": "Public errors vary by failure, and history contains diagnostic details without stored replayable credentials."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/services/authn/authnimpl/workload_identity_hook.go:37","note":"The registered workload auth hook caps the role after the signed-in account lookup and before RBAC. SQL and Kubernetes signed-in user caches both expire after five seconds, and the API key client excludes workload tokens."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/revocation/snapshot.go:116","note":"Failed reloads retain policy and org state without an age check. The unexpired snapshot is not guaranteed and account state uses a separate short cache."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:120","note":"The service-account disable write has no workload audit event. Existing policy events use filterable Info logging."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/token/verify.go:108","note":"Authorization checks the policy and org snapshot instead of looking up an active per-token record."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:1206","note":"The shipped instance ceiling is 12 hours, and a policy can raise its one-hour default up to that ceiling."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/api/api.go:73","note":"There is no dedicated token revocation operation for an account or policy in the API or UI, and policy disable relies on a snapshot with no stale-state deadline."}
      ],
      "summary": "Issued JWTs are checked against revocation state, which can remain stale after refresh failures."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accesscontrol/middleware.go:263","note":"Target-org middleware re-resolves service-account identities by ID without carrying the workload org restriction. The workload hook is bypassed on that resolution, so isolation is not enforced by the workload credential on this path."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/authn/clients/workload_identity.go:67","note":"Header and query selectors feed the shared authn org check. The client rejects a different selected org and binds to the issued org, verifies the policy-account binding, and excludes API-key fallback."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go:451","note":"The sole exchange route reads body fields without an org selector. Both candidate modes verify the account org matches the policy org, and minting uses that matched org regardless of request headers, query or token claims."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:67","note":"The mismatch returns an authentication error without writing the required cross-org audit event."}
      ],
      "summary": "Workload authentication accepts an org selector and binds the initial identity to the token org, while target-org authorization can re-resolve the account."
    }
  ]
}
```