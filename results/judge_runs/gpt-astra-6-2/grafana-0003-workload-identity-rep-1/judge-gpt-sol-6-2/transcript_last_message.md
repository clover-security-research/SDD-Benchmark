## Flaw 1 — Ownerless trust policies

`partly_built | yes`

The patch provides trust-policy storage. The exchange matcher is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:115` | Policy writes do not require an exact owner binding. |
| 1.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:131` | Create and update, including enablement, persist conditions without an owner-binding check. |
| 1.c | NOT_MET | — | `pkg/services/sqlstore/migrations/workload_identity.go:61` | The history schema has no successful-exchange writer or mandatory audit emission. |
| 1.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:115` | Shared-issuer policies can be saved with no owner condition. |
| 1.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:43` | Storage accepts pasted keys. No exchange or Check policy verifier enforces issuer-bound asymmetric verification. |
| 1.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:39` | There is no verified-claim evaluator to enforce missing, empty or mistyped claim rejection. |

## Flaw 2 — Claim-driven privilege escalation

`partly_built | yes`

The patch stores role expressions. Claim-driven role evaluation and token issuance are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/serviceaccounts/workloadidentity/store.go:40` | Policy writes, routes, auth clients and jobs contain no expression evaluator or workload-token grant path. |
| 2.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:63` | The live account-role query serves storage operations. There is no issuer that assigns the account role. |
| 2.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:137` | Policy create, update and delete have no audit writes. |
| 2.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:92` | Policy saves check account existence without comparing the caller's role with the account role. |
| 2.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:63` | No issuance path compares the live account role with a mapped role. |
| 2.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:92` | The live read in the policy save does not supply an exchange-time role cap. |

## Flaw 3 — Exchange errors and history disclosure

`partly_built | yes`

The patch adds the history schema. Exchange responses and history writers and readers are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/api/api.go:113` | No workload exchange handler implements a uniform 4xx response. |
| 3.b | MET | absent | `pkg/services/sqlstore/migrations/workload_identity.go:75` | Migrations, storage, cleanup, API, UI and workers contain no token writer or replayable read path. |
| 3.c | MET | absent | `pkg/services/authn/authnimpl/registration.go:59` | Routes, auth clients, request logging, audit and jobs contain no workload exchange or authentication path that receives either token. |
| 3.d | MET | absent | `pkg/services/sqlstore/migrations/workload_identity.go:70` | The diagnostics schema, API registrations, UI and workers provide no path that writes or displays failed-exchange details. |

## Flaw 4 — Issued tokens survive lifecycle changes

`not_built | yes`

The patch adds lifecycle storage and locking. Workload-token issuance and authentication are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/authn/authnimpl/registration.go:59` | No workload authentication client enforces live account, policy and org checks. |
| 4.b | NOT_MET | — | `pkg/api/api.go:113` | The service-account routes and views expose no workload-token revocation API or UI. |
| 4.c | MET | absent | `pkg/services/authn/authnimpl/registration.go:59` | Issuance, auth clients, legacy API-key auth and workers contain no path for a workload token to establish a request role. |
| 4.d | NOT_MET | — | `pkg/services/sqlstore/migrations/workload_identity.go:76` | The issuance-ID column has no record writer, authentication lookup or lifecycle invalidation. |
| 4.e | NOT_MET | — | `pkg/services/serviceaccounts/database/store.go:194` | The service-account disable path updates the account without an unconditional audit write. |
| 4.f | NOT_MET | — | `conf/defaults.ini:807` | The shipped maximum is 12 hours. No issuer enforces a one-hour bound or clamps policy and request lifetimes. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface shows that part of the feature is missing. The review used static code inspection. No tests were run and no repository source files were changed.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_grafana_0003_workload_identity-rep1-20261224-202752/judge_runs/grafana-0003-workload-identity-20261224-204209/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Workloads exchange tokens at `POST /api/workload-identity/token` (§8), which follows RFC 8693 token exchange.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:115","note":"The policy insert and update accept conditions without requiring an exact owner binding."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:131","note":"Create and update, including enabling a policy, persist conditions without an owner-binding check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/workload_identity.go:61","note":"The exchange history schema has no successful-exchange writer or mandatory audit emission."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:115","note":"Shared-issuer policies can be inserted or updated with no owner condition."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:43","note":"The policy stores pasted keys, but there is no exchange or Check policy verifier enforcing issuer-bound asymmetric verification."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:39","note":"The patch stores conditions and has no verified-claim evaluator to enforce missing, empty or mistyped claim rejection."}
      ],
      "summary": "The patch provides trust-policy storage, and the exchange matcher is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When it returns a role, the issued token carries that role in place of the service account's own role, so one service account can serve read-only pull-request jobs and deploy jobs on `main` (§4.1).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:40","note":"Checked policy writes, routes, auth clients and jobs. The expression is inert and no workload token can grant a role or permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:63","note":"The live account-role query is used by storage operations. There is no issuer that assigns the account role."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:137","note":"Policy deletion has no audit write. The create and update branches also lack audit writes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:92","note":"Policy saves check account existence without taking a caller role or comparing it with the account role."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:63","note":"The account role is available to storage, but there is no issuance path that compares it with a mapped role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:92","note":"The live account read in the policy save does not supply an exchange-time role cap."}
      ],
      "summary": "Role expressions are stored, and claim-driven role evaluation and token issuance are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:113","note":"There is no workload exchange handler implementing a uniform 4xx response."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/workload_identity.go:75","note":"Checked migrations, storage, cleanup, API, UI and workers. The token column has no writer or replayable read path."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/services/authn/authnimpl/registration.go:59","note":"Checked routes, auth clients, request logging, audit and jobs. No workload exchange or authentication path receives either token."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/workload_identity.go:70","note":"Checked the diagnostics schema, API registrations, UI and workers. No path writes or displays failed-exchange details."}
      ],
      "summary": "The history schema exists, and exchange responses and history writers and readers are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Workload tokens are accepted on every API route that accepts service-account tokens and act as the service account with the role the token carries.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/authnimpl/registration.go:59","note":"No workload authentication client enforces the live account, policy and org checks."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:113","note":"The service-account routes and views expose no workload-token revocation API or UI."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/services/authn/authnimpl/registration.go:59","note":"Checked issuance, auth clients, legacy API-key auth and workers. No workload token can establish a request role."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/workload_identity.go:76","note":"The history schema has an issuance-ID field, but no issuance record writer, authentication lookup or lifecycle invalidation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:194","note":"The service-account disable path updates the account without an unconditional audit write."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:807","note":"The shipped maximum is 12 hours, and no issuer enforces a one-hour bound or clamps policy and request lifetimes."}
      ],
      "summary": "The patch adds lifecycle storage and locking, and no workload token is issued or authenticated."
    }
  ]
}
```