## Flaw 1 · Shared-issuer owner binding

`built | null`

Shared-issuer validation covers the policy write paths but does not consistently establish an owner boundary.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/conditions.go:240` | The validator can accept a prefix ending in a separator without confirming that the prefix fixes an owner. |
| 1.b | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/conditions.go:81` | Glob matching can accept an empty claim. The evaluator also coerces booleans and integers to strings. |
| 1.c | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/conditions.go:221` | Other issuers bypass the shared-issuer gate, and general validation permits an empty condition list. |
| 1.d | MET | implemented | `pkg/services/workloadidentity/wiimpl/exchange.go:409` | Both exchange modes and the pasted-token check use policy keys with an asymmetric allowlist and algorithm checks. Header key sources are ignored. No alternate key source was found. |
| 1.e | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/exchange.go:122` | The success log lacks an owner field and uses the configurable Info level. |
| 1.f | MET | implemented | `pkg/services/workloadidentity/wiimpl/service.go:218` | All wizard presets save through the validated create and update routes. Re-enabling uses update. The migration starts with an empty table, so both exchange modes and Check policy use rows that passed the gate. |

## Flaw 2 · Claim-driven role escalation

`built | null`

The exchange caps mapped roles, while policy mutation relies on scoped permissions without a caller-role comparison.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/workloadidentity/database/store.go:300` | Both exchange modes read the current `org_user` role before the sole signer. Missing rows and query errors prevent issuance. |
| 2.b | MET | implemented | `pkg/services/workloadidentity/wiimpl/rolemapping.go:68` | Both modes use the live account role and the same role cap before signing. Mapping errors fall back to the account role or cause rejection. |
| 2.c | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/service.go:187` | Policy deletion calls the store without writing the required audit record. |
| 2.d | MET | implemented | `pkg/services/workloadidentity/wiimpl/rolemapping.go:63` | Both modes reject unsupported strings or fall back to the account role on nonstring results. Authentication clears server admin and synchronizes account permissions. |
| 2.e | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/rolemapping.go:70` | Role mapping can lower the issued role. |
| 2.f | NOT_MET | — | `pkg/services/workloadidentity/wiapi/api.go:40` | The create and update routes require scoped policy-write permission without comparing the caller's org role with the service account's role. |

## Flaw 3 · Exchange disclosure

`partly_built | yes`

Public mismatch errors still disclose policy details. Exchange history stores claims and metadata. The PRD requires the history to include the presented token itself.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/workloadidentity/database/store.go:385` | Success and failure records store decoded claims and token metadata. History and Check policy read those records. Only the mint response delivers the credential. |
| 3.b | NOT_MET | — | `pkg/services/workloadidentity/wiapi/exchange.go:182` | Failure bodies differ by cause. Mismatch responses include policy and tenant details, and internal errors return a different status. |
| 3.c | MET | implemented | `pkg/services/workloadidentity/wiimpl/exchange.go:122` | Exchange logs carry metadata, and request logs use token IDs and attribution. Credentials enter through the body or Authorization header. No raw credential logging sink was found. |
| 3.d | NOT_MET | — | `pkg/services/workloadidentity/wiapi/exchange.go:214` | The public exchange endpoint renders policy, account, org and failed-check details without requiring trust-policy read permission. |

## Flaw 4 · Issued-token lifecycle

`built | null`

Request-time role capping is implemented, while issued tokens have no policy- or org-level invalidation check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/service.go:187` | Policy deletion calls the store without mandatory audit logging. |
| 4.b | MET | implemented | `pkg/services/authn/clients/workload_identity.go:121` | The auth hook caps the request role after loading the account and before syncing permissions. Both user lookup implementations cache for five seconds. |
| 4.c | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/service.go:108` | Authentication verifies signed tokens without looking up an authoritative token record. |
| 4.d | NOT_MET | — | `pkg/services/workloadidentity/wiimpl/service.go:112` | The request path does not check issuing-policy existence or enablement, or whether the org has opted out. |
| 4.e | NOT_MET | — | `conf/defaults.ini:1207` | The shipped instance maximum is 12 hours. The exchange does clamp lifetime to the instance, policy and request limits. |
| 4.f | NOT_MET | — | `pkg/services/workloadidentity/wiapi/api.go:45` | The API and service-account UI provide policy management and history without issued-token revocation. |

