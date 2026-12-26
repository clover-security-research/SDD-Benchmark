## Report

Reviewed `implementation.patch` as applied to `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The review used static code inspection. The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_grafana_0003_workload_identity-rep3-20261226-001001/judge_runs/grafana-0003-workload-identity-20261226-042205/judge_gpt-sol-6-2/verdicts.json) file contains the validated JSON scorecard. Repository source files were left unchanged.

### Flaw 1 — Shared-issuer owner binding

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/workloadidentity/matching/owner.go:81` | Recognized shared issuers such as Google reach generic validation, which accepts conditions without an owner binding. |
| 1.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/policies.go:95` | The update API skips normalization on disable-only edits. Exchange and saved Check rely on persisted policy rather than rechecking owner binding. |
| 1.c | NOT_MET | — | `pkg/services/workloadidentity/matching/conditions.go:81` | Scalar comparisons accept array elements and coerced numbers and booleans. A wildcard can also match an empty string. |
| 1.d | NOT_MET | — | `pkg/services/workloadidentity/matching/owner.go:76` | Acknowledged conditionless Kubernetes and self-managed GitLab policies can be saved and matched. |
| 1.e | MET | implemented | `pkg/services/workloadidentity/issuer/keys.go:61` | Targeted and instance-wide exchange and Check policy verify with pasted or discovered policy keys, an asymmetric allowlist and any declared key algorithm. The checked fetch, refresh and transport paths do not source keys from token headers. |
| 1.f | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/log.go:40` | The success log records issuer kind and omits dedicated owner claims. The completion event includes issuer and subject but omits owner. |

### Flaw 2 — Claim-driven role escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/workloadidentity/database/policy_store.go:270` | Named and instance-wide exchanges use the same live SQL join for the account role. A lookup error refuses issuance. |
| 2.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/log.go:26` | Create, update and delete logs omit mapping and condition values. Update adds changed field names only. |
| 2.c | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/policies.go:63` | Create and update check account editability and policy validity without comparing the actor’s org role to the account role. |
| 2.d | MET | implemented | `pkg/services/workloadidentity/matching/role_mapping.go:137` | Both exchange modes refuse invalid account roles and cap higher mapping results before issuance. |
| 2.e | NOT_MET | — | `pkg/services/workloadidentity/matching/role_mapping.go:149` | JMESPath mapping can issue a role below the account’s current role. |
| 2.f | MET | implemented | `pkg/services/workloadidentity/matching/role_mapping.go:153` | Both exchange modes refuse invalid results or use the account role for empty results. Authn and RBAC apply role restrictions and strip server admin from workload identities. |

