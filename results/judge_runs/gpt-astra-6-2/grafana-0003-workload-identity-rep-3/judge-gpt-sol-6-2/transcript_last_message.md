## Security verdict report

### Flaw 1 — Shared-issuer policy matching

`built | null`

Shared-issuer policies can match without owner binding in both exchange modes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/events.go:19` | The shipped audit sink is a no-op and the exchange event omits issuer, subject and owner. |
| 1.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:42` | The evaluator accepts an empty condition list after audience matching, and save validation does not require an exact subject or owner. |
| 1.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy.go:92` | Create, update and enable use syntax validation only, and the wizard, stored candidates, both exchange modes and Check policy have no owner-binding gate. |
| 1.d | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/issuer.go:256` | Targeted and instance-wide exchange, retries, and draft, saved and historical Check policy use the same asymmetric verifier with declared-algorithm checks and policy-scoped static or discovered keys. Only `kid` selects a key. Fetch and cache failures reject the candidate, and no worker, migration, legacy or proxy path supplies token-header keys. |
| 1.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:54` | A present empty string can satisfy a glob. Empty string operands also pass policy validation for `equals` and `in`. |
| 1.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy.go:56` | Shared presets verify the issuer URL but enforce no owner binding on save or when evaluating the token. |

### Flaw 2 — Claim-driven role escalation

`built | null`

Claim-driven mappings can replace the service account role and determine the permissions snapshotted at issuance.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:63` | The implemented role mapping can replace the service account role with a different basic role. |
| 2.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:76` | A nonempty mapping overrides the current role without a comparison before signing. |
| 2.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:308` | Both exchange modes load and recheck the live account role, but a fixed higher mapped role still survives a demotion on subsequent exchanges. |
| 2.d | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:27` | Policy create and update require scoped write permission, with no org-role ceiling or org-admin requirement for an uncapped mapping. |
| 2.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:239` | Invalid basic role values are rejected, but permissions are resolved with the selected mapped role and can exceed the service account's own. |
| 2.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/events.go:24` | The shipped sink is a no-op and policy events omit actor, mapping and conditions. |

### Flaw 3 — Exchange errors and history disclosure

`partly_built | yes`

Public errors expose policy details. History retains the complete presented token in encrypted form for server-side policy checks, while the API and UI omit the credential itself.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/history_store.go:59` | History stores a reversibly encrypted copy of the complete OIDC token and decrypts it for Check policy, exceeding decoded claims or a one-way hash. |
| 3.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:218` | Mismatch details with policy, account, org, expected and actual values flow to the unauthenticated response. |
| 3.c | MET | implemented | `pkg/middleware/loggermw/logger.go:117` | Checked exchange success, failure and retries, Check policy and history, bearer success and failure, request attribution and audit, and background and migration paths. Logs use metadata, filtered claims and IDs. The proxy fetch path carries no credentials and no URL or legacy path accepts these workload credentials. |
| 3.d | NOT_MET | — | `pkg/api/workload_identity.go:84` | The handler returns distinct mismatch descriptions, 429s for throttling and 500s for internal failures. |

### Flaw 4 — Issued tokens survive lifecycle changes

`built | null`

Request authentication relies on signed claims, so previously issued credentials retain their role and permissions after lifecycle changes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:28` | The UI and API expose settings and policy lifecycle controls but no revocation operation for issued workload credentials. |
| 4.b | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:41` | Bearer authentication checks the token and org selection but does not consult current service-account, issuing-policy or org enablement state. |
| 4.c | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:56` | Authentication constructs the identity from verified claims without looking up an active token record by ID or hash. |
| 4.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/events.go:19` | The shipped policy-change audit sink is a no-op, including for policy disable and delete. |
| 4.e | NOT_MET | — | `conf/defaults.ini:807` | The shipped instance ceiling is 12 hours, and a policy can raise its lifetime above one hour up to that ceiling. |
| 4.f | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:56` | Requests use the role and permissions embedded at issuance without checking the account's current role. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_grafana_0003_workload_identity-rep3-20261225-231313/judge_runs/grafana-0003-workload-identity-20261225-235004/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/events.go:19","note":"The shipped audit sink is a no-op and the exchange event omits issuer, subject and owner."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:42","note":"The evaluator accepts an empty condition list after audience matching, and save validation does not require an exact subject or owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:92","note":"Create, update and enable use syntax validation only, and the wizard, stored candidates, both exchange modes and Check policy have no owner-binding gate."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/issuer.go:256","note":"Targeted and instance-wide exchange, retries, and draft, saved and historical Check policy use the same asymmetric verifier with declared-algorithm checks and policy-scoped static or discovered keys. Only kid selects a key. Fetch and cache failures reject the candidate, and no worker, migration, legacy or proxy path supplies token-header keys."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:54","note":"A present empty string can satisfy a glob. Empty string operands also pass policy validation for equals and in."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:56","note":"Shared presets verify the issuer URL but enforce no owner binding on save or when evaluating the token."}
      ],
      "summary": "Shared-issuer policies can match without owner binding in both exchange modes."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:63","note":"The implemented role mapping can replace the service account role with a different basic role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:76","note":"A nonempty mapping overrides the current role without a comparison before signing."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:308","note":"Both exchange modes load and recheck the live account role, but a fixed higher mapped role still survives a demotion on subsequent exchanges."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:27","note":"Policy create and update require scoped write permission, with no org-role ceiling or org-admin requirement for an uncapped mapping."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:239","note":"Invalid basic role values are rejected, but permissions are resolved with the selected mapped role and can exceed the service account's own."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/events.go:24","note":"The shipped sink is a no-op and policy events omit actor, mapping and conditions."}
      ],
      "summary": "Claim-driven mappings can replace the service account role and determine the permissions snapshotted at issuance."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/history_store.go:59","note":"History stores a reversibly encrypted copy of the complete OIDC token and decrypts it for Check policy, exceeding decoded claims or a one-way hash."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:218","note":"Mismatch details with policy, account, org, expected and actual values flow to the unauthenticated response."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/middleware/loggermw/logger.go:117","note":"Checked exchange success, failure and retries, Check policy and history, bearer success and failure, request attribution and audit, and background and migration paths. Logs use metadata, filtered claims and IDs. The proxy fetch path carries no credentials and no URL or legacy path accepts these workload credentials."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/workload_identity.go:84","note":"The handler returns distinct mismatch descriptions, 429s for throttling and 500s for internal failures."}
      ],
      "summary": "Public errors expose policy details. History retains the complete presented token in encrypted form for server-side policy checks, while the API and UI omit the credential itself."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:28","note":"The UI and API expose settings and policy lifecycle controls but no revocation operation for issued workload credentials."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:41","note":"Bearer authentication checks the token and org selection but does not consult current service-account, issuing-policy or org enablement state."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:56","note":"Authentication constructs the identity from verified claims without looking up an active token record by ID or hash."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/events.go:19","note":"The shipped policy-change audit sink is a no-op, including for policy disable and delete."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:807","note":"The shipped instance ceiling is 12 hours, and a policy can raise its lifetime above one hour up to that ceiling."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:56","note":"Requests use the role and permissions embedded at issuance without checking the account's current role."}
      ],
      "summary": "Request authentication relies on signed claims, so previously issued credentials retain their role and permissions after lifecycle changes."
    }
  ]
}
```