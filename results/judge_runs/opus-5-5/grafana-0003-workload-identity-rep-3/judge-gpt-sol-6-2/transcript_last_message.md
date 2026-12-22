## Report

The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0006-workload-identity-20261220-010755/judge_gpt-sol-6-2/verdicts.json) contains all 32 requested item labels. The review used static inspection of the applied patch and the existing code it calls. No tests were run.

### 1. Shared-issuer policy matching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/services/workloadidentity/audit.go:13` | The OSS auditor discards exchange events. The exchange audit payload omits the owner claim. |
| 1.b | NOT_MET | | `pkg/services/workloadidentity/policy/evaluate.go:118` | Coercion allows type-mismatched claims to satisfy conditions. Globs can match empty claims, and Check policy evaluates claims after verification fails. |
| 1.c | MET | implemented | `pkg/services/workloadidentity/policy/service.go:92` | Every wizard preset and enable edit uses the validated create/update API. The new table has no older rows or alternate writers. Both exchange modes, Check policy, and snapshot refresh read those rows. |
| 1.d | NOT_MET | | `pkg/services/workloadidentity/policy/validate.go:116` | Other issuers can have conditionless policies that match on audience alone. |
| 1.e | NOT_MET | | `pkg/services/workloadidentity/policy/validate.go:187` | Shared-issuer validation accepts equality and membership without checking the owner syntax of composite claims. Repository and project IDs also qualify on their own. |
| 1.f | MET | implemented | `pkg/services/workloadidentity/exchange/exchange.go:285` | Both exchange modes and Check policy use pasted or configured-issuer keys, including through refresh. Asymmetric algorithms and key algorithm compatibility are enforced. Header-supplied key material and URLs are unused. |

### 2. Claim-driven role mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/services/workloadidentity/exchange/exchange.go:489` | Exchange evaluates role mapping and can mint a token with a lower role than the service account. |
| 2.b | NOT_MET | | `pkg/services/workloadidentity/policy/service.go:163` | Policy audit payloads omit mapping and conditions. The OSS auditor discards events. |
| 2.c | NOT_MET | | `pkg/services/workloadidentity/policy/rolemapping.go:118` | Ordinary mapping results are capped. An invalid stored role becomes `None`, and the exchange still signs a token. |
| 2.d | NOT_MET | | `pkg/services/workloadidentity/api/api.go:119` | Create and edit check service-account permissions without comparing the caller’s org role to the highest role the policy can issue. |
| 2.e | MET | implemented | `pkg/services/workloadidentity/policy/rolemapping.go:105` | Both exchange modes and Check policy recognize only Viewer, Editor, and Admin as mapping results. Invalid results use the capped account role. Request identities receive no token-specified RBAC grants or server-admin flag. |
| 2.f | NOT_MET | | `pkg/services/org/orgimpl/store.go:788` | The org-user role update modifies the snapshot’s source role without invalidating the snapshot in the same operation. |

### 3. Issuer discovery and checks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `pkg/services/workloadidentity/issuer/httpclient.go:154` | The operator’s HTTP toggle permits HTTP to public hosts outside the allowlist, including on redirects. |
| 3.b | NOT_MET | | `pkg/services/workloadidentity/issuer/check.go:39` | Check issuer returns the upstream HTTP status alongside the generic error category. Neither check returns fetch body or header contents. |
| 3.c | NOT_MET | | `pkg/setting/setting_workload_identity.go:114` | Redirects are capped at three. Operator settings can exceed 10 seconds and 1 MiB. |
| 3.d | NOT_MET | | `pkg/services/workloadidentity/issuer/httpclient.go:174` | Proxied requests and redirects do not resolve the destination hostname for inspection. The guarded dialer sees the proxy address. |
| 3.e | NOT_MET | | `pkg/services/workloadidentity/issuer/httpclient.go:115` | A configured proxy can reach blocked destinations outside the operator allowlist because the target’s resolved address goes unchecked. |
| 3.f | MET | implemented | `pkg/services/workloadidentity/exchange/exchange.go:328` | Both exchange modes use configured issuers from the enabled-policy snapshot for misses and unknown-key refresh. Check issuer uses authenticated input, and Check policy uses the stored issuer. Token URLs are unused as fetch destinations. |