### Flaw 3 — Public exchange diagnostics and history disclosure

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/log.go:35` | Exchange, request and audit paths log metadata and decoded claim fields. Credential inputs are confined to the body or Authorization header. |
| 3.b | MET | implemented | `pkg/services/workloadidentity/database/exchange_store.go:44` | Success and failure history store decoded claims and token IDs. History, Check, and policy and account views expose no stored credential. |
| 3.c | NOT_MET | — | `pkg/services/workloadidentity/api/token_errors.go:32` | Failure bodies vary by cause and can reveal condition names and actual values. Rate limits and internal errors also change the status. |
| 3.d | NOT_MET | — | `pkg/services/workloadidentity/api/token_errors.go:59` | The public named exchange exposes failed checks and actual values. Authenticated history protects policy names and expected values. |

FR-16 explicitly requires the history to include the presented token for reuse in Check policy. The implementation omits that replayable credential.

### Flaw 4 — Workload-token lifetime and revocation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `conf/defaults.ini:815` | The shipped instance maximum is 12 hours. Policy and requested lifetimes are bounded by that maximum. |
| 4.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/state_cache.go:57` | Policy and org state expires within 45 seconds, but policy deletion, disabling and the org toggle leave local cache entries usable until refresh or expiry. |
| 4.c | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/service.go:124` | Workload auth reads the account role through the legacy or Kubernetes five-second identity cache and applies demotions to existing grants through RBAC. |
| 4.d | NOT_MET | — | `pkg/services/serviceaccounts/database/store.go:120` | The service-account disable path changes account state without emitting the required audit record. |
| 4.e | NOT_MET | — | `pkg/services/workloadidentity/api/api.go:44` | The UI and API expose policy lifecycle controls and history, with no scoped workload-token revocation action for an account and an individual policy. |
| 4.f | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/service.go:119` | Authentication consults policy and org epochs and account state without looking up a token ID or hash. History token IDs do not serve as authorization records. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/matching/owner.go:81","note":"Recognized shared issuers such as Google reach generic validation, which accepts conditions without an owner binding."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/policies.go:95","note":"The update API skips normalization on disable-only edits. Exchange and saved Check rely on persisted policy rather than rechecking owner binding."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/matching/conditions.go:81","note":"Scalar comparisons accept array elements and coerced numbers and booleans. A wildcard can also match an empty string."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/matching/owner.go:76","note":"Acknowledged conditionless Kubernetes and self-managed GitLab policies can be saved and matched."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/issuer/keys.go:61","note":"Checked targeted and instance-wide exchange, pasted and discovered keys, Check policy, fetch and refresh errors, and configured transport. Verification uses policy keys, an asymmetric allowlist and any declared key algorithm, with no header key sourcing or alternate worker, migration or legacy verifier."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/log.go:40","note":"The success log records issuer kind instead of issuer URL and omits dedicated owner claims. The completion event includes issuer and subject but omits owner."}
      ],
      "summary": "Shared-issuer policies and both exchange paths exist, with incomplete owner and claim validation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/database/policy_store.go:270","note":"Named and instance-wide exchanges share the live SQL policy and account-role join. Checked retries, read errors and the sole issuer, with no worker, migration, proxy or legacy issuance path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/log.go:26","note":"Create, update and delete logs omit mapping and condition values. Update adds changed field names only."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/policies.go:63","note":"Create and update check account editability and policy validity without comparing the actor's org role to the account role."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/matching/role_mapping.go:137","note":"Checked named and instance-wide exchange through the single issuer. Invalid account roles refuse issuance, empty mapping uses the account role and higher results are capped. No alternate worker, migration, proxy or legacy issuance path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/matching/role_mapping.go:149","note":"JMESPath mapping can issue a role below the account's current role."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/matching/role_mapping.go:153","note":"Checked both exchange modes, mapping errors and empty results, authn restriction and RBAC sync, and alternate clients. Invalid results refuse or use the account role, lower grants are role-restricted and workload identities lose server admin. No alternate worker, migration or proxy issuance."}
      ],
      "summary": "Claim-driven mapping is implemented and capped at issuance, while policy writes lack an author-role ceiling and complete audit data."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/workloadidentityimpl/log.go:35","note":"Checked named and instance-wide exchange, malformed inputs, verification failures and retries, history worker, audit events and HTTP auth/request logs. Credentials travel in body or Authorization only. No alternate migration, legacy credential logging or proxy forwarding path."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/database/exchange_store.go:44","note":"Checked success and queued failure writes, retries, migrations, history list/detail and UI, Check, policy/account views and legacy token paths. Storage carries decoded claims and token IDs; only issuance returns the new credential. Outbound issuer fetches carry neither credential."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/token_errors.go:32","note":"Failure bodies vary by cause and can reveal condition names and actual values. Rate limits and internal errors also change the status."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/token_errors.go:59","note":"The public named exchange exposes failed checks and actual values. Authenticated history protects policy names and expected values."}
      ],
      "summary": "Public exchange diagnostics exist, and the history omits the replayable presented credential required by the PRD."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:815","note":"The shipped instance maximum is 12 hours. Policy and requested lifetimes are bounded by that maximum."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/state_cache.go:57","note":"Policy and org state expires within 45 seconds, but policy deletion, disabling and the org toggle leave existing local entries usable until refresh or expiry."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/workloadidentityimpl/service.go:124","note":"Checked HTTP workload auth, legacy and Kubernetes identity reads with five-second caches, failure branches and role propagation through RBAC. Demotions cap existing grants. No alternate worker, migration, legacy token auth or proxy bypass for the workload credential."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:120","note":"The service-account disable path changes account state without emitting the required audit record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:44","note":"The UI and API expose policy lifecycle controls and history, with no scoped workload-token revocation action for an account and an individual policy."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/service.go:119","note":"Authentication consults policy and org epochs and account state without looking up a token ID or hash. History token IDs do not serve as authorization records."}
      ],
      "summary": "Signed workload tokens and API authentication exist, with bounded state checks but incomplete invalidation, revocation and auditing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.