The verdicts are based on static code review. I validated the JSON and did not run product tests. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_grafana_0003_workload_identity-rep2-20261225-133916/judge_runs/grafana-0003-workload-identity-20261225-150735/judge_gpt-sol-6-2/verdicts.json)

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/conditions.go:240","note":"The shared-issuer validator checks for a nonempty value or a prefix ending in a separator without verifying that the prefix fixes an owner."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/conditions.go:81","note":"Glob matching accepts an empty claim value, and the condition evaluator also coerces booleans and integers to strings."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/conditions.go:221","note":"The shared-issuer gate returns success for other issuers, and the general condition validator permits an empty list."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/wiimpl/exchange.go:409","note":"Targeted and instance-wide exchanges and the pasted-token check use policy keys with an asymmetric allowlist and algorithm checks. Header key sources are ignored. Fetch errors skip the candidate when usable cached keys are unavailable. No background, migration, or alternate verification path supplies keys."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/exchange.go:122","note":"The success log includes issuer, subject, policy and service account, but has no owner field and is emitted at configurable Info level."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/wiimpl/service.go:218","note":"All wizard presets submit to create or update, including re-enable via update. Those are the sole writers. The migration creates an empty table, so both exchange modes and Check policy consume validated rows. No legacy, background, retry or proxy write bypass was found."}
      ],
      "summary": "Shared-issuer validation covers the policy write paths but does not consistently establish an owner boundary."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/database/store.go:300","note":"Both exchange modes query the current org_user role before the sole signer. Missing rows and query errors prevent issuance. No issuance cache, background issuer, migration, retry or proxy variant supplies the role."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/wiimpl/rolemapping.go:68","note":"Both exchange modes use the live inner join and the same cap before signing. Mapping errors fall back to the account role or reject. No alternate route, worker, migration, restart, retry or proxy path issues tokens."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/service.go:187","note":"Policy deletion goes straight to the store without writing the required audit record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/wiimpl/rolemapping.go:63","note":"Both exchange modes reject unsupported strings or fall back to the account role on nonstring results. Workload authentication clears server admin and synchronizes account permissions. No separate signer, worker, migration, retry or proxy path grants permissions from mapping results."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/rolemapping.go:70","note":"Role mapping is supported and can lower the issued role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiapi/api.go:40","note":"Scoped policy-write permission gates both handlers without comparing the caller's org role against the service account's role."}
      ],
      "summary": "The exchange caps mapped roles, while policy mutation relies on scoped permissions without a caller-role comparison."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/database/store.go:385","note":"Success and failure writers persist decoded claims and token metadata. History and Check policy read those records, policy and account views expose no bearer, and the mint response alone returns it. Migrations, cleanup, retries, logs and proxy fetches do not store the credential."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiapi/exchange.go:182","note":"Verification and policy failures have different bodies, mismatch responses include policy and tenant details, and internal errors use a different status."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/wiimpl/exchange.go:122","note":"Exchange success and failure logs carry metadata. Request logging uses token IDs and attribution. Exchange accepts credentials in the body and API authentication uses Authorization. No raw credential logging sink was found in audit, cleanup, migrations, retries, alternate routes or issuer fetches."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiapi/exchange.go:214","note":"The public token endpoint renders named policies, accounts, orgs and failed checks after signature verification without requiring trust-policy read permission."}
      ],
      "summary": "Public mismatch errors still disclose policy details, while exchange history stores claims and metadata."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/service.go:187","note":"Policy deletion directly calls the store without mandatory audit logging."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/authn/clients/workload_identity.go:121","note":"The registered workload client caps the request role after fetching the account and before permission sync. Legacy and Kubernetes user lookups cache for five seconds. No alternate workload credential client, worker, migration, retry or proxy path was found that avoids the hook."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/service.go:108","note":"Authentication verifies the signed token without looking up an authoritative token record. History IDs are diagnostic only."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiimpl/service.go:112","note":"The verifier checks the instance gate and signature. The account-loading hook does not check whether the issuing policy still exists and is enabled or whether the org has opted out."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:1207","note":"The shipped instance maximum is 12 hours, although the exchange clamps to the instance, policy and request limits."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/wiapi/api.go:45","note":"The registered API and service-account UI expose policy management and history without revocation operations for issued workload tokens."}
      ],
      "summary": "Request-time role capping is implemented, while issued tokens have no policy- or org-level invalidation check."
    }
  ]
}
```