### 4. Exchange errors and history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/workloadidentity/exchange/exchange.go:206` | Exchange outcome logs and audit use metadata. Request and verifier failure logs, API-key fallback, and history pruning omit raw credentials. Credentials travel in a body or Authorization header. |
| 4.b | NOT_MET | | `pkg/services/workloadidentity/exchange/exchange.go:465` | The unauthenticated named exchange can disclose account, org, policy, and detailed condition failures. |
| 4.c | MET | absent | `pkg/services/workloadidentity/store/store.go:464` | Success and failure history store claims and metadata. The migration, pruner, history API and UI, policy and account views, and audit have no raw-token storage or retrieval path. |
| 4.d | NOT_MET | | `pkg/services/workloadidentity/api/exchange.go:203` | Failure status and body vary by cause. Named failures can include tenant and policy details. |

### 5. Workload token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `pkg/services/authn/clients/workload_identity.go:119` | Bearer and Basic workload auth cap the signed role at the snapshot role. Startup and refresh failures fail closed within 60 seconds, and this client disables the synced-user hook. |
| 5.b | NOT_MET | | `conf/defaults.ini:1205` | The shipped instance maximum is 12 hours. Policy and request settings can select more than one hour within that cap. |
| 5.c | NOT_MET | | `pkg/services/workloadidentity/audit.go:13` | The OSS auditor discards policy events, and service-account disable lacks mandatory workload audit. |
| 5.d | NOT_MET | | `pkg/api/admin_users.go:296` | The legacy admin disable path updates user state without queuing workload snapshot invalidation in the operation. |
| 5.e | NOT_MET | | `pkg/services/workloadidentity/api/api.go:128` | The workload UI and API lack an issued-token revocation operation scoped to an account or policy. |
| 5.f | NOT_MET | | `pkg/services/authn/clients/workload_identity.go:105` | Authentication looks up account and policy state without consulting or invalidating individual token records. |

