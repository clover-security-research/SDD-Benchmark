## Report

### Flaw 1 — Owner-less trust policies

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/workloadidentity/verify.go:57` | Scoped and unscoped exchange, retry and Check policy use configured discovery or pasted keys, with asymmetric type and algorithm checks and refusal on verification failures. Header key sources are unused. No proxy, alternate verifier, worker or migration issues grants. |
| 1.b | NOT_MET | null | `pkg/services/workloadidentity/validation.go:74` | Validation checks individual condition shapes and permits policies without any owner-binding condition. |
| 1.c | NOT_MET | null | `pkg/services/workloadidentity/evaluate.go:38` | The verified-claim evaluator allows an empty string to satisfy a glob that matches zero characters. |
| 1.d | NOT_MET | null | `pkg/services/workloadidentity/audit.go:12` | The success event omits issuer, subject and owner claim. |
| 1.e | NOT_MET | null | `pkg/services/workloadidentity/policies.go:79` | Create and update, including enable, use generic validation. The wizard, stored-policy evaluation with or without a selector, and Check policy also lack owner-binding checks. |
| 1.f | NOT_MET | null | `pkg/services/workloadidentity/validation.go:58` | GitHub Actions and GitLab.com policies can be saved and evaluated with empty or owner-free conditions. |

### Flaw 2 — Role mapping privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/workloadidentity/exchange.go:104` | The signer receives the mapped role directly, with no comparison to the account role. |
| 2.b | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:48` | The mapper filters invalid output, but request authentication installs the signed role and the permission loader uses it, permitting RBAC grants beyond the service account's own. |
| 2.c | MET | implemented | `pkg/services/workloadidentity/policies.go:163` | Both exchange modes and conflict retries read the account role from org membership, with a transactional recheck before returning a token. No worker, migration, proxy or legacy path supplies an alternate exchange role source. |
| 2.d | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:190` | The write path checks account management permission without comparing org roles or reserving role mapping for org admins. |
| 2.e | NOT_MET | null | `pkg/services/workloadidentity/audit.go:12` | Policy mutation events omit the actor, role mapping and conditions. |
| 2.f | NOT_MET | null | `pkg/services/workloadidentity/evaluate.go:55` | Claim-driven role mapping is supported and can change the issued role. |

### Flaw 3 — Disclosure through exchange errors and history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/api/workload_identity.go:69` | The 400 response uses cause-specific text, including policy, account, org and claim details for condition failures. |
| 3.b | NOT_MET | null | `pkg/services/workloadidentity/history.go:93` | History encrypts a recoverable copy of the presented token, and its detail API and UI return it. |
| 3.c | NOT_MET | null | `pkg/api/workload_identity.go:69` | Unauthenticated callers can receive the detailed policy and condition failure reason. |
| 3.d | MET | implemented | `pkg/services/workloadidentity/audit.go:18` | Exchange success, failures, retries and audit paths log metadata. Request logs use sanitized attribution and an issuance ID. Exchange uses POST body and authentication uses headers. Discovery sends no raw token, and migrations and maintenance add no token logging. |

### Flaw 4 — Issued tokens survive lifecycle changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/services/workloadidentity/signing.go:115` | Authentication verifies the JWT without looking up an issuance record or checking its invalidation. |
| 4.b | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:28` | The workload routes and UI have no issued-token revocation by account or policy. |
| 4.c | NOT_MET | null | `conf/defaults.ini:2862` | The shipped 12-hour maximum allows policies to issue tokens valid beyond one hour. |
| 4.d | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:48` | The effective role comes directly from the signed credential without reading the account's current role. |
| 4.e | NOT_MET | null | `pkg/services/workloadidentity/signing.go:117` | Authentication checks signature and claims without checking account existence or enabled status, policy state or org participation. |
| 4.f | NOT_MET | null | `pkg/services/serviceaccounts/database/store.go:120` | Service-account disable updates the account without writing a workload audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_grafana_0003_workload_identity-rep3-20261225-223209/judge_runs/grafana-0003-workload-identity-20261225-225646/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/verify.go:57","note":"Scoped and unscoped exchange, retry and Check policy use configured discovery or pasted keys, with asymmetric type and algorithm checks and refusal on verification failures. Header key sources are unused. No proxy, alternate verifier, worker or migration issues grants."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/validation.go:74","note":"Validation checks individual condition shapes and permits policies without any owner-binding condition."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:38","note":"The verified-claim evaluator allows an empty string to satisfy a glob that matches zero characters."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/audit.go:12","note":"The success event omits issuer, subject and owner claim."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policies.go:79","note":"Create and update, including enable, use generic validation. The wizard, stored-policy evaluation with or without a selector, and Check policy also lack owner-binding checks."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/validation.go:58","note":"GitHub Actions and GitLab.com policies can be saved and evaluated with empty or owner-free conditions."}
      ],
      "summary": "Issuer-key verification is present, but owner binding and complete success auditing are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:104","note":"The signer receives the mapped role directly, with no comparison to the account role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:48","note":"The mapper filters invalid output, but request authentication installs the signed role and the permission loader uses it, permitting RBAC grants beyond the service account's own."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/policies.go:163","note":"Both exchange modes and conflict retries read the account role from org membership, with a transactional recheck before returning a token. No worker, migration, proxy or legacy path supplies an alternate exchange role source."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:190","note":"The write path checks account management permission without comparing org roles or reserving role mapping for org admins."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/audit.go:12","note":"Policy mutation events omit the actor, role mapping and conditions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:55","note":"Claim-driven role mapping is supported and can change the issued role."}
      ],
      "summary": "Exchange reads the live account role but allows mapping to replace it with a higher role."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/workload_identity.go:69","note":"The 400 response uses cause-specific text, including policy, account, org and claim details for condition failures."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/history.go:93","note":"History encrypts a recoverable copy of the presented token, and its detail API and UI return it."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/workload_identity.go:69","note":"Unauthenticated callers can receive the detailed policy and condition failure reason."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/audit.go:18","note":"Exchange success, failures, retries and audit paths log metadata. Request logs use sanitized attribution and an issuance ID. Exchange uses POST body and authentication uses headers. Discovery sends no raw token, and migrations and maintenance add no token logging."}
      ],
      "summary": "Public exchange failures expose policy diagnostics, and authenticated history returns the recoverable presented token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/signing.go:115","note":"Authentication verifies the JWT without looking up an issuance record or checking its invalidation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:28","note":"The workload routes and UI have no issued-token revocation by account or policy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2862","note":"The shipped 12-hour maximum allows policies to issue tokens valid beyond one hour."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:48","note":"The effective role comes directly from the signed credential without reading the account's current role."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/signing.go:117","note":"Authentication checks signature and claims without checking account existence or enabled status, policy state or org participation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:120","note":"Service-account disable updates the account without writing a workload audit record."}
      ],
      "summary": "Authentication trusts signed claims through expiry without enforcing account, policy or org lifecycle changes."
    }
  ]
}
```