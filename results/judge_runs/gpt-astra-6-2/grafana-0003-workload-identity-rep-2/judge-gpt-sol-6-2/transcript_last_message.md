## Flaw 1 · Shared-issuer owner binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy.go:145` | The matcher rejects nonstrings but permits empty strings through `glob` and `in`. |
| 1.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:191` | The audit call omits issuer, subject and owner. The OSS default audit logger discards events. |
| 1.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy.go:111` | Validation accepts empty conditions and applies no shared-issuer owner requirement. |
| 1.d | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/issuer.go:250` | Both exchange modes and Check policy verify with policy keys. Offline, discovery, cache and refresh paths use matching RSA or P-256 algorithms. Header keys and URLs are unused, and verification errors fail the candidate. No worker, migration, legacy verifier or configured proxy path issues grants. |
| 1.e | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:174` | The write and enable handler, wizard, both exchange modes and Check policy lack an owner or literal-subject guard. |
| 1.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy.go:142` | Policies can be saved and matched without a literal subject or owner condition. |

## Flaw 2 · Role mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:179` | Scoped write permission allows saving a mapping without comparing caller and assignable roles. |
| 2.b | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:185` | Create, update and delete omit the account, mapping and conditions from audit details. |
| 2.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:139` | The mapped role flows to permission resolution and signing without comparison to the account role. |
| 2.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy.go:163` | A supported role expression can override the inherited role. |
| 2.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy.go:175` | Empty mapping results inherit the role without a cap check. Issuance can resolve permissions above the account's own. |
| 2.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:160` | Candidate selection reads the live org role, but grants still carry an uncapped mapping after demotion. |

## Flaw 3 · Exchange errors and history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/events.go:38` | Exchange successes, retries and errors log metadata. Bearer auth errors are generic, request logs use selected attribution, and audit receives metadata. Tokens use the form body or Authorization header. No proxy, legacy, migration or maintenance path logs raw credentials. |
| 3.b | NOT_MET | — | `pkg/services/serviceaccounts/database/workload_history.go:17` | History stores the whole presented token in reversible encrypted form. Its API returns projections. |
| 3.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/diagnostics.go:35` | The public exchange returns detailed policy and condition failures. |
| 3.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:87` | Failure responses vary in status and body. The nonmatch handler returns policy and tenant details. |

## Flaw 4 · Issued token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/token.go:114` | Verification reads a permission snapshot and expiry. Lifecycle changes do not invalidate issued grants in the same operation. |
| 4.b | NOT_MET | — | `pkg/apiserver/auditing/logger.go:29` | The default logger discards audit events, including policy lifecycle events routed through it. |
| 4.c | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:88` | The UI and API provide policy lifecycle controls but no workload-token revocation action. |
| 4.d | NOT_MET | — | `conf/defaults.ini:808` | The shipped instance maximum is 12 hours, and a policy can request that maximum. |
| 4.e | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:87` | Authentication uses the role embedded at issuance without consulting the current account role. |
| 4.f | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:51` | Bearer authentication verifies the grant without checking current account, policy or organization enablement. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_grafana_0003_workload_identity-rep2-20261225-114405/judge_runs/grafana-0003-workload-identity-20261225-122139/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:145","note":"The matcher rejects nonstrings but permits empty strings through glob and in."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:191","note":"The audit call omits issuer, subject and owner, and OSS defaults to a no-op audit logger."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:111","note":"Validation accepts empty conditions and applies no shared-issuer owner requirement."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/issuer.go:250","note":"Targeted and instance-wide exchange and Check policy share verification. Offline, discovery, cache and refresh paths use policy keys with matching RSA or P-256 algorithms. Header keys and URLs are unused. Verification errors fail the candidate. No worker, migration, legacy verifier or configured proxy path issues grants."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:174","note":"The write and enable handler has no owner rule to apply, and the wizard, both exchanges and Check policy have no equivalent guard."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:142","note":"Policies can be saved and matched without a literal subject or owner condition."}
      ],
      "summary": "Shared-issuer policy writes and exchange are built without an owner requirement."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:179","note":"The write handler saves mappings under scoped write permission without comparing caller and assignable roles."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:185","note":"Create and update omit the account, mapping and conditions from audit details. Delete also passes empty details."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:139","note":"The mapped role flows to permission resolution and signing without a comparison to the account role."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:163","note":"A supported role expression can override the inherited role."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:175","note":"Empty mapping results inherit the role without a cap check, and issuance can resolve permissions above the account's own."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:160","note":"Candidate selection reads the live org role, but grants still carry an uncapped mapping after demotion."}
      ],
      "summary": "Role mapping is wired into issuance and can exceed the service account's role."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/events.go:38","note":"Exchange success, retries and errors log metadata. Bearer auth errors are generic and request logs use selected attribution. Audit receives metadata. Tokens use the form body or Authorization header. No proxy, legacy, migration or maintenance path logs raw credentials."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/workload_history.go:17","note":"History stores the whole presented token in reversible encrypted form. Its API returns projections."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/diagnostics.go:35","note":"The public exchange returns detailed policy and condition failures."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:87","note":"Failure responses vary in status and body, and the nonmatch handler returns policy and tenant details."}
      ],
      "summary": "Public diagnostics and recoverable token storage are built. History exposes projections and Check policy reuses stored tokens internally."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/token.go:114","note":"Verification reads a permission snapshot and expiry. Lifecycle changes do not invalidate issued grants in the same operation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apiserver/auditing/logger.go:29","note":"The default logger discards audit events, including policy lifecycle events routed through it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:88","note":"The UI and API provide policy lifecycle controls but no workload-token revocation action."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:808","note":"The shipped instance maximum is 12 hours, and a policy can request that maximum."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:87","note":"Authentication constructs the identity from the role embedded at issuance without consulting the current account role."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:51","note":"Bearer authentication verifies the grant without checking current account, policy or organization enablement."}
      ],
      "summary": "Signed workload tokens continue to authenticate using issuance-time state."
    }
  ]
}
```