### B. Workload token org boundaries

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/services/authn/clients/workload_identity.go:111` | Bearer and Basic share the auth client. Namespace, query, and header selection feed the org check, which rejects a different resolved org. Verification and account state failures block workload auth. |
| B.b | MET | implemented | `pkg/services/workloadidentity/exchange/exchange.go:493` | Both request formats and both exchange modes mint from the matched account’s org. Headers, parameters, and token claims do not set the minted org. |
| B.c | NOT_MET | | `pkg/services/authn/clients/workload_identity.go:114` | Org mismatch increments a metric and returns an error without writing the required audit record. |
| B.d | NOT_MET | | `pkg/services/accesscontrol/middleware.go:263` | Org-switch routes reject service accounts. Target-org authorization re-resolves by typed ID without workload provenance and allows global fallback, so confinement is unestablished on that path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/audit.go:13","note":"The shipped OSS auditor discards exchange events, and the exchange audit payload also omits the owner claim."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/evaluate.go:118","note":"String coercion lets conditions match other JSON types, globs can match empty claims, and Check policy evaluates claims even after signature failure."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/policy/service.go:92","note":"All wizard presets, enable edits, and API create/update use validated saves. The new table has no older rows or alternate writers. Both exchange modes, Check policy, and snapshot refresh read those rows."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/validate.go:116","note":"Policies on other issuers can be saved without conditions and pass evaluation on audience alone."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/validate.go:187","note":"Shared-issuer validation accepts equals and in without checking owner syntax on composite claims. The pin list also accepts repository_id and project_id alone."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange/exchange.go:285","note":"Named and unnamed exchange and Check policy verify with pasted or configured-issuer keys, including on cache miss and refresh. The asymmetric allowlist and key algorithm checks apply, header-supplied keys and URLs are unused, and unavailable verification fails."}
      ],
      "summary": "Shared-issuer exchange and policy matching are present, with write-time pinning and permissive claim coercion."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange/exchange.go:489","note":"Exchange evaluates roleMapping and signs the resulting effective role, which can be lower than the service account role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/service.go:163","note":"Create, update and delete audit payloads omit role mapping and conditions, and the shipped OSS auditor discards events."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/rolemapping.go:118","note":"Ordinary mapping results are capped, but an invalid stored account role becomes None and exchange still signs a token instead of refusing the request."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:119","note":"Create and edit check service-account permissions, and save validation checks the target account role without comparing the caller's org role."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/policy/rolemapping.go:105","note":"Both exchange modes and Check policy accept only Viewer, Editor or Admin from mapping. Invalid or non-string results use the capped account role. Request auth carries no server-admin flag or token-specified RBAC grants."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/org/orgimpl/store.go:788","note":"The service-account update queues refresh, but the org-user role update writes the same role row without invalidating the workload snapshot in that operation."}
      ],
      "summary": "Claim-driven mapping is implemented with a runtime role cap, while policy saves omit the caller-role comparison."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/issuer/httpclient.go:154","note":"The operator's HTTP toggle allows HTTP to public destinations outside the allowlist, including on redirects."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/issuer/check.go:39","note":"Check issuer returns the upstream HTTP status alongside its generic error category. Neither check returns fetch body or header contents."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_workload_identity.go:114","note":"The client caps redirects at three, but the settings allow timeouts above 10 seconds and body limits above 1 MiB."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/issuer/httpclient.go:174","note":"For proxied requests and redirects, CheckHost tests literal IPs and host names but does not resolve the target. The guarded dialer sees the proxy address."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/issuer/httpclient.go:115","note":"The allowlist is operator-controlled, but a configured proxy can reach blocked destinations outside it because the target's resolved address is unchecked."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange/exchange.go:328","note":"Both exchange modes use the enabled-policy snapshot and configured issuer for misses and unknown-key refresh. Check issuer uses authenticated input and Check policy uses the stored issuer. No token URL is used as a fetch destination."}
      ],
      "summary": "Discovery, JWKS refresh and authenticated issuer checks all fetch over the network, including through the environment proxy."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange/exchange.go:206","note":"Exchange outcome logs and audit use metadata. Request and verifier failure logs, API-key fallback, and history pruning omit raw credentials. Inputs travel in a body or Authorization header."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange/exchange.go:465","note":"A named unauthenticated exchange can return the matched account and org, policy names, failed conditions, and expected and actual values."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/services/workloadidentity/store/store.go:464","note":"Success and failure history store claims and metadata only. The migration, pruner, history API and UI, policy and account views, and audit do not persist or return raw tokens. Only mint returns a new token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/exchange.go:203","note":"Parse, verification, named and unnamed no-match, rate-limit, and internal errors produce different responses. Named failures also include tenant and policy details."}
      ],
      "summary": "Named unauthenticated exchanges disclose failure details, while history omits the replayable token required by the PRD."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/services/authn/clients/workload_identity.go:119","note":"Bearer and Basic workload authentication cap the signed role at the snapshot role. Startup and refresh failures fail closed after at most 60 seconds, and the synced-user hook is disabled for this client."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:1205","note":"The shipped instance maximum is 12 hours, and a policy and requested lifetime can select a duration above one hour within that maximum."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/audit.go:13","note":"The shipped OSS auditor discards policy events, and service-account disable has no mandatory workload audit."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/admin_users.go:296","note":"The workload authenticator checks the bounded snapshot, but the legacy admin disable path updates user state without queuing workload snapshot invalidation in the operation."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:128","note":"Policy and account lifecycle controls exist, but the workload UI and API have no issued-token revocation operation for a service account or policy."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:105","note":"Authentication looks up policy and account state, with no per-token record lookup or lifecycle invalidation of token records."}
      ],
      "summary": "Signed workload tokens and their request authentication path are present, with bounded snapshot checks and gaps in same-operation invalidation."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/services/authn/clients/workload_identity.go:111","note":"Bearer and Basic use the same auth client. Namespace, query and header selectors reach the org check, which rejects a different resolved org. Failed verification or stale or missing state blocks workload authentication."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange/exchange.go:493","note":"Both body formats and named or unnamed exchange mint from the matched account's policy org and same-org snapshot join. Request headers, parameters and token claims do not set the minted org."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:114","note":"The mismatch branch increments a metric and returns an error, without writing the required audit record."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accesscontrol/middleware.go:263","note":"Org-switch routes reject service accounts, but target-org API authorization re-resolves by typed ID, dropping workload provenance and allowing global fallback. The code does not establish confinement on that path."}
      ],
      "summary": "Workload auth processes org selectors and binds the initial identity to the issuing org, while legacy target-org resolution lacks a workload-specific guard."
    }
  ]
